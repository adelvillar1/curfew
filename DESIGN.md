# Curfew v2 — Design System (as built)

**Scope:** the visual and interaction system of the made artifact at `5b98265` (Curfew 2.0.0), not a proposal. Where the approved mockup and the built app differ, this document describes the built app and names the gap.

**Sources of truth**
- Tokens: `docs/plans/mockups/2026-12-22-curfew-rewrite/tokens.css`; implemented in `packages/curfew.app/tokens.blood` (`Pal`, `pal(paper)`).
- Shell, overlays, states: `packages/curfew.app/draw.blood`, `main.blood` (window spec 1280×880, min 1024×720).
- Primitives: `packages/curfew.app/widgets.blood` (chips, buttons, checkboxes, treemap, canvas tree, crescent logo).
- Views: `packages/curfew.app/views.blood` (Overview, Processes, Ports), `views2.blood` (Disk, Sessions, Apps, Sweep).
- State / update: `packages/curfew.app/state.blood`; aggregation and copy helpers: `packages/curfew.app/prep.blood`.
- Captures: `~/.hermes/profiles/builder/cache/scratch/{m0,m3,m4b,m5b1,m5b2a}/*.png` (listed in §10); approved mockup PNGs in `docs/plans/mockups/2026-12-22-curfew-rewrite/`.

---

## 1. Direction

Curfew is a single-user, night-or-paper macOS operations console. Its language is a cool forensic instrument: graphite surfaces, one cobalt accent, and four semantic status colours — sage (clear/safe), amber (regenerable/attention), rust (needs review/refusal), slate (protected/live/keep). No warm paper, no brown, no display serif, no card grid.

- **The state is the title.** Each view opens with a sentence about this machine (Overview: "Something is left behind." / "The house is still warm." / "The house is quiet."), then the primary safe next step.
- **Dividers, not cards.** One bordered data panel per region (`bg panel`, 1 px `line`, radius 12) with hairline row separators (`line-soft`). Buttons carry consequence: primary (accent fill) for the safe forward step, outlined for inspect/navigate.
- **Status never relies on colour alone.** A verdict is a 6 px dot plus its word ("Clear now", "Regenerable", "Needs review", "Keep"); warnings, witness state and banners are dot + text. Tiles carry a 3 px semantic top edge and, at ≥96×56, the verdict word.
- **Plain words at the boundary.** The UI says Clear now / Regenerable / Needs review / Keep; rule ids (`disk.temp_precedence`, `proc.orphan_clear`), pids, paths and evidence live in inspectors, the Sweep preview, and `--json`.
- **Two signature visuals:** the Residue atlas (squarified treemap of measured disk bytes in four buckets) and Session trees (root ring + helper circles sized by RSS). Both are doors into detail.

---

## 2. Tokens

`tokens.css` is the mockup source; `tokens.blood` implements the same solid palette for night (`Pal {}` default) and paper (`pal(true)`). The app adds a `scrim` surface for modal overlays. Soft-alpha tokens (`--sage-soft`, `--amber-soft`, `--rust-soft`, `--slate-soft`, `--shadow`, `--glow`) exist in `tokens.css`; the app code uses solid fills, `selection`, and `scrim` only (no soft-wash or glow drawing in `packages/curfew.app/*`).

### Night (default)

| Token | Value | Role |
| --- | --- | --- |
| `--bg` | `#0b0e13` | window canvas |
| `--bg-2` | `#0f131a` | rail surface |
| `--panel` | `#121821` | panel surface, buttons, inputs, modals |
| `--panel-2` | `#18202b` | nav active, group header, hover |
| `--panel-3` | `#1e2734` | selected treemap tile |
| `--line` | `#263140` | panel border, input border |
| `--line-soft` | `#1b2430` | row hairline |
| `--ink` | `#e9eef5` | primary text |
| `--ink-2` | `#bcc7d4` | secondary text |
| `--muted` | `#9aa7b6` | labels, captions |
| `--faint` | `#75818f` | tree connectors, quiet captions |
| `--accent` | `#6aa9ff` | primary button, selection border, link-like action |
| `--accent-ink` | `#07111f` | text on accent |
| `--amber` | `#f2b85c` | Regenerable / attention / conflict |
| `--sage` | `#5fd3a0` | Clear now / verified / applied |
| `--rust` | `#ff7b8a` | Needs review / failed / refused-hard |
| `--slate` | `#8fa3b8` | Keep / protected / live / Reap |
| `--diagram` | `#9fb3c8` | session-tree helper circles |
| `--tile` | `#151c26` | treemap tile fill |
| selection | `rgba(106, 169, 255, .16)` | selected row (`Pal.selection`) |
| scrim | `rgba(0, 0, 0, .42)` | overlay scrim |

### Paper (`CURFEW_THEME=paper` or the theme button)

