# Changelog

## [0.1.4](https://github.com/dcc-mcp/dcc-mcp-resolve/compare/v0.1.3...v0.1.4) (2026-12-14)


### Features

* add timeline continuity QC and read-only clip color inspection ([#10](https://github.com/dcc-mcp/dcc-mcp-resolve/issues/10)) ([2b8f99e](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/2b8f99e38453fc62dbb05f9d47396a44fbc6bafb))


### Documentation

* clarify install order and adapter environment ([0ffaa62](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/0ffaa6258f042079401d1d4597716f7e0ceae6bb))
* make DCC MCP CLI the standard install path ([88fad45](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/88fad45561671fa33f4d386787c3d93e735a3281))

## [0.1.3](https://github.com/dcc-mcp/dcc-mcp-resolve/compare/v0.1.2...v0.1.3) (2026-12-05)


### Bug Fixes

* require dcc-mcp-core 0.22.2 for the shared registry ([#8](https://github.com/dcc-mcp/dcc-mcp-resolve/issues/8)) ([0339a36](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/0339a360ef9767d208953f39c81a17b43cad717d))


### Documentation

* clarify Resolve installation and skill contracts ([983ff12](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/983ff128bbbd99d0452d540f59a7a41e8a84ff25))
* clarify Resolve root folder selection ([8d10c8a](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/8d10c8a4cac623cca3396b5d4e4d905bb7c60291))

## [0.1.2](https://github.com/dcc-mcp/dcc-mcp-resolve/compare/v0.1.1...v0.1.2) (2026-10-17)


### Bug Fixes

* respect free Resolve 21.1 Python scripting restriction ([#2](https://github.com/dcc-mcp/dcc-mcp-resolve/issues/2)) ([36ff09c](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/36ff09c5efed77242ab5de02809c3cb8c777396b))

## [0.1.1](https://github.com/dcc-mcp/dcc-mcp-resolve/compare/v0.1.0...v0.1.1) (2026-10-10)


### Features

* DaVinci Resolve adapter with external and in-process transports ([befd93b](https://github.com/dcc-mcp/dcc-mcp-resolve/commit/befd93bc6dcd5d5231d5e38f31cbd8771d02ed45))

## 0.1.0 (2026-10-11)

### Features

- Initial release of the DaVinci Resolve adapter for DCC-MCP.
- External scripting transport (default) and in-application script transport,
  selected through `DCC_MCP_RESOLVE_TRANSPORT`.
- Studio-only external scripting gate: `doctor` reports `host_edition` and
  `external_scripting_allowed`, and stages a free-edition host on the external
  transport as a transport failure with a `switch-to-in-process` next step.
- Five read-only inspection skills: `resolve-session`, `resolve-project`,
  `resolve-media-pool`, `resolve-timeline`, `resolve-gallery`.
- `dcc-mcp-resolve doctor` readiness report validated against the Install SOP
  schema published by `dcc-mcp-core`.
