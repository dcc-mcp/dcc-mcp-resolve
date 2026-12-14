---
name: resolve-timeline
description: "Inspect DaVinci Resolve timelines: track counts, duration, start timecode, items on a track, continuity QC (gaps, overlaps, offline media), and read-only clip colour node graph inspection."
license: MIT
metadata:
  dcc-mcp:
    dcc: resolve
    layer: host
    tools: tools.yaml
    version: "0.1.0"
---

# Resolve Timeline

Read-only inspection of the timelines in the current Resolve project.

## When to use

Use this to describe what is on a timeline before editing or rendering it.
`list_timelines` gives the project-level inventory; `timeline_info` and
`list_timeline_items` drill into one timeline, chosen either by name or by
index. `probe_timeline_continuity` runs read-only QC for gaps, overlaps and
offline media; `inspect_clip_color` reads a clip's colour node graph without
mutating the project.

## Tools

- `list_timelines` — every timeline in the project with its track counts.
- `timeline_info` — duration, start timecode and track counts for one timeline.
- `list_timeline_items` — the items on one track of one timeline.
- `probe_timeline_continuity` — gaps, overlaps and offline media on every track
  of one timeline, with per-track counts, frame ranges and an overall conclusion.
- `inspect_clip_color` — one clip's colour node graph metadata (node count,
  label, cache mode, LUT, tools). CDL, node type and enabled state are reported
  as unavailable because Resolve's scripting API does not expose them.

## Constraints

- A real Resolve host must be running and reachable over the selected transport.
- A timeline is selected by `name` when given, otherwise by `index` (0-based,
  defaulting to 0). A name that matches nothing is reported as not found rather
  than silently falling back to the first timeline.
- Track type is validated: only `video`, `audio` and `subtitle` are accepted,
  and an out-of-range track index is reported as such.
- Continuity results are frame based and read-only. A clean timeline returns
  `conclusion: no_gaps_no_overlaps` with zero counts; clips with no media pool
  item are counted as offline.
- Colour inspection is read-only. Only graph-level metadata is observable;
  fields the scripting API cannot expose are returned as `null` and listed in
  `unavailable` rather than guessed.