| Token | Value | Role |
| --- | --- | --- |
| `--bg` | `#f4f6fa` | window canvas |
| `--bg-2` | `#eaeef4` | rail surface |
| `--panel` | `#ffffff` | panel surface |
| `--panel-2` | `#f1f4f9` | nav active, group header, hover |
| `--panel-3` | `#e8edf4` | selected treemap tile |
| `--line` | `#d3dce7` | panel border |
| `--line-soft` | `#e3e9f1` | row hairline |
| `--ink` | `#101720` | primary text |
| `--ink-2` | `#36414f` | secondary text |
| `--muted` | `#4f5b6a` | labels |
| `--faint` | `#7a8695` | quiet captions |
| `--accent` | `#2563eb` | primary action |
| `--accent-ink` | `#ffffff` | text on accent |
| `--amber` | `#c97a00` | Regenerable / attention |
| `--sage` | `#0f7a57` | Clear now / verified |
| `--rust` | `#be123c` | Needs review / failure |
| `--slate` | `#5f7085` | Keep / protected |
| `--diagram` | `#4f6379` | tree helper circles |
| `--tile` | `#f7f9fc` | treemap tile fill |
| selection | `rgba(37, 99, 235, .12)` | selected row |
| scrim | `rgba(15, 23, 42, .30)` | overlay scrim |

Radii: panels/modals 12–14 px, buttons 8 px, nav rows 8 px, chips 12 px (filter chip) / dots 4 px, treemap tiles 5 px, logo/tree shapes on canvas. Inputs are not a separate component; the app has no text field.

### Semantic mapping

| Verdict | Colour | Word | Meaning in the UI |
| --- | --- | --- | --- |
| `ClearNow` | sage | "Clear now" | disposable scratch; preselected on Disk; reclaim (delete) after preview |
| `Regenerable` | amber | "Regenerable" | rebuildable cache; explicit selection; delete is permanent, cost shown |
| `Review` | rust | "Needs review" | inspect; quarantine move where possible; never preselected |
| `Keep` | slate | "Keep" | protected or live; checkbox disabled |

Other semantic colours: witness dot sage (fresh), amber (stale), slate (not started); rescan banner accent; incomplete-scan banner amber; journal unreadable rust; apply outcome sage (ok/verified), amber (refused), rust (failed); restore result sage/amber/rust by code; app state rust for never-used Normal apps, amber for installed-with-date, slate for running/system/protected/package-manager.

---

## 3. Typography

Stack from `tokens.css`: `--sans: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Helvetica Neue", Arial, sans-serif`; `--mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace`; `--serif: var(--sans)` (no serif is used anywhere). The app uses `ui.FACE_REGULAR`, `FACE_MEDIUM`, `FACE_SEMIBOLD`, `FACE_BOLD`, `FACE_MONO`.

| Style (`draw.blood` `skins`) | Size | Face | Colour |
| --- | --- | --- | --- |
| `h1` (view title) | 26 | bold | ink |
| `h2` (panel title) | 12.5 | semibold | ink |
| `body` / `body_bold` | 12.5 | regular / semibold | ink |
| `body_ink2` | 12.5 | regular | ink-2 |
| `hero_p` | 13 | regular | ink-2 |
| `small`, `small_muted`, `small_ink2` | 11.5 | regular | ink / muted / ink-2 |
| `tiny`, `tiny_muted` | 10.5 | regular | ink-2 / muted |
| `mono` | 11 | mono | ink |
| `mono_small` | 11 | mono | ink-2 |
| `mono_muted` | 11 | mono | muted |
| `mono_tiny` | 10 | mono | muted |
| `stat_v` (Overview metrics) | 24 | medium | verdict colour |
| `brand` / `brand_sub` | 13 bold / 10.5 | bold / regular | ink / muted |
| `crumb` | 12.5 | regular | muted |
| `nav` / `nav_on` | 13 | regular / semibold | ink-2 / ink |
| `nav_count` | 11 | mono (right) | muted |
| `kbd` | 10.5 | mono | muted |
| `accent` | 12 | semibold | accent |

Inline sizes: Sweep selected-total 30 semibold; stat columns 24 medium; buttons 12 semibold (primary) / regular (outlined); filter chips 11.5; legend chips 10.5; checkboxes 14 px box; monospace for ids, paths, sizes, ages, counts and `--json`-derived values. Numeric columns are right-aligned and set in SF Mono; the app does **not** enable an explicit tabular-figure font feature (monospace digits align the numeric tables).

---

## 4. Layout

**Window.** Title `Curfew — residue`. Initial 1280×880, minimum 1024×720 (`WindowSpec.Standard`). `CURFEW_SIZE=WxH` overrides only when both are ≥1024×720. The content column scrolls vertically; the rail and topbar are fixed.

**Shell row:** rail `Fixed(214 px)` + main `Fill`.

