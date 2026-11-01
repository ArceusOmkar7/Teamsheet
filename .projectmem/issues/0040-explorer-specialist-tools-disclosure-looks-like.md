# #0040 Explorer specialist-tools disclosure looks like passive text, so users do not recognize it as the route to Shot explorer.

- 2026-11-01T05:14:04Z `issue`: Explorer specialist-tools disclosure looks like passive text, so users do not recognize it as the route to Shot explorer. [frontend/src/components/explorer/ExplorerView.tsx]
- 2026-11-01T05:14:32Z `attempt`: Restyled the specialist-tools disclosure and each tool as explicit bordered controls, with a ChevronDown indicator and visible “5 tools” cue. [frontend/src/components/explorer/ExplorerView.tsx] (worked)
- 2026-11-01T05:14:51Z `fix`: Explorer now presents “Explore more tools” as an explicit bordered disclosure with chevron/tool count, and Shot explorer as a full bordered button; TypeScript build, lint and Impeccable detector pass. [frontend/src/components/explorer/ExplorerView.tsx]
