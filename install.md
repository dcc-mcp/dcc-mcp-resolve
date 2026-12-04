# Installing dcc-mcp-resolve

Install the [DCC MCP CLI](https://github.com/dcc-mcp/dcc-mcp-cli) first; its
`dccmcp` command is the standard way to discover and enable the adapter. Install
this adapter into the Python environment that will run `dcc-mcp-resolve serve`
so the `resolve` entry point is available there.

The package was not available on PyPI at the time of this review. When a
published release is installable, use:

```bash
python -m pip install dcc-mcp-resolve
```

Otherwise, download the wheel from
[GitHub releases](https://github.com/dcc-mcp/dcc-mcp-resolve/releases), verify
its SHA-256 against the published release digest, and install that verified
wheel with `python -m pip install ./<wheel-file>`. From a local source checkout,
use `python -m pip install .`.

Check what the adapter can see at any time:

```bash
dcc-mcp-resolve doctor
```

The report's `host_available` field tells you whether Resolve is reachable. It
is `false` until the host-side setup below is complete — that is expected, not
an error.

## Pick a transport first

External scripting requires **Studio** on the supported release lines. Free
Resolve before 21.1 has a declared in-process path, requiring host validation.
**Free Resolve 21.1+ cannot run this Python adapter on either transport.** See
[Blackmagic's 21.1 notes](https://www.blackmagicdesign.com/support/content/readme/59dd4eef1f4941c29fb8dc48b33f5c87).
Do not switch transports to work around this version/edition requirement.

The report includes `host_edition`, `external_scripting_allowed`,
`python_scripting_allowed`, and `transport_supported`. Unknown identity produces
`null` capability values, not a positive compatibility claim. An external
connection returning no object cannot identify a free edition by itself.

## Transport 1: external scripting (default, Studio)

The adapter runs in its own process and connects to a running Resolve.

### 1. Locate the scripting directory and library

Resolve installs a `Developer/Scripting` directory and a `fusionscript` library.
The adapter searches the documented defaults for your platform, and honours two
environment variables when your install is elsewhere.

Windows:

```bat
set RESOLVE_SCRIPT_API=%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting
set RESOLVE_SCRIPT_LIB=C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll
```

macOS:

```bash
export RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
export RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
```

Linux:

```bash
export RESOLVE_SCRIPT_API=/opt/resolve/Developer/Scripting
export RESOLVE_SCRIPT_LIB=/opt/resolve/libs/Fusion/fusionscript.so
```

The adapter loads `$RESOLVE_SCRIPT_API/Modules/DaVinciResolveScript.py` and calls
its `scriptapp("Resolve")`.

### 2. Enable external scripting in Resolve

Open `DaVinci Resolve > Preferences > System > General` (macOS) or
`Preferences > System > General`, and under **External Scripting** set it to
**Local** (or **Network** if you are driving a Resolve on another machine).

### 3. Serve

```bash
dcc-mcp-resolve serve
```

Do not pass `--pid` on this transport: the adapter process owns its own
lifetime, and Resolve may restart independently.

Once the configured adapter is running, discover it with the CLI:

```bash
dccmcp search --query "list resolve projects" --dcc-type resolve
```

If your CLI installation exposes only the legacy `dcc-mcp-cli` command, use
that command with the same arguments.

### If it does not connect

`doctor` distinguishes the three cases, because they have different fixes:

- `transport_error` naming `DaVinciResolveScript.py` — the scripting directory
  was not found. Fix `RESOLVE_SCRIPT_API`.
- `failure_stage: transport` with a message about **Studio** — observed host identity
  identifies an edition restriction. Transport 2 is only a declared alternative
  for free releases before 21.1; free 21.1+ cannot run this Python adapter.
- `host_available: false` with no error — Resolve is simply not running, or
  external scripting is disabled in Preferences.

## Transport 2: in-process scripts

Use this on a supported Studio host, or the legacy free-edition path before
21.1. Free 21.1+ does not support Python scripting. The
adapter is intended to run as a script launched from Resolve's own Scripts menu,
where Resolve injects a `resolve` global. The current repository and release
wheel do not provide the required bootstrap script. These prerequisites do not
constitute a complete or validated in-process installation.

### 1. Install the adapter into Resolve's script environment

The script must be importable by the interpreter Resolve uses for Python
scripting. Resolve ships its own interpreter (ResolvePython 3.14 in 21.1);
community practice clusters on 3.9–3.11. This package keeps
`requires-python = ">=3.7"`, and the bridge is imported lazily so a
version mismatch produces a clear `doctor` finding rather than an import crash.

### 2. Host integration still required

```bash
# Invoke within a supported Resolve Python script, not a separate terminal.
# Supply the host object as builtins.resolve and bind --pid to the host PID.
```

`--pid` is required on this transport: the service's lifetime is bound to the
Resolve process. It does not attach Python to that process or supply its
`resolve` object. Bootstrap installation and host-thread dispatch require
separate real-host validation; setting an environment variable is insufficient.

## Verifying

`dcc-mcp-resolve doctor` reports, for the active transport:

- `transport` — which channel is in use.
- `host_version` / `host_available` — whether Resolve answered.
- `host_edition` — `studio` or `free`.
- `external_scripting_allowed` — whether this host should accept `external`.
- `host_version_supported` — whether that version sits on a supported line.
- `scripting_dirs_found` — which scripting directories exist on this machine.

## Uninstall

```bash
pip uninstall dcc-mcp-resolve
```

If you created your own in-process bootstrap, remove it from Resolve's Scripts
directory. Keep any Python configuration that other Resolve scripts still use.