**Rail** (`draw_rail`), padding left 12 / top 18 / right 12 / bottom 14, background `bg-2`:
1. Brand row: canvas crescent logo 26×26 (accent crescent + ink dot) + `CURFEW` / `residue watch`.
2. 20 pt gap; nav list (gap 2), each row radius 8, padding 10×8, active `panel-2`, hover `panel`:
   - `Overview` — no count
   - `Processes` — process item count
   - `Ports` — port item count
   - `Disk` — `fmt_bytes(scanned)` (clear + regenerable + review + keep)
   - `Sessions` — `<n> trees` (live/protected session rows with a root)
   - `Apps` — app count
   - `Sweep` — no count
3. Spacer; hairline; bottom block: witness dot (6 px) + `Witness armed · N samples` / `Witness stale · N samples` / `Witness not started`; sub-line (`last Ns ago · N orphan candidate(s)` or `last Ns ago · N tracked` / `last sample Ns ago · chain may be cold` / `attribution is inferred/unknown until a sample`); hostname (ellipsed to 30 bytes); `Last scan HH:MM · N ms` (UTC labels — KI-18).

**Topbar** (44 px high, horizontal padding 28): crumb (`<View>`; `Disk / <bucket name>` when drilled) on the left; right: outlined `⌘K  Jump to…`, outlined theme button (`◐ Paper` in night, `◑ Night` in paper), outlined `Rescan` (disabled with label `Scanning…` while a scan is requested).

**Content:** vertical scroll, padding left/right 28, top 2, bottom 24; usable content width `cw = viewport − 214 − 56`. `wide` is `cw >= 860` (window ≳1130 px). At `wide`: Overview splits atlas/trees (`58.7% / rest` with an 18 px gutter) and Processes/Ports/Disk/Apps split table + inspector (320/300/310 px inspectors); below it, sections stack full-width. At 1024×768 the page fits horizontally and scrolls vertically (Start-here and footer are below the fold; capture `m3b-night-1024.png`). Nothing clips horizontally; narrow tiles and table cells use byte-budget ellipsis (KI-19/KI-32).

**Primitives**
- **Panel:** `bg panel`, 1 px `line` border, radius 12; header row padded 15/10-12; hairline under header and between rows.
- **Stats strip (Overview):** hairline top and bottom, four equal columns, each with 7 px dot + label, 24 pt value in verdict colour, tiny sub-line. No boxes/cards.
- **Button:** primary = accent fill, `accent-ink` text, 12 semibold; outlined = panel fill, 1 px line border, ink text, 12 regular; radius 8, padding 10×6, hover border `muted`; disabled opacity `0.42` and no click handler attached.
- **Checkbox:** 14 px box inside 18 px hit area, radius 3, 1.5 px border; checked = accent fill; disabled (Keep rows) opacity `0.45`, no handler.
- **Chip:** 6 px dot + word in the same semantic colour (no filled background); verdict chips use the verdict word; filter chips are pill-shaped outlined controls with active `panel-2` fill.
- **Treemap:** 4 px gutters; full-height proportional columns; ≥4 tiles put tiles 0–3 in a 72% top block and any tail in a bottom strip (`widgets.blood:205`). Tile: radius 5, 3 px verdict top edge, name + size, click-only when a handler is passed; selected = `panel-3` fill + accent border.
- **Session tree canvas** (`paint_tree`, 92 px high): root ring at top centre (`ink-2`; **rust ring when `parent_exited`**), filled centre dot; helper circles `diagram`, radius `2.5 + sqrt(RSS in MB) · 1.9`, capped 8.5, laid out in up to 3 columns with faint connector lines. A ring drawn faint when no root/helpers.
- **Overlays:** full-window scrim + centred panel; click scrim or `Esc` closes. Palette 460 wide (radius 14, pad 8), Uninstall 560 wide, Restore 540 wide (pad 16).

---

## 5. Views and signature visuals

