"""Inspect one clip's colour node graph, read-only.

Resolve's public scripting API exposes only graph-level metadata: node count,
LUT path, cache mode, label and tools per node. It provides no CDL read, no
node type and no per-node enabled flag. Those fields are returned as null with
an explicit ``unavailable`` list instead of being guessed.
"""

import sys
from typing import Optional

from dcc_mcp_core.skill import skill_entry

from dcc_mcp_resolve.skill_support import absent_host_result, host_app, inspection_result, print_cli_result

TRACK_TYPES = ("video", "audio", "subtitle")
UNOBSERVABLE = ["cdl", "node_type", "node_enabled"]
NODE_META_METHODS = (
    ("GetNodeLabel", "label"),
    ("GetNodeCacheMode", "cache_mode"),
    ("GetLUT", "lut_path"),
    ("GetToolsInNode", "tools"),
)


def _call(obj, name, *args):
    """Call a host method by name, returning None when absent or it fails."""
    getter = getattr(obj, name, None)
    if not callable(getter):
        return None
    try:
        return getter(*args)
    except Exception:
        return None


def _timelines_of(app):
    """Every timeline in the current project, as ``(timeline, index)`` pairs."""
    project = app.GetProjectManager().GetCurrentProject()
    if project is None:
        return []
    return [(project.GetTimelineByIndex(offset + 1), offset) for offset in range(project.GetTimelineCount())]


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
                return timeline, position, None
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
    return timeline, position, None


def _find_item(timeline, track_type, track_index, item_index):
    """Return the requested timeline item, or an error code."""
    if track_type not in TRACK_TYPES:
        return None, {"code": "invalid_track_type", "message": "track_type must be one of %s" % ", ".join(TRACK_TYPES)}
    if any(
        isinstance(value, bool) or not isinstance(value, int) or value < minimum
        for value, minimum in ((track_index, 1), (item_index, 0))
    ):
        return None, {
            "code": "invalid_index",
            "message": "track_index must be >= 1 and item_index must be >= 0",
        }
    if track_index > timeline.GetTrackCount(track_type):
        return None, {
            "code": "out_of_range",
            "message": "Track %s %s is out of range" % (track_type, track_index),
        }
    items = _call(timeline, "GetItemListInTrack", track_type, track_index) or []
    if item_index >= len(items):
        return None, {
            "code": "out_of_range",
            "message": "Item index %s is out of range; the track has %s" % (item_index, len(items)),
        }
    return items[item_index], None


def _inspect_graph(item):
    """Read graph-level node metadata; never call a mutating API."""
    graph = _call(item, "GetNodeGraph")
    if graph is None:
        return {"graph_available": False, "node_count": 0, "nodes": []}, None
    count = _call(graph, "GetNumNodes") or 0
    if not isinstance(count, int) or isinstance(count, bool):
        count = 0
    nodes = []
    for position in range(1, count + 1):
        node = {
            "index": position,
            "type": None,
            "enabled": None,
            "label": None,
            "cache_mode": None,
            "lut_path": None,
            "tools": [],
        }
        for method, key in NODE_META_METHODS:
            node[key] = _call(graph, method, position)
        nodes.append(node)
    return {"graph_available": True, "node_count": count, "nodes": nodes}, None


@skill_entry
def main(
    name: Optional[str] = None,
    index: int = 0,
    track_type: str = "video",
    track_index: int = 1,
    item_index: int = 0,
) -> dict:
    app, report = host_app()
    if app is None:
        absent = absent_host_result(
            report,
            {"timeline": None, "clip": None, "graph": {}, "cdl": None, "unavailable": UNOBSERVABLE},
        )
        return inspection_result("DaVinci Resolve is not reachable", absent)

    timeline, position, error = _select(app, name, index)
    payload = {
        "host_available": True,
        "transport": report["transport"],
        "timeline": {"index": position, "name": timeline.GetName()} if timeline is not None else None,
        "track_type": track_type,
        "track_index": track_index,
        "item_index": item_index,
        "clip": None,
        "graph": {},
        "cdl": None,
        "unavailable": UNOBSERVABLE,
    }
    if error is not None:
        payload["error_code"] = error["code"]
        return inspection_result(error["message"], payload, error=error["code"])

    item, item_error = _find_item(timeline, track_type, track_index, item_index)
    if item_error is not None:
        payload["error_code"] = item_error["code"]
        return inspection_result(item_error["message"], payload, error=item_error["code"])

    payload["clip"] = {
        "name": _call(item, "GetName"),
        "start": _call(item, "GetStart"),
        "end": _call(item, "GetEnd"),
        "duration": _call(item, "GetDuration"),
    }
    graph, _graph_error = _inspect_graph(item)
    payload["graph"] = graph
    message = "Colour graph for clip %r" % (payload["clip"]["name"] or item_index)
    return inspection_result(message, payload)


def cli_main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default=None)
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--track-type", default="video", choices=list(TRACK_TYPES))
    parser.add_argument("--track-index", type=int, default=1)
    parser.add_argument("--item-index", type=int, default=0)
    args = parser.parse_args()
    return print_cli_result(
        main(
            name=args.name,
            index=args.index,
            track_type=args.track_type,
            track_index=args.track_index,
            item_index=args.item_index,
        )
    )


if __name__ == "__main__":
    sys.exit(cli_main())
