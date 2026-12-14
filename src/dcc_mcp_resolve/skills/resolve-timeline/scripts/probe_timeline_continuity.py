"""Probe one timeline for gaps, overlaps and offline media, track by track."""

import sys
from typing import Optional

from dcc_mcp_core.skill import skill_entry

from dcc_mcp_resolve.skill_support import absent_host_result, host_app, inspection_result, print_cli_result

TRACK_TYPES = ("video", "audio", "subtitle")


def _call(obj, name, *args):
    """Call a host method by name, returning None when it is absent or fails.

    Resolve fabricates a callable for every attribute name, so a method may
    exist yet raise when the build cannot serve it. Test doubles may lack the
    attribute entirely. Both cases degrade to ``None``.
    """
    getter = getattr(obj, name, None)
    if not callable(getter):
        return None
    try:
        return getter(*args)
    except Exception:
        return None


def _timelines_of(app):
    """Every timeline in the current project, as ``(timeline, index)`` pairs.

    Resolve's ``GetTimelineByIndex`` is one-based; the index reported outwards
    is zero-based, because that is what a caller selects by.
    """
    project = app.GetProjectManager().GetCurrentProject()
    if project is None:
        return []
    return [(project.GetTimelineByIndex(offset + 1), offset) for offset in range(project.GetTimelineCount())]


def _summary(timeline, index):
    return {
        "index": index,
        "name": timeline.GetName(),
        "duration": timeline.GetEndFrame() - timeline.GetStartFrame(),
        "start_frame": timeline.GetStartFrame(),
        "end_frame": timeline.GetEndFrame(),
        "start_timecode": timeline.GetStartTimecode(),
        "track_counts": {kind: timeline.GetTrackCount(kind) for kind in TRACK_TYPES},
    }


def _select(app, name, index):
    """Resolve one timeline by name, else by index, without silent fallback."""
    entries = _timelines_of(app)
    if not entries:
        return None, None, {"code": "no_project", "message": "No project is open in Resolve"}
    if index is not None and (isinstance(index, bool) or not isinstance(index, int) or index < 0):
        return None, None, {"code": "invalid_index", "message": "index must be a non-negative integer"}
    if name:
        for timeline, position in entries:
            if timeline.GetName() == name:
                return timeline, _summary(timeline, position), None
        return None, None, {"code": "not_found", "message": "No timeline named %r" % name}
    if index >= len(entries):
        return (
            None,
            None,
            {
                "code": "out_of_range",
                "message": "Timeline index %s is out of range; the project has %s" % (index, len(entries)),
            },
        )
    timeline, position = entries[index]
    return timeline, _summary(timeline, position), None


def _item_interval(item):
    """Describe one clip as an inclusive frame range plus its source range."""
    start = _call(item, "GetStart")
    end = _call(item, "GetEnd")
    if not isinstance(start, int) or isinstance(start, bool) or not isinstance(end, int) or isinstance(end, bool):
        return None
    pool_item = _call(item, "GetMediaPoolItem")
    pool_name = _call(pool_item, "GetName") if pool_item is not None else None
    return {
        "name": _call(item, "GetName"),
        "start": start,
        "end": end,
        "duration": end - start,
        "source_start": _call(item, "GetSourceStartFrame"),
        "source_end": _call(item, "GetSourceEndFrame"),
        "media_pool_item": pool_name,
        "offline": pool_item is None,
    }


def _probe_track(timeline, track_type, track_index):
    """Report continuity issues on one track, ordered by record frame."""
    items = []
    raw_items = _call(timeline, "GetItemListInTrack", track_type, track_index) or []
    for item in raw_items:
        interval = _item_interval(item)
        if interval is not None:
            items.append(interval)
    items.sort(key=lambda entry: (entry["start"], entry["end"]))

    gaps = []
    overlaps = []
    covered_until = None
    covered_by = None
    for current in items:
        if covered_until is None:
            covered_until = current["end"]
            covered_by = current["name"]
            continue
        if current["start"] > covered_until:
            gaps.append({"from": covered_until, "to": current["start"], "frames": current["start"] - covered_until})
        elif current["start"] < covered_until:
            overlap_end = min(current["end"], covered_until)
            overlaps.append(
                {
                    "from": current["start"],
                    "to": overlap_end,
                    "frames": overlap_end - current["start"],
                    "clips": [covered_by, current["name"]],
                }
            )
        if current["end"] > covered_until:
            covered_until = current["end"]
            covered_by = current["name"]

    offline_items = [
        {"name": entry["name"], "start": entry["start"], "end": entry["end"]} for entry in items if entry["offline"]
    ]
    return {
        "track_type": track_type,
        "track_index": track_index,
        "item_count": len(items),
        "gap_count": len(gaps),
        "overlap_count": len(overlaps),
        "offline_count": len(offline_items),
        "total_gap_frames": sum(gap["frames"] for gap in gaps),
        "total_overlap_frames": sum(overlap["frames"] for overlap in overlaps),
        "gaps": gaps,
        "overlaps": overlaps,
        "offline_items": offline_items,
        "items": items,
    }


@skill_entry
def main(name: Optional[str] = None, index: int = 0) -> dict:
    app, report = host_app()
    if app is None:
        absent = absent_host_result(report, {"timeline": None, "tracks": [], "totals": {}})
        return inspection_result("DaVinci Resolve is not reachable", absent)

    timeline, summary, error = _select(app, name, index)
    payload = {
        "host_available": True,
        "transport": report["transport"],
        "timeline": summary,
        "tracks": [],
        "totals": {},
    }
    if error is not None:
        payload["error_code"] = error["code"]
        return inspection_result(error["message"], payload, error=error["code"])

    tracks = [
        _probe_track(timeline, kind, track_index)
        for kind in TRACK_TYPES
        for track_index in range(1, summary["track_counts"][kind] + 1)
    ]
    payload["tracks"] = tracks
    payload["totals"] = {
        "track_count": len(tracks),
        "item_count": sum(track["item_count"] for track in tracks),
        "gap_count": sum(track["gap_count"] for track in tracks),
        "overlap_count": sum(track["overlap_count"] for track in tracks),
        "offline_count": sum(track["offline_count"] for track in tracks),
        "total_gap_frames": sum(track["total_gap_frames"] for track in tracks),
        "total_overlap_frames": sum(track["total_overlap_frames"] for track in tracks),
    }
    totals = payload["totals"]
    clean = totals["gap_count"] == 0 and totals["overlap_count"] == 0 and totals["offline_count"] == 0
    payload["conclusion"] = "no_gaps_no_overlaps" if clean else "issues_found"
    payload["has_gaps"] = totals["gap_count"] > 0
    payload["has_overlaps"] = totals["overlap_count"] > 0
    payload["has_offline_media"] = totals["offline_count"] > 0
    payload["offline_signal"] = "A clip is offline when Resolve returns no media pool item for it."
    message = (
        "No gaps, no overlaps and no offline media were found in timeline %r" % summary["name"]
        if clean
        else "Continuity issues found in timeline %r" % summary["name"]
    )
    return inspection_result(message, payload)


def cli_main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default=None)
    parser.add_argument("--index", type=int, default=0)
    args = parser.parse_args()
    return print_cli_result(main(name=args.name, index=args.index))


if __name__ == "__main__":
    sys.exit(cli_main())