### Overview
- **Hero:** state title (see §1) + wrapped sentence (session trees live and helpers, orphan candidates, clear/regenerable/review bytes); actions: primary `Preview sweep · <clear bytes>` → Sweep; outlined `See all disk residue` → Disk.
- **4-metric strip:** `Clear now` (disk ClearNow bytes; "temp scratch · no owner"), `Regenerable` ("cache · rebuild cost shown"), `Needs review` ("artifacts · worktrees · history"), `Orphan processes` (count; witness state sub-line).
- **Residue atlas** (signature visual): four buckets — `~/.cache` (cache), `~/Library/Caches` (libcache), `Package caches` (pnpm/npm/rustup/bun/cargo), `Project & worktrees` (artifacts, worktrees, session stores). Non-Keep disk/worktree/session items only; temp items are aggregated (`+ N temp · Hermes protected` in the legend) and never a tile. Bucket verdict is the **dominant verdict by bytes** (`review >= regen && review >= clear` → Review; `regen >= clear` → Regenerable; else ClearNow); header reads `<mapped> mapped · <scanned> scanned`; treemap 188 high; legend chips Clear now / Regenerable / Needs review. Footer shows the **selected** bucket: `<name> · <bytes> · <summary>` (dominant + largest minority, e.g. "Regenerable · 5.2 GB needs review"), wrapped "why + top-3 children + other" line, and `Open in Disk →`. Selection falls back to the largest non-empty bucket when the chosen tile has 0 bytes. Empty: "No reclaimable residue found on this scan. Protected paths stay Keep."
- **Session trees** (signature visual): up to 3 trees side by side; if more, header says `showing 3 · ` and `All →` opens Sessions. Each column: name (Hermes/OpenCode/omp/…), `<state> · root <pid>`, `<n> helpers`, RSS; click selects. Footer: selected tree name · state · rule + note, and `Open in Processes →` (disabled when no trees). Empty copy: "No live agent session tree is recorded on this scan…". Legend line reads `○ root   ● child   size = RSS   rust ring = parent gone` (the renderer draws the broken root ring in rust; legend fixed in KI-52).
- **Start here:** table with Temp & scratch aggregate row (`$$TMPDIR scratch (N items)`, rule line, `2d+`, Clear now chip, Preview) when temp items exist, then the three largest disk rows (Disk/Build/Session origin, size, age or `mixed`, verdict, `Preview` for Clear now else `Inspect`). Empty copy: "No reclaimable residue found on this scan."
- Footer: "Measured <date> <HH:MM> on <host>…" and the scope sentence (Hermes excluded; preview is the contract).

### Processes
- Hero with counts (total, launchd-supervised, app-owned, session-owned, orphan candidates) and note that launchd services and app children are shown but never offered; outlined `Listening ports · N`.
- Filter chips: `All · N`, `Session-owned · N`, `Launchd · N`, `Apps · N`, `Orphans · N`. A session drill shows an amber `Drilled from session: <Harness>` chip and `← All processes`.
- Grouped tree table in a panel: groups `Session-owned`, `Launchd services`, `App-owned`, `Orphan candidates`, `Protected`, `Other`; columns PID/process, RSS, Age, Port, Verdict; cap 120 rows with a "Showing 120 of N — narrow with a filter…" note. Empty: "No process matches this filter."
- Inspector (`Selected process · pid N`): title, note, Group, Origin, PID/PPID, RSS, Age, Ports, Verdict, Rule, Evidence confidence, CWD; `Why it exists` chain rows with `? (original parent exited)` / `(unreadable, not gone)`; `Source` kind · name, description, details (label/domain/keep_alive/trigger/program/socket/manager/remote_ip/tty/shell/session/schedule/logs/why); `launchd` label; `Logs` pointer (or "No logs pointer reported."); `Warnings · N`; `File holders`; `Action` / `Why no action`. For a ClearNow Reap candidate the text reads “Reap… re-checks pid, start time, command hash and uid immediately before signalling. Select it, then preview and confirm the exact plan in Sweep.” (KI-51 fixed).
- Below the split: "Nothing orphaned right now." card with the witness explanation.

### Ports
- Hero with counts (listening TCP ports, launchd job, app, session, unowned/dead/missing-owner) + rule sentence; filter chips (`All`, `Launchd`, `App`, `Session`, `Unowned · dead · N`).
- Table panel "Listening TCP · lsof · HH:MM": Port, Address, Process (command by owner pid), Owner (`launchd · label`, `app`, `session`, `unowned`, `owner not reported`, `dead launchd job`, `orphan candidate`), Verdict; row select.
- Inspector (`Selected port · port N`): address:port, Owner, Origin, Process, Verdict, Rule, Evidence; `Socket job / source` note (e.g. `Sockets: port 7000 (launchd starts <program> on a connection)`), source kind · name + details; `Owner process chain` with break markers; `Warnings · N`. Read-only: no action buttons.
- Footer explains that owner kinds come from `lsof` + `launchctl`, and ambiguity stays launchd.

### Disk
- Hero with scanned/clear/regenerable/review/keep bytes, Hermes exclusion sentence, primary `Preview sweep · <clear>`.
- **Map panel:** root state titled `Where the residue is` with "size by measured bytes · click a tile to drill in"; treemap 200 high with the four buckets (tiles with 0 bytes omitted). Drilled state: header has `← All residue`, bucket name, `<N> children · <bytes>`; treemap of children (top 8 by bytes) selects a child. Empty copies for no tiles and no children.
- **List panel:** root state shows the temp aggregate row (`$$TMPDIR scratch (N items)`, rule line, `2d+`, Clear now, Preview, checkbox disabled) and the largest 60 disk rows sorted by bytes; columns checkbox, Path + rule/note sub-line, Size, Age, Verdict, Rule, `Preview` (Clear now) or `Inspect`. Keep rows have disabled checkboxes. Drilled state lists the bucket's children (top 8) with `Inside <bucket>` header, checkbox, path/rule, size, age, verdict, rule, `Inspect`.
- **Action bar:** `<n> listed row(s) selected (+ N temp clear-now items, aggregated above) · only clear-now items are preselected` + `Preview sweep`.
- **Inspector** (`Selected path` / `Bucket`): selected root row or child: size, age, verdict, rule, origin, `Rebuild`/restore cost, `Why` note, protected-set paragraph. Bucket (nothing selected while drilled): size, `Verdict (largest share)`, `By verdict` full mix, rule ("bucket of N measured items"), why, `Inside this bucket` top 8 (name + bytes), protected set. Root no-selection: "Nothing selected." (first row is effectively inspected by default).
- Footer: tile area is measured bytes; regenerable deleted only after selection + preview; review opens inspector first; nothing mutates from this screen.

