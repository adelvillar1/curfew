# Curfew — Settings + in-app updates mockup (2026-12-24)

Static mockup for plan `docs/plans/2026-12-24-settings-and-updates.md` (M0).
Opened in the browser over `http://127.0.0.1:8178/2026-12-24-settings-and-updates/index.html`
(served from `docs/plans/mockups/` so `../2026-12-22-curfew-rewrite/tokens.css` resolves).

Query params: `theme=night|paper`, `size=1024` (stacked two-column cards), `view=service|modal`,
`modal=checking|download|verifying|ready|installing|done|failed|checkerror`.

## Captures (1280×880 unless named)

| File | What it shows |
| --- | --- |
| `settings-night-1280x880.png` | Settings, Night, scrolling page (Appearance, Background refresh, AI alternatives, Updates; Protection/About below the fold) |
| `settings-paper-1280x880.png` | Settings, Paper |
| `settings-night-1024x768.png` | Settings, Night, 1024×768 (11-item rail + witness footer fit; cards stacked) |
| `settings-paper-1024x768.png` | Settings, Paper, 1024×768 |
| `update-available-night-1280x880.png` | Update available card (read-only GitHub source, asset, checksum asset, ad-hoc label, notes, Download & verify / Not now) |
| `update-preview-night-1280x880.png` | Ready to install — exact preview (current/target/bundle/path/SHA-256/source/backup) + rollback promise |
| `update-installing-night-1280x880.png` | Installing 2.0.1 (backup → swap → open, disabled Installing… button) |
| `update-done-night-1280x880.png` | Installed 2.0.1 (verified + opened, update-log line, Close) |
| `update-failed-night-1280x880.png` | Update failed — checksum mismatch, installed 2.0.0 untouched, Close / Try again |
| `update-error-night-1280x880.png` | Update check failed — GitHub API rate limit HTTP 403, nothing downloaded |

## As-built M4 verdicts

See `verdicts-2026-12-24.md` in this directory for the as-built 44-view matrix + Settings/update state capture verdicts (real app, TempDir store, vision-read sequentially), the defects found/fixed (modal scrim, Last checked formatting, key placeholder), and the capture provenance.

## Vision reads (M0 gate, sequential `vision_analyze` calls)

- `settings-night-1280x880`: PASS — 11-item rail with Settings active; Appearance, Background refresh, AI alternatives (masked key + Show/Save/Clear, status line, TTL, Clear advisor cache), Updates (read-only `GitHub · adelvillar1/curfew`, auto-check Off default, Check now); Protection/About below the fold (scroll page). No clipping/overlap.
- `settings-paper-1280x880`: PASS — light theme legible (cards, helper text, badges, buttons, inputs); 11-item rail; Settings active.
- `settings-night-1024x768` (first read): defects found — witness footer rendered below the viewport (grid row grew with content), Provider URL clipped at 1024, bare-dot toggles read ambiguous, status line orphan wrap. **Fixed in the mockup** (grid row `minmax(0,1fr)` + `min-height:0` + rail `overflow:hidden` → witness pinned at y705–756 of 768; URL wraps in a value box; toggle gets a track; helper/status copy shortened). Re-read: PASS — 11-item rail, footer pinned, URL complete, toggles readable; only the documented page scroll fold (`Clear advisor cache` below 768) remains.
- `update-available`: PASS — title, source, 2.0.0 → 2.0.1, asset name/size, checksum asset, `ad-hoc signed, not notarized`, notes, Download & verify / Not now.
- `update-preview`: PASS — Ready to install 2.0.1, checksum matches, dev.curfew.app 2.0.1, exact preview fields, rollback promise, Cancel / Install & relaunch.
- `update-installing`: PASS — spinner, backup → swap → open description, disabled Installing…, no clipping.
- `update-done` (first read): amber rollback note wrongly present in Done. **Fixed** (`#m-warn` hidden for checking/download/verifying/done/failed/checkerror). Re-read: PASS — no amber note, Installed 2.0.1, verified/opened, update-log mention, Close.
- `update-failed` (re-read): PASS — no amber note, checksum mismatch, 2.0.0 untouched, Close / Try again.
- `update-error`: PASS — Update check failed, GitHub API rate limit (HTTP 403), nothing downloaded, Close.

Limitation: the mockup is a static HTML approximation of the Blood app (fonts/sizes differ from `pkg/ui`); the real Settings view captures are the acceptance evidence at M4.

## 2.0.2 as-built capture (2026-12-24)

- `as-built-witness-card-2.0.2.png` — Settings scrolled to the bottom at 1280×880 (night, fixture TempDir store): the new **Witness** card between Protection and About, with `Arm witness`, `Not started` chip/title/sub-line, saved Off line and help text; About complete below it. Vision-read clean (no clipping/overlap/truncation). The underlying 44-view/24-state matrix was captured for 2.0.1; the Witness card adds a seventh Settings card.

## 2.0.3 rail update notice (2026-12-24)

- `as-built-rail-update-toast-2.0.3-{night,paper}-1280x880.png` and `...-night-1024x768.png` — QA `CURFEW_QA_UPDATE=available-card` Overview captures with the new bottom-left rail notification card (`Update available` / `v<version> · Settings` / arrow). Vision-read clean at 1280×880 (night) and 1024×768 (night): complete card, no overlap with nav or witness footer/hostname/last-scan, no clipping. Clicking opens Settings and the Updates modal (verified by state test).
