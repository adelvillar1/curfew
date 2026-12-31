# Plasma adoption 2.0.6 as-built state captures (2026-12-31)

Build `a50dbbd` (`Curfew.app` 2.0.6), QA TempDir store + fixtures only; no QA apply/uninstall/stop;
`CURFEW_QA_UPDATE` = `available-card` (rail), `ready` (update modal), `uptodate` (tall Witness);
`CURFEW_QA_KEYRING=fake`; API keys stripped. Captured after 9 s settle (first 5.5 s capture caught
transient missing glyphs in the update modal during render; re-capture clean).
Vision-read PASS: rail update notice layout, Settings update-ready modal (QA fixture version 2.0.1),
tall Witness; no clipping/overlap/missing glyphs/broken panels.