### Sessions
- Hero adapts to witness state: armed copy names samples, "ended roots and surviving children are listed below; other attribution stays labelled logged/inferred/unknown"; not-started copy says attribution is inferred/unknown, never invented.
- Panel "Agent sessions" with header meta (`witness armed · N samples` / `witness stale · N samples` / `witness not started`): rows per session store — Harness name, store path, `<live|protected · live|history|inferred> · root <pid|no root pid>`, helpers count, RSS, Verdict, action:
  - live rows: `Inspect tree` → Processes filtered to that session;
  - history rows: `History · N` enabled when the witness ledger has events for that harness (N = event count), otherwise disabled `History`.
- `Selected session` panel: title, harness, store, root pid, helpers recorded, memory, rule, evidence confidence, note, warnings.
- `Witness events` section → `Ancestry ledger` panel (`last 7 d · witness off` / `armed · N samples` / `stale · N samples`): up to 8 rows: `orphan-candidate` → "<Harness> root <pid> exited → child <pid> survives · <cmd>"; `root-live` → "<Harness> root <pid> live · N sample(s) · <cmd>"; any other event → "<Harness> root <pid> exited · no surviving child observed". Rows are tagged `observed`; overflow row "`N more witness event(s) in the ledger`". Armed with no events: "witness armed · no root or orphan event observed yet". Not started: "witness not started · attribution is inferred/unknown" plus the legacy row "21 Nov · 1,232 orphaned keep-alives · 580 MB · reaped".
- Footer states evidence precedence observed > logged > inferred > unknown and that Curfew never invents a session link.

### Apps
- Hero counts (installed, never used normal apps, running, >100 MB residue) and the last-used/quarantine rule; outlined `Residue on disk` → Disk.
- Filter chips: `All · N`, `Never used · N`, `Running · N`, `System · protected · N`.
- Table panel "Installed applications · last used from Spotlight · <date>": App + bundle id, Last used (`Today HH:MM`, `Yesterday`, `DD Mon`, or `Never` when Spotlight returns null/zero), Bundle, Residue, Total (bundle + residue), State chip (`Running`, `Protected`, `System · protected`, `Package manager`, `Never used`, `Installed`) plus the app's last-action note (ellipsised 24 bytes), action column: `Quit first` for running; `Uninstall…` when uninstallable; else `System` / `Homebrew` / `Protected`. Cap 120 rows with note.
- Inspector (`Selected app · <eligibility>`): name, bundle path, Bundle id, Version, Last used, Bundle, Residue, Total, Reason, Last action (if any); `Residue left behind` list with exact paths + sizes and `· possible` for name-only matches; `Uninstall` button enabled only when uninstallable, with a refusal sentence when not; `Protected` list.
- **Uninstall modal:** title `Uninstall <App>`, subtitle "Move the app and its residue to quarantine. Restorable until you empty quarantine."; bundle path + size; each residue path + size + `· possible (name match)`; `Total to quarantine`; if refused: `Refused — <reason>`; otherwise plan line `Plan: Uninstall <id> · bundle + K certain residue path(s) · <bytes> · restorable · rule app.uninstall` and planner notes; after apply: `Done/Refused/Failed · <result> · verified=<bool> · <id>` (+ notes/errors); "Not touched: ~/.hermes/**, Curfew's own store, /System apps, running processes. The bundle is moved, not deleted."; action bar note; primary `Move to quarantine` (disabled while refused / busy / done; label `Refused` when refused, `Moving…` when busy) and `Cancel`; after done, `Close`.

