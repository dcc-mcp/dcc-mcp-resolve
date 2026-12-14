# dcc-mcp-resolve

DaVinci Resolve adapter for [DCC-MCP](https://github.com/dcc-mcp): project,
media pool, timeline and gallery inspection for AI agents driving Blackmagic
Design DaVinci Resolve.

Resolve is the first NLE and the first colour-grading tool in the DCC-MCP
ecosystem, filling the editing-and-finishing gap alongside `dcc-mcp-premiere`,
`dcc-mcp-kdenlive` and `dcc-mcp-capcut`.

## Status

**Alpha.** The adapter ships read-only inspection tools. Host-side behaviour requires verification
on a real Resolve installation and is **not** covered by the current
host-free CI suite — see [Unverified in CI](#unverified-in-ci).

| | |
|---|---|
| Host | DaVinci Resolve 21.1 (Blackmagic Design), Windows / macOS / Linux |
| Supported lines | Resolve 18.x – 21.x |
| Python | `>=3.7` (PIP-2519 red line) |
| Core | `dcc-mcp-core>=0.22.2,<1.0.0` |

## Before you start: edition and Python requirements

This is a **Python** adapter. Blackmagic's [Resolve 21.1 free-edition release
notes](https://www.blackmagicdesign.com/support/content/readme/59dd4eef1f4941c29fb8dc48b33f5c87)
state that Python scripting moved to Studio. Free Resolve 21.1+ therefore has
**no supported transport in this adapter**, including `in_process`. Any Lua
capabilities remaining in Resolve are not a Python adapter integration.

| Edition | `external` | `in_process` |
| --- | --- | --- |
| Resolve Studio 18.x–21.x | Declared support | Declared support |
| Free Resolve 18.x–21.0.x | No | Declared legacy path; requires host validation |
| Free Resolve 21.1+ | No | No: Python requires Studio |
| Unknown version or edition | Unknown | Unknown |

External scripting already required Studio for 18.6; see the [official
Blackmagic response](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=204977).
It did not become Studio-only in 19.1.

`doctor` reports `external_scripting_allowed`, `python_scripting_allowed`, and
`transport_supported` only from observed host identity. An unreachable host does
not establish its edition or version. `null` means unknown, not supported.
Declared compatibility and host-free CI are not evidence of a real host run.

## Install

Install the [DCC MCP CLI](https://github.com/dcc-mcp/dcc-mcp-cli) first. Its
`dccmcp` command is the standard way to discover and enable the Resolve
adapter. Install this adapter into the Python environment that will run
`dcc-mcp-resolve serve` so the `resolve` entry point is available there.
The adapter was not published on PyPI at the time of this review; when a
published release is installable, use:

```bash
python -m pip install dcc-mcp-resolve
```

Otherwise, download the wheel from
[GitHub releases](https://github.com/dcc-mcp/dcc-mcp-resolve/releases), verify
its SHA-256 against the published release digest, and install that verified
wheel with `python -m pip install ./<wheel-file>`. From a source checkout, use
`python -m pip install .`.

See [install.md](install.md) for host setup and the `dcc-mcp-resolve serve`
step. Start a configured adapter before running a CLI search. Then use
`dccmcp` (or the legacy `dcc-mcp-cli` compatibility command) to reach it:

```bash
dccmcp search --query "list resolve projects" --dcc-type resolve
```

## Transports

Resolve is reachable two ways, and the one you pick decides what is possible.
The choice is recorded in [ADR 0001](docs/adr/0001-transport.md).

### `external` (default)

The adapter runs in its own process and connects to a running Resolve through
the external scripting API.

- Full coverage of the documented API surface; no human click needed to start.
- **Requires DaVinci Resolve Studio**.
- Requires `RESOLVE_SCRIPT_API` and `RESOLVE_SCRIPT_LIB` to point at the
  installed `Developer/Scripting` directory and the `fusionscript` library.

```bash
export RESOLVE_SCRIPT_API="/opt/resolve/Developer/Scripting"
export RESOLVE_SCRIPT_LIB="/opt/resolve/libs/Fusion/fusionscript.so"
dcc-mcp-resolve serve
```

### `in_process`

This path is intended to run *inside* Resolve as a script launched from
`Workspace > Scripts`, where Resolve injects a `resolve` global. The current
repository and release wheel do not provide that bootstrap script; a working
in-process launch requires separate implementation and real-host validation.

- A declared legacy path on free releases before 21.1 only.
- Needs a human to launch the script from the menu.
- Does not cover render/deliver or the colour page the way the external API
  does.

```bash
# Run inside a supported Resolve Python script, not a separate terminal.
# The bootstrap must expose the host object as builtins.resolve.
# --pid binds lifetime; it does not inject the host object into another process.
```

## Usage

```bash
dcc-mcp-resolve doctor          # readiness report as JSON
dcc-mcp-resolve --version
```

Agents reach the adapter through the shared gateway rather than importing the
package. These examples use a current [DCC MCP CLI](https://github.com/dcc-mcp/dcc-mcp-cli)
with the `dccmcp` command; older installations may provide only the
`dcc-mcp-cli` compatibility entry point:

```bash
dccmcp search --query "list resolve timelines" --dcc-type resolve
# Follow the returned next_step before describing or calling a tool.
dccmcp call <tool-slug> --json '{}'
```

## Bundled skills

Every tool is typed and validated. All of them are read-only.

| Skill | Tools |
|---|---|
| `resolve-session` | `session_info`, `list_projects` |
| `resolve-project` | `project_info` |
| `resolve-media-pool` | `list_media_pool`, `list_folder_clips` |
| `resolve-timeline` | `list_timelines`, `timeline_info`, `list_timeline_items`, `probe_timeline_continuity`, `inspect_clip_color` |
| `resolve-gallery` | `list_gallery_albums`, `list_gallery_stills` |

### Relationship to Resolve's built-in MCP server

Resolve Studio 21.1 ships its own MCP server (`ResolveMCP.exe`, about 14 tools)
whose centrepiece is a `run_script` escape hatch plus script-documentation
retrieval. This adapter deliberately does **not** clone that: it exposes typed,
parameter-validated operations instead of a generic script-execution
passthrough. A test asserts that no bundled tool is named `run_script`,
`exec_script`, `execute` or similar.

## Unverified in CI

CI runs contract checks, lint, packaging and a host-free pytest suite. It does
**not** launch DaVinci Resolve: doing so would need a Studio licence and, for
the `in_process` transport, a GUI session.

The following are therefore **not verified by CI** and rely on manual host
validation:

- Any call that reaches the Resolve scripting API.
- The Studio-only external-scripting gate against a real free-edition host.
- Scripting-directory and `fusionscript` library discovery on a real install.
- Real render, deliver and project-mutation behaviour.

When a host-side check is run manually, record it under `docs/validation/`. Do
not mark an item verified on the strength of a green CI run.

## Development

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python -m ruff check src tests
python -m ruff format --check src tests
python -m build
```

## License

MIT — see [LICENSE](LICENSE).
