# Blood 0.0.28 as-built captures (2026-12-30)

QA store was a TempDir; fixtures only; no `CURFEW_QA_APPLY`/uninstall/stop hooks; API keys stripped;
`CURFEW_QA_UPDATE=uptodate` unless stated; `CURFEW_QA_KEYRING=fake`.

## 11-view matrix

- 44 captures: 11 views × night/paper × 1280×880/1024×768; full set in
  `~/.hermes/cache/scratch/matrix-0.0.28/` during verification; `matrix-manifest-0.0.28.json`
  records names/bytes/SHA-256; contact sheets `sheet-{night,paper}-{1280x880,1024x768}.png`
  are committed here.
- All 44 cells recaptured on Blood 0.0.28 and vision-read PASS (no clipping, overlap, missing
  glyphs, blank/broken panels or severe reflow).
- Versus the same 44 cells on 0.0.19 (`build/curfew-ui`): all 44 differ, **2.07%–5.47%**
  of pixels (overview-night-1024x768 min, mcp-paper-1280x880 max) — text rasterization/word-splitting delta from pkg/ui
  0.0.28; no layout change. Representative cells committed: overview night/paper,
  startup-night, mcp-night, settings-night.
- States recaptured: `overview-rail-toast-night-1280x880.png` (`CURFEW_QA_UPDATE=available-card`),
  `settings-update-ready-night-1280x880.png` (`ready`), `settings-witness-tall-night-1280x1022.png`
  (`uptodate`, tall; Witness card fully rendered). All vision-read PASS.
- Fixture version text in QA update states remains the pinned fixture 2.0.1; not a release claim.