### Sweep
- Hero: preview-then-confirm, journal intent → act → verify → outcome, deletions permanent, quarantine restorable, Hermes never swept.
- **Summary panel:** large selected total (`fmt_bytes`), `<N> selected · clear-now N · regenerable N · review N · reap candidate(s) N`. When a preview has been built: `Exact preview` header (`<N> action(s): reap · reclaim · quarantine · uninstall · <bytes>`), up to 12 entries: action word (sage Reclaim, amber Quarantine/Uninstall, slate Reap), id (18-byte ellipsis), target (`pretty(path)` or `pid N · command`), bytes, `restorable`/`irreversible`, `rule <rule>`; overflow "… and N more entr(ies)"; any refusals in rust; notes. Without preview: "No preview yet — press Preview selection. The preview is the contract: what it lists is exactly what Confirm applies."
- **Three groups** separated by hairlines: `Reclaim · delete · N item(s)` (clear-now + regenerable; rows up to 8; empty copy "Nothing clear-now or regenerable selected…"), `Quarantine · move · N item(s) · restorable` (review rows up to 6; empty copy "Nothing review selected. Tick a review row on Disk…"), `Reap · signal · N candidate(s)` (rows up to 5 with `pid · cmd · bytes · SIGTERM then SIGKILL`; empty copy asks to run `curfew witness`).
- **Action bar** (panel-2 fill): reason sentence (no selection / applying / "Selection changed — preview the exact plan again." / "Preview the exact plan first…" / refused entries / nothing actionable / confirm explanation); `Back to disk`; `Preview selection` (enabled only with selection and not applying); primary `Confirm & apply` (enabled only when a preview exists for the current selection, with entries and no refusals; label `Applying…` while in flight).
- **Last apply** panel (after an apply): header `<ok> ok · <n> failed · <n> refused · <n> recovered`; up to 12 outcomes with action, id, result word (`deleted`, `quarantined`, `terminated`, `already-gone`, `refused: …`, `failed: …`), `verified`/`not verified`; notes/errors.
- **Sweep log panel:** header `<N> record(s) · <n> open intent(s)` or `unreadable`; store path line `store <path> · journal.jsonl`; if unreadable: "Journal unreadable — mutation stopped", error, and "An unreadable journal is never overwritten…"; if empty: "No sweeps yet in this install."; else last 14 records: `#seq kind action id result|(open) verified|—` (intent ink-2; verified outcome sage; refused amber; failed rust), "… N earlier record(s)", open-intent warning line. Then a `Quarantine` block: `<N> entr(ies) · restorable`; rows id (26-byte ellipsis), `<N> path(s) · bytes · HH:MM`, `Restored` or `Restore…`; cap 12. Below: `Last restore: <code> · <result>` with restored paths (up to 8) and errors.
- **Restore modal:** `Restore quarantine <id>`; "Move N path(s) back to their original locations. Nothing is overwritten."; paths (up to 8, then "… and N more"); `Quarantined <bytes> · <reason>` + `restorable`; conflict note; primary `Restore N path(s)`, `Cancel`.
- Footer: confirm applies only the exact previewed plan; journal semantics; restore refuses an occupied destination.

---

## 6. Drilldown contract (as implemented)

Every visualization opens a real destination; back paths are explicit buttons (no dead-end chart).

| From | Action | Result |
| --- | --- | --- |
| Overview atlas tile | select tile, `Open in Disk →` | Disk view drilled into that bucket (`disk_drill = bucket key`; topbar `Disk / <bucket>`; `← All residue` returns to root) |
| Overview session tree | select tree, `Open in Processes →` | Processes view with `proc_session = session item id` (matches root pid, direct children, and cwd under the store path), filter `All`, chip `Drilled from session: …` + `← All processes` |
| Overview `All →` (when >3 trees) | click | Sessions view |
| Overview `Preview sweep · <bytes>` / Disk hero / action bar | click | Sweep view (selection as currently checked + guard-approved reap candidates) |
| Sessions `Inspect tree` | click | Same filtered Processes view |
| Processes filter chip, session chip clear | click | Updates/clears the filtered table; inspector falls back to first row |
| Disk root treemap tile | click | Drill into bucket children (one level: bucket → children; child tile click selects the child, not a deeper drill) |
| Disk `← All residue` | click | Clear `disk_drill`; root treemap + top-60 list restored |
| Disk child row / tile | click | Select child → inspector (`Selected path`, verdict, rule, rebuild/restore cost, why, protected set) |
| Disk checkbox | click (non-Keep only) | Toggle id in selection; any change invalidates an existing preview |
| Apps row / `Uninstall…` | click | Inspector residue breakdown; modal preview of bundle + residue, or refusal reason |
| Sweep `Back to disk`, `Preview selection`, `Confirm & apply`, `Restore…` | click | Return to Disk; build exact preview; apply previewed plan; open restore confirmation |
| Overlays | scrim click / `Esc` | Close palette / uninstall / restore overlay |

Only one Disk drill level is stored; drill state is reset when navigating to Disk from the rail/palette.

---

## 7. States

| State | Where | As implemented |
| --- | --- | --- |
| Loading / scanning | content area before first report | Panel "Scanning this Mac" with copy: reads process table, ports, launchd, disk metadata; "A cold scan takes about 10 s on this Mac; a rescan about 1 s. Nothing is changed by a scan."; topbar `Scanning…` disabled |
| Load error | fixture/corpus unreadable | Panel "Cannot read the scan" + error (`fixture corpus unreadable: …`) |
| Rescanning | loaded view while `want_scan` | Banner (accent dot) "Rescanning this Mac…" — "The previous numbers stay on screen until the new read finishes." The startup scanning card is proven in captures; the click/tick-driven rescan repaint path is unverified (KI-16 update) |
| Incomplete scan | `report.scan != "complete"` | Amber banner "Scan incomplete — totals are lower bounds" + `<N> path(s) could not be read (permission): <first>` |
| Unreadable paths (complete scan) | `errors.len() > 0` | Amber dot note "`<N>` unreadable path(s) named in the scan. Totals are lower bounds." |
| Empty | per view | Overview atlas: "No reclaimable residue found…"; trees: "No live agent session tree…"; Start here: rowless message; Processes: "No process matches this filter."; Ports: "No listening port matches this filter."; Disk: no tiles / no children / "Nothing reclaimable on this scan…"; Sessions: "No agent session stores found on this scan."; Apps: "No installed app matches this filter."; Sweep: no selection / no preview / empty journal / empty quarantine; inspector: "Nothing selected." |
| Disabled | buttons, checkboxes, rows | Opacity 0.42 (buttons) / 0.45 (checkboxes), no click handler attached; reason text sits next to the control (Sweep reason, app refusal, Keep checkbox) |
| Partial warning / review | warnings | Warnings listed in inspector (code · text); counts in section label; never a verdict by themselves |
| Busy / in-flight | Sweep, uninstall, restore | `Applying…` / `Moving…`, confirm disabled, `apply_inflight` guard rejects a second confirm; restore confirm requires non-empty id |
| Applied / verified | Sweep Last apply, modal result | Outcome rows with result + verified; `Done`/`Refused`/`Failed` word in modal; `Last action` note on app row (ellipsised) |
| Refused | Sweep preview refusals, app modal, restore | Refusals listed in rust; confirm disabled while refused entries exist; app modal `Refused — <reason>`; restore codes conflict/refused |
| Journal unreadable | Sweep log | Header `unreadable`; "Journal unreadable — mutation stopped"; never overwritten |
| Restore conflict / no-op | Sweep restore result | `Last restore: <code> · <result>` coloured sage/amber/rust; `already-restored` is ok; conflict leaves files untouched |

---

## 8. Motion and refresh

- **Motion:** none. There are no animations, transitions or easing in `packages/curfew.app/**` (only hover backgrounds/borders); the surface repaints on state change. Reduced-motion handling is moot because no motion is drawn.
- **Auto-refresh (implemented in `state.blood`, unverified end-to-end):** the shell schedules a 3 s tick (`sh.every("tick", 3000, ms)`). While the window is focused, loaded and not already scanning, each tick increments `focus_ticks`; a scan is requested after 10 ticks (≈30 s); each automatic refresh doubles the interval, capped at 40 ticks (≈120 s). An unfocused window (`WindowInfo.focused = false`) does not advance; `Rescan` resets the interval to 10 ticks and zeroes the counter; a successful apply/restore triggers reload + rescan. The 3 s tick-driven refresh path has **not** been verified end-to-end on a live window (KI-16 update); scan/preview/apply/restore requests are fulfilled inside `drive()` on the same `Runner.next` return.
- **Snapshot continuity:** a rescan keeps the previous report on screen with the rescanning banner until the new report replaces it.

---

## 9. Keyboard, focus, accessibility

**Keyboard shortcuts (exact bindings in `draw.blood:73-84`)**

| Keys | Action |
| --- | --- |
| `⌘K` | toggle the `Jump to a view` palette (7 fixed destinations; no text filtering — KI-18). Palette lists `Overview ⌘1`, `Processes ⌘2`, `Ports ⌘3`, `Disk ⌘4`, `Sessions ⌘5`, `Apps ⌘6`, `Sweep · preview ⌘⏎`, footer `Esc closes · ⌘R rescans · ⌘1–⌘6 switch views` |
| `⌘1` … `⌘6` | Overview, Processes, Ports, Disk, Sessions, Apps |
| `⌘7` or `⌘⏎` | Sweep |
| `⌘R` | Rescan (resets backoff; disabled while scanning) |
| `Esc` | close palette / uninstall modal / restore modal (`CloseOverlay`) |

The shortcut handlers are registered on the window root; when the palette, uninstall or restore overlay is open, the overlay scrim/panel and `Esc` close it. Selection of rows, tiles and checkboxes is pointer-driven (`on_click`); the app does not implement Tab focus traversal, arrow-key selection or a visible focus ring, and the `WindowInfo` focus flag only gates auto-refresh. Disabled controls attach no handler, so a click is a no-op.

**Accessibility as implemented**
- Status is always dot + word (verdict chips, banners, rail witness); colour is never the only signal.
- Text is real text rendered in the UI tree (not baked into canvas) for tables, badges and sentences; canvas is used only for the logo, session trees and treemap shapes. The labels inside treemap tiles are real text children.
- The theme control's accessible name is its text (`◐ Paper` / `◑ Night`); the palette's button label is `⌘K  Jump to…`.
- Contrast: values in §2 are the full palette; no contrast-ratio audit or automated a11y assertion exists in this repo for the app (only the M0 spike headless test observed `a11y_count > 0`). `faint` is reserved for canvas connectors and quiet captions.
- `NO_COLOR`: the CLI emits plain text with zero ANSI/ESC sequences (byte-checked), so the clause is satisfied for terminals; the app is a GUI (theme from the button or `CURFEW_THEME=paper`) and no system-appearance auto-switch exists. Keyboard focus traversal/visible focus ring is not wired in the app: pkg/ui implements Tab traversal and the ring only for styles declaring `focus_for`, and `curfew.app` declares none. `CURFEW_THEME`, `CURFEW_VIEW`, `CURFEW_DRILL`, `CURFEW_SIZE` are QA/capture overrides read at launch.

---

## 10. Capture evidence

The delivered screens were read from these real captures (not composites):

| Phase | Path (under `~/.hermes/profiles/builder/cache/scratch/`) | Content |
| --- | --- | --- |
| M0 spike | `m0/curfew-v2-spike-window.png` | spike window probe |
| M3 | `m3/night-overview.png` | later overwritten with the scanning-state capture (2560×1760) |
| M3b | `m3/m3b-night-overview.png`, `…overview2.png`, `…overview3.png` | night Overview iterations (tiles reconcile; mixed-share copy; trees) |
| M3b | `m3/m3b-paper-overview.png` | paper theme Overview |
| M3b | `m3/m3b-night-1024.png` | 1024×768 minimum window (vertical scroll) |
| M3b | `m3/m3b-night-processes.png`, `…ports.png`, `…disk.png`, `…disk-drill.png`, `…disk-drill2.png`, `…sessions.png`, `…sessions2.png`, `…apps.png`, `…sweep.png` | every other view in night |
| M4b | `m4b/m4b-sweep-preview.png`, `…sweep-applied.png`, `…sweep-empty.png`, `…uninstall-preview.png`, `…uninstall-result.png`, `…uninstall-refused.png`, `…restore-list.png`, `…restore-confirm.png`, `…restore-result.png`, `…restore-conflict.png`, `…reap-preview.png`, `…reap-applied.png` | Sweep / uninstall / restore / reap QA flows |
| M5b1 | `m5b1/m5b1-overview.png`, `…sessions.png`, `…sessions-notstarted.png` | witness armed ledger + Sessions history/events |
| M5b2a | `m5b2a/pkg-launch-overview.png` | installed `~/Applications/Curfew.app` launched (uid 501), loaded Overview |

Each capture was also downscaled to `*-s.png` for the vision read. Approved mockup references remain at `docs/plans/mockups/2026-12-22-curfew-rewrite/` (`overview-{dark,light}.png`, `processes-{dark,light}.png`, `disk-dark.png`, `disk-drilldown-dark.png`, `sessions-dark.png`, `apps-dark.png`, `apps-uninstall-dark.png`, `ports-dark.png`, `sweep-dark.png`).

---

## 11. Known gaps and deviations (pointers)

Tracked in `docs/known-issues.md`: text truncation uses a byte-budget estimate, not measured width (KI-18, KI-19, KI-32); no SVG nav/topbar icons (text-only theme button); palette has no text filter; clock labels are UTC; Disk inspector lacks a "held open by `<process>`" line (held disk rows are Keep-excluded; Processes inspector lists holders); no headless UI tests (app state wiring exercised by the QA harness); fixture report stays static after apply (KI-31); `History` enabled only from ledger events; `Sweep` QA-only flags `CURFEW_QA_*` (KI-31).

Observed while writing this document — resolved since (kept for history):

1. KI-51 fixed: Clear-now Reap inspector copy now describes the wired Sweep preview/confirm flow.
2. KI-52 fixed: session-tree legend reads “rust ring = parent gone”, matching `paint_tree`.
3. Spec §6.7 clauses: `NO_COLOR` is satisfied for the CLI (plain text, zero ESC/CSI bytes; GUI is not a terminal); there is no keyboard focus traversal/visible focus ring in the app (KI-53 open sub-item); auto-refresh is a 3 s tick × 10 (~30 s) then doubling to 40 ticks (~120 s), paused unfocused — a documented deviation from the spec's "every 3 s with backoff" (verified, KI-16 resolved; KI-53 wording).
4. KI-54 fixed: `curfew apps [--json]` exists since burn-down A; apps are also in `scan --json` (`Apps`) and the Apps view.
