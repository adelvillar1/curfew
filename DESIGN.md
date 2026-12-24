# Curfew v2 — Design System (as built)

**Scope:** the visual and interaction system of the made artifact (Curfew 2.0.0 at `f14f021`, the N5a polish in `5ef9e3c`/`bec3801`, and the memory-relief M2–M4 work in `e5f9cdf`, `544a694`, `5d193a3`, `2b61916`, `bf21bb0`), not a proposal. Where the approved mockup and the built app differ, this document describes the built app and names the gap.

**Sources of truth**
- Tokens: `docs/plans/mockups/2026-12-22-curfew-rewrite/tokens.css`; implemented in `packages/curfew.app/tokens.blood` (`Pal`, `pal(paper)`).
- Shell, overlays, states: `packages/curfew.app/draw.blood`, `main.blood` (window spec 1280×880, min 1024×720).
- Primitives: `packages/curfew.app/widgets.blood` (chips, buttons, checkboxes, treemap, canvas tree, crescent logo).
- Views: `packages/curfew.app/views.blood` (Overview, Processes, Ports), `views2.blood` (Disk, Sessions, Apps, Sweep), `views3.blood` (Startup, MCP, shared panel widgets, `info_box`), `views4.blood` (Memory: pressure state, metrics, selected-app inspector + AI alternatives card right after the metrics, then atlas, history panel, top apps/processes, restart affordance).
- Modals: `packages/curfew.app/modals.blood` (Startup action preview/refusal, MCP uninstall preview/refusal, restart app/service preview/refusal/outcome).
- View data loaders: `packages/curfew.app/load.blood` (fixture QA home, Startup/MCP plan requests, Memory fixture/history load, restart fixture snapshot, advice fixture doc, filters). Pure Memory view derivations live in `packages/curfew.memory/view.blood`; the treemap label helper is `curfew.model.tile_label_lines`.
- State / update: `packages/curfew.app/state.blood`; aggregation and copy helpers: `packages/curfew.app/prep.blood`.
- Captures: the per-phase capture sets listed in §10 under `~/.hermes/profiles/builder/cache/scratch/{m0,m2,m3,m4,m4b,m5b1,m5b2a,n4,m5}/`; the final **M5** 40-view + 26-control recapture (after the M5c polish) is in `scratch/m5/` and recorded in `docs/plans/2026-12-23-memory-relief.md` under `Evidence — M5` / `Evidence — M5c`; approved mockup PNGs in `docs/plans/mockups/2026-12-22-curfew-rewrite/`; the Memory/Startup/MCP mockup HTML (the source of truth for those three views) in `docs/plans/mockups/2026-12-23-memory-relief/`.

---

## 1. Direction

Curfew is a single-user, night-or-paper macOS operations console. Its language is a cool forensic instrument: graphite surfaces, one cobalt accent, and four semantic status colours — sage (clear/safe), amber (regenerable/attention), rust (needs review/refusal), slate (protected/live/keep). No warm paper, no brown, no display serif, no card grid.

- **The state is the title.** Each view opens with a sentence about this machine (Overview: "Something is left behind." / "The house is still warm." / "The house is quiet."), then the primary safe next step.
- **Dividers, not cards.** One bordered data panel per region (`bg panel`, 1 px `line`, radius 12) with hairline row separators (`line-soft`). Buttons carry consequence: primary (accent fill) for the safe forward step, outlined for inspect/navigate.
- **Status never relies on colour alone.** A verdict is a 6 px dot plus its word ("Clear now", "Regenerable", "Needs review", "Keep"); warnings, witness state and banners are dot + text. Tiles carry a 3 px semantic top edge and, at ≥96×56, the verdict word (complete, never shortened); a tile that is too short for that row (≥96 wide, <56 high) folds the verdict word into its size line (`2.8 GB · Needs review`, or the complete verdict word alone when the pair does not fit) so the verdict is never colour-only. Treemap tile names are whole-word (`curfew.model.tile_label_lines`): the full name when it fits, the bucket's short label when it does not, a two-line wrap on tall tiles (≥76 px), a word-boundary ellipsis on short tiles — never a mid-word cut unless one token is longer than the tile (KI-123). Startup verdicts and MCP statuses are chips (dot + word); chips and counts use singular/plural agreement (`1 helper`, `13 orphan candidates` — no `(s)` placeholders).
- **Plain words at the boundary.** The UI says Clear now / Regenerable / Needs review / Keep; rule ids (`disk.temp_precedence`, `proc.orphan_clear`), pids, paths and evidence live in inspectors, the Sweep preview, and `--json`.
- **Three signature visuals:** the Residue atlas (squarified treemap of measured disk bytes in four buckets), Session trees (root ring + helper circles sized by RSS) and the Memory atlas (one stacked bar of the top apps' summed RSS, other processes and free/reclaimable). All three are doors into detail.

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

Other semantic colours: witness dot sage (fresh), amber (stale), slate (not started); rescan banner accent; incomplete-scan banner amber; journal unreadable rust; apply outcome sage (ok/verified), amber (refused), rust (failed); restore result sage/amber/rust by code; app state rust for never-used Normal apps, amber for installed-with-date, slate for running/system/protected/package-manager. Memory: the pressure state word is sage (`green`) / amber (`amber`) / rust (`red`) together with the rule reason (never colour-only); app state chips are dot + word (`Restart candidate`, `Watch`, `Normal`) and `mem.growing` is an extra line; the alternatives chips are `System` sage, `Installed` accent, `Not installed` slate; the advice card state dot is sage (`Generated on request`), amber (`Cached answer — not a fresh call`), accent (`Asking the configured model…`) and rust (`Advisor unavailable`, `Advisor reply rejected`) — the idle card has no state dot.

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

**Rail** (`draw_rail`), padding left 12 / top 32 / right 12 / bottom 14, background `bg-2`. The 32 pt top padding puts the brand row below the stock macOS traffic lights (dots occupy y 9–22.5 pt in the 2× captures; measured clear gap 12 pt, KI-125 fixed 2026-12-24):
1. Brand row: canvas crescent logo 26×26 (accent crescent + ink dot) + `CURFEW` / `control your unruly mac` (10.5 regular muted, single line).
2. 12 pt gap; nav list (gap 1), each row radius 8, padding 10×8, active `panel-2`, hover `panel`:
   - `Overview` — no count
   - `Processes` — process item count
   - `Memory` — `<free>% free` (`memory_doc.Pressure.FreePct`; `—` before the first memory read)
   - `Ports` — port item count
   - `Disk` — `fmt_bytes(scanned)` (clear + regenerable + review + keep)
   - `Sessions` — `<n> trees` (live/protected session rows with a root)
   - `Startup` — startup item count (`startup_doc.items.len()`)
   - `MCP` — MCP server count (`mcp_doc.servers.len()`)
   - `Apps` — app count
   - `Sweep` — no count
   Nav order is **11 items**: Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep, **Settings** (`⌘,`). `⌘1…⌘9` map to items 0–8, `⌘0` maps to item 9 (Sweep), `⌘,` to item 10 (Settings); `⌘3` Memory, `⌘6` Startup, `⌘7` MCP; `⌘⏎` stays bound to Sweep and `⌘K` lists the same 11 entries (`packages/curfew.model/palette.blood`).
3. Spacer; **conditional update notice (2.0.3)**: visible only when `update_notice_visible(s)` (a completed GitHub check found a newer stable release with no error) — rounded card (`panel` fill, 1 pt `accent` border, radius 10, padding 9×7) with accent dot, `Update available` (semibold ink), `v<version> · Settings` tiny muted, right arrow `→`; the whole row is clickable (`msg0(.OpenUpdateNotice)` → Settings view + updates modal / Ready preview if staged). Hidden for up-to-date, checking, offline or errored states; text is never colour-only.
4. Hairline; bottom block: witness dot (6 px) + `Witness armed · N samples` / `Witness stale · N samples` / `Witness not started`; sub-line (`last Ns ago · N orphan candidate(s)` or `last Ns ago · N tracked` / `last sample Ns ago · chain may be cold` / `attribution is inferred/unknown until a sample`); hostname (ellipsed to 30 bytes); `Last scan HH:MM · N ms` (UTC labels — KI-18).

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

### Memory
- **Header:** title `Memory`, a state line naming the pressure state word **and** the rules' reason (e.g. `Memory is under pressure — swap used 66% >= 30% (amber)`; green / amber / red words, never colour-only), scope sentence and a capture stamp.
- **4 metric cards:** `Physical` (`16 GB · 1048576 pages · 16 KB`), `App memory` (`2.2 GB · 4 apps · 7 procs` — the label says summed), `Swap used` (`1.3 GB of 2 GB · 66.0%`), `Free` (`54%` + source `memory_pressure · amber`; when `memory_pressure -Q` fails the source line names the `vm_stat` proxy — KI-96).
- **Memory atlas** (third signature visual): one horizontal stacked bar of the top apps' summed RSS, `Other processes` (= total RSS minus the shown apps) and `Free / reclaimable` (free% of RAM), with a wrapped legend carrying the same bytes and an independence note (the segments are independent measures normalized together; app totals are summed RSS and never physical memory — KI-111). Sits below the inspector/advice row.
- **Memory history panel** (below the atlas, full width): headline (`No history yet — start \`curfew witness\` for trends` / `Witness armed · 3 samples` / `History not ready · …` / `Ready · no growth flagged` / `History Growing · …`), one field line `Available · Ready · Samples · Span · LatestAge · Window`, and the note; `mem.growing` is never shown without `Ready`.
- **Top apps table** (below history, display cap 5 rows): App + bundle id, summed RSS bar/bytes, procs, oldest, state chip (`Restart candidate` / `Watch` / `Normal`) plus a `mem.growing` line when flagged; then the flags note (`flags are review labels only: no automatic action`) and the RSS caveat (`rss: summed RSS; shared pages counted per process — app totals are not physical memory`).
- **Order — first viewport (M5c):** hero → 4 metric cards → **selected-app inspector + AI alternatives card** → memory atlas → history → top apps → top processes. Wide (1280): the card sits beside the inspector in the same row; narrow (1024): inspector then card, and the inspector puts its facts and its in-app processes in two columns (`iw >= 600`). At 1280×880 the whole inspector and the whole advice card (header, advisory label, alternatives, `sees only:`/`never:`/`advisory only`) are above the fold; at 1024×768 the inspector is fully visible and the advice card shows its header, label, provenance and the first alternatives above the fold (the card continues below and the content column scrolls — KI-118).
- **Selected-app inspector:** header `Selected app · <name>` with the counted sub-line `N processes · RSS` (approved mockup: `Selected app · Firefox` / `16 processes · 1.57 GB`; the compact metric card keeps `N procs`), path/version, state chip, protected notice (`Protected runtime (Hermes / Curfew) — shown for review; Curfew never restarts it and offers no restart action for it.`), Total RSS / % RAM, Oldest, History trend line, Largest process, Restart path (`app:<bundle>` / `service:<label>` / `app (no target)` for a bundle without metadata — KI-99 / `none (inspect only)` for standalone), wrapped Flags, `Inspect in Processes`, a read-only note, the app's top processes, and the restart affordance: `Restart <App>…` (primary; enabled only when `restart_app_ui_block` returns `""`) with `Restart opens a preview (graceful quit → reopen, or a named refusal); nothing runs until Confirm.` A blocked row shows a disabled button and `No restart — <Word> (restart guard)`.
- **AI alternatives card** (beside the inspector at wide, directly under it at narrow, after the metrics): title `Better-citizen alternatives`, button (`Suggest alternatives` idle / `Asking…` loading, disabled / `↻ Regenerate` for result, cached, unavailable, error), the label `AI suggestion · advisory, not a benchmark`, a state dot + headline (`Generated on request`, `Cached answer — not a fresh call`, `Asking the configured model…`, `Advisor unavailable`, `Advisor reply rejected`), two provenance lines (`generated HH:MM:SS · fresh|cached`, `model deepseek-v4.1-flash`), the alternative rows (name, chip `System` / `Installed` / `Not installed`, confidence %, `why`, `tradeoff`), the error / idle branch (`Nothing was fabricated: …` / `Generated on request: press Suggest alternatives.`), then the two redaction lines `sees only: …` and `never: …` and `advisory only — no install, no settings change, no restart; rules stay authoritative.` There is **no install button**, no URL and no command, and the card never replaces the restart action. At 1280×880 the whole card is above the fold; at 1024×768 the card continues below the fold after the first alternatives (KI-118).
- **Top processes table** (display cap 5 rows): PID, Process (+ selected highlight), App / source (`launchd` for a shown user job, its label in the process sub-line — KI-115), RSS, Age, Flags, and a `Restart` column: `Restart app…` / `Restart service…` (only for a launchd user job in `Services`) / `Inspect only` (standalone process) / the short block word for a guarded row. Standalone processes have no restart action (C7).
- **Empty / error states:** `No memory snapshot available` plus the collector errors/notes when the memory fixture dir is absent; a loading copy before the first memory read; no invented numbers.
- **Restart preview modal** (`restart_modal_overlay`, ≈600 px, radius 14, scrim): title `Restart <App|label>?`; meta `app · <bundle> · N processes · RSS · oldest` or `launchd user service · gui/<uid>/<label> · pid N · RSS`; path/program line; pids line (`pids <list> · N processes · RSS summed RSS · oldest`); an unsaved-work box; extra warnings (graceful-only / no force-kill; launchd kill-and-restart); numbered planned commands (`/usr/bin/osascript -e 'tell application id "<bundle>" to quit'` then `/usr/bin/open -a <path>`; `/bin/launchctl kickstart -k gui/<uid>/<label>`); `Not reversible — …`; the guard line in full (3 wrapped lines); notes (`… and N more note`); the fixture note; after apply an outcome block (`Done/Refused/Failed · result · verified · journal`, `pids old → new · new rss`); footer `Cancel` + `Restart <App>` (disabled and labelled `Preview only` in fixture mode). A guarded target renders `Protected — <reason>` with a single `Close` and **no Confirm button at all**.
- **Keyboard / palette:** Memory is the 3rd destination (`⌘3`); the palette lists 10 entries.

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

### Startup
- **Header:** title `Startup`, state line (`<n> startup items need review` with an amber dot, or `No startup item needs review` in sage), scope sentence (user agents, system-wide jobs, login items, protected/admin counts, legacy labels, restart loops, missing targets), the BTM tag (`sfltool BTM unavailable` / `BTM available`) and, in the header stamp column under it, `Open Login Items settings` (opens `x-apple.systempreferences:com.apple.LoginItems-Settings.extension`) — visible without scrolling at 1280 and 1024 (N5b). The full BTM note `Background Items list unavailable: sfltool dumpbtm hung >20 s and is never invoked. Open System Settings → General → Login Items for Apple's view.` (never `sfltool`; see §11) and the same button stay in the inspector.
- **4 metric cards:** `Startup items` (`<u> user · <s> system · <l> login`), `Running now` (`<n> procs · <rss> RSS`), `Holding` (`<rss>` + `<n> procs · <p> port(s)`), `Need review` (`<a> retired · <b> orphaned · <c> loop`).
- **Filter chips** (`All · N`, `Login items · N`, `User agents · N`, `System-wide · N`, `Running · N`, `Review · N`, `Disabled · N`) + local search field on its own row at narrow widths (type/Backspace/Esc; ignored while the palette or a modal is open).
- **Table panel** `Startup inventory` (`launchd + login items · Apple hidden`): columns Item (label/name + plist path, middle-ellipsized keeping the `.plist` tail), Type, Scope, State (`startup_state_cell`: `pid N · 20 MB`, `loaded idle · 5 runs`, `missing program · exit 127`, `unloaded`, `disabled`), Verdict chip (Protected, Retired app, Restart loop, Orphaned, Admin required, Disabled, App-managed, Normal — dot + word, colour plus text). Row select; `Review` is the model's review flag (Retired app / Restart loop / Orphaned).
- **Inspector** (`Selected item · <kind> · <Scope>`): facts (Trigger, Program, Holding, Scope, State, Runs, Last exit, Owner, Rule), `Why it exists`, notes, `Other startup items` cross-links, and for inspect-only items the sentence `Inspect only: <Verdict> (<rule>) — never disabled, quarantined or removed`. Actions are gated by `startup_can_act` (user agent → `Disable agent…`, `Enable agent…`, `Quarantine plist…`; login item → `Remove login item…`; always `Reveal plist`, and `Open Login Items settings`).
- **Action modal** (600 px, radius 14, scrim): title `<Verb> <target>?`; meta line `<kind> <scope> · <target> · <state>`; planning line while the exec planner runs; either the refusal block (`Refused — <code>: <reason>`, nothing is changed, notes) or the plan (verdict chip, `plan: <action> · <kind> <scope> · <label>`, plist path, warning box, planned `launchctl`/`osascript` commands with overflow count, wrapped warnings/notes, `Reversible — …`/`Not auto-reversible — …`, guard sentence, fixture note); footer `Confirm` (disabled while planning/refused/done/fixture; label `Preview only` in fixture mode) + `Cancel`. The **body scrolls inside the window** (`max_h` from the window height) and the footer buttons stay pinned; when the body is taller than the window a hint line reads `The preview is taller than the window — scroll this panel for the rest; the buttons below stay pinned.` (KI-87 fixed in N5a; the scroll viewport clips in pixels, so at 1024×768 the fold can slice the next body line — KI-93).
- Empty state: `Loading the startup inventory…` / `Startup inventory unavailable` panel when the fixture dir is absent.

### MCP
- **Header:** title `MCP`, state line (`<n> servers need review` / `No MCP server needs review`), scope sentence (harnesses scanned, running servers, config entries, shared servers, the "configured idle is not unused" rule), metadata `sampled HH:MM`, `ps ancestry + config readers`, `<n> harnesses scanned`.
- **4 metric cards:** `Running servers` (`<n> procs · <rss>`), `Harnesses` (`<n> registered`), `Review` (`<n> disabled · orphaned · broken`), `Config entries` (`Hermes 6 · Codex 3 · OpenCode 1` style breakdown).
- **Filter chips** (`All · N`, `Running · N`, `In use · N`, `Review · N`, `Configured idle · N`, `Disabled · N`) + local search on its own row at narrow widths.
- **Table panel** `MCP servers`: Server (name + canonical command, session paths shortened to `~`/`<store>`), Running (count + RSS), Used by (harness chips with a source code: `cfg`, `obs`, `cfg+obs`; `launchd`/`app-managed` owners show as their own chip), Config (`~/.hermes/config.yaml` or `observed` when only parent-observed), Status chip (Broken, Orphaned, Disabled, Remote idle, App-managed/launchd, In use, Configured idle).
- **Inspector** (`Selected server`): facts (size/pid, program, transport, ports, install source, harness config), `Which harness uses it` (family, entry name, enabled/DISABLED, pids, observed parents), notes, rule, the harness note `configured idle is not unused`, and a `Review queue: Disabled / Orphaned / Broken` block with `not started since boot is an observation only`. Buttons: `Uninstall MCP…` (enabled for non-app-managed entries; app-managed/launchd entries show the refusal reason instead), `Reveal configs`, `Open in Processes`.
- **Review / unused panel:** Disabled · Orphaned · Broken rows; Configured idle is listed separately and labelled *not unused*; "not started since boot" is never a verdict.
- **Uninstall modal** (620 px): title `Uninstall <name>?`; meta `<n> config harness(es) · <n> running pids · <install source>`; harness checkbox list (with each config path) or `All referencing config harnesses (--all)` when more than one config harness references it, a `Stop the orphaned process (--stop)` checkbox for an Orphaned server, or `No editable config references this server — the planner refuses…`; observed-only harness notes (`read-only/manual, no editable config; its pids are not stopped`); install-quarantine opt-in checkbox with the install-source explanation; a standing note box (SIGTERM only, 5 s wait, no SIGKILL, no harness/gateway restart, Hermes runtime/cache untouched, no `--no-stop`, whole-file 0600 backups in a 0700 dir never printed); then either the refusal block or the preview contract (numbered steps: quarantine configs with backup path/bytes/original mode, stop pids with harness and RSS, install-dir move), wrapped warnings/notes, `Reversible — …`, `Plan steps (human steps, not a shell block)` numbered from `Commands`, and the fixture note; footer `Preview only`/`Uninstall MCP` + `Cancel`. Same pinned footer + scrolling body + hint line as the Startup modal.

### Apps
- Hero counts (installed, never used normal apps, running, >100 MB residue) and the last-used/quarantine rule; outlined `Residue on disk` → Disk.
- Filter chips: `All · N`, `Never used · N`, `Running · N`, `System · protected · N`.
- Table panel "Installed applications · last used from Spotlight · <date>": App + bundle id, Last used (`Today HH:MM`, `Yesterday`, `DD Mon`, or `Never` when Spotlight returns null/zero), Bundle, Residue, Total (bundle + residue), State chip (`Running`, `Protected`, `System · protected`, `Package manager`, `Never used`, `Installed`) plus the app's last-action note (ellipsised 24 bytes), action column: `Quit first` for running; `Uninstall…` when uninstallable; else `System` / `Homebrew` / `Protected`. Cap 120 rows with note.
- Inspector (`Selected app · <eligibility>`): name, bundle path, Bundle id, Version, Last used, Bundle, Residue, Total, Reason, Last action (if any); `Residue left behind` list with exact paths + sizes and `· possible` for name-only matches; `Uninstall` button enabled only when uninstallable, with a refusal sentence when not; `Protected` list.
- **Uninstall modal:** title `Uninstall <App>`, subtitle "Move the app and its residue to quarantine. Restorable until you empty quarantine."; bundle path + size; each residue path + size + `· possible (name match)`; `Total to quarantine`; if refused: `Refused — <reason>`; otherwise plan line `Plan: Uninstall <id> · bundle + K certain residue path(s) · <bytes> · restorable · rule app.uninstall` and planner notes; after apply: `Done/Refused/Failed · <result> · verified=<bool> · <id>` (+ notes/errors); "Not touched: ~/.hermes/**, Curfew's own store, /System apps, running processes. The bundle is moved, not deleted."; action bar note; primary `Move to quarantine` (disabled while refused / busy / done; label `Refused` when refused, `Moving…` when busy) and `Cancel`; after done, `Close`.

### Settings
- 11th rail item (⌘,, palette row 11, `go_msg(.Settings)`); one scrolling page, seven section cards: **Appearance** (Night/Paper segmented buttons), **Background refresh** (Auto refresh labeled On/Off toggle; Base interval −15 / N s / +15, 15–300 s; backoff and action-surface pause preserved), **AI alternatives (advisor)** (enabled toggle, Provider URL + Model fields with Save URL & model, Cache TTL −1 / N days / +1, masked API key field with Show/Hide + Save (disabled while empty) + Clear, status chip `Saved in Keychain`/`Using environment`/`Using ~/.hermes/.env`/`No key` + effective line, Clear advisor cache + note), **Updates** (read-only source chip `GitHub · adelvillar1/curfew` + `fixed — no selector`, auto-check toggle default Off, current version/build, last checked `fmt_day · fmt_hm`, Check now / Open release page, state line, inline available box with asset/checksum/signature/notes + Download & verify, ready box with Install & relaunch…), **Protection** (extra path rows with `Keep · user-protected` chip + Remove, add field + Add path, built-in list note, preview-invalidation note), **Witness** (2.0.2; `Arm witness` / `Pause witness` button with selected state, status chip Not started / Armed · fresh sample / Stale, `witness_rail_title` + sub-line, saved On/Off note, last-sample note, help text; runs only while Curfew is open; existing samples stay on disk when paused), **About** (version/build ad-hoc label, store/config/updates paths, settings notes, GitHub release page + Reset settings to defaults + keeps-the-Keychain-key note, MITNC-1.0 line).
- Wide layout puts Appearance and Background refresh side by side; at 1024 every card stacks. Fields focus on click and take printable ASCII 32–126 + Backspace while focused (`settings_focus` 1 key, 2 URL, 3 model, 4 path).
- **Update modal** (one overlay, scrim painted on the backdrop): `Update available` (source line, Asset/Checksum/Signature rows, scheme-less notes, Not now + Download & verify), `Downloading update <v>` / `Verifying <v>` (bounded download / shasum+read-only mount+bundle+codesign line, disabled button), `Ready to install <v>` (checksum/bundle/signature subtitle, 7 kv rows Current/Target/Bundle/Path/SHA-256/Source/Backup, amber rollback sentence, Cancel + Install & relaunch — disabled in QA/fixture mode with a visible note), `Installing <v>` (backup→swap→open line + amber restore warning, disabled button), `Installed <v>` (verified+opened + update-log line, Close), `Update failed` (named failure + untouched/log note, Close + Try again), `Update check failed` (named check error, Close + Try again). Esc/scrim click closes; background dimmed.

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
| Overview `Preview sweep · <bytes>` / Disk hero / action bar / row `Preview` | click | `PreviewSweep`: lands on Sweep view and builds the exact preview (selection as currently checked + guard-approved reap candidates) |
| Sessions `Inspect tree` | click | Same filtered Processes view |
| Processes filter chip, session chip clear | click | Updates/clears the filtered table; inspector falls back to first row |
| Disk root treemap tile | click | Drill into bucket children (one level: bucket → children; child tile click selects the child, not a deeper drill) |
| Disk `← All residue` | click | Clear `disk_drill`; root treemap + top-60 list restored |
| Disk child row / tile | click | Select child → inspector (`Selected path`, verdict, rule, rebuild/restore cost, why, protected set) |
| Disk checkbox | click (non-Keep only) | Toggle id in selection; any change invalidates an existing preview |
| Apps row / `Uninstall…` | click | Inspector residue breakdown; modal preview of bundle + residue, or refusal reason |
| Disk row `Inspect` (root/child) | click | Select the row and open the read-only `Inspected path` overlay (path, verdict, size, age, rule, origin, rebuild, why, protected set, Close); visible at every window size/scroll; Esc/scrim closes. Row click still selects in the side/bottom inspector. |
| Overview Start-here `Inspect` | click | Disk view root with that row selected and the `Inspected path` overlay open |
| Sweep `Back to disk`, `Preview selection`, `Confirm & apply`, `Restore…` | click | Return to Disk; build exact preview; apply previewed plan; open restore confirmation |
| Memory app row | click | Select the app → inspector (facts, restart path, flags, top processes, restart button, AI card) |
| Memory `Restart <App>…` / `Restart app…` / `Restart service…` | click | Open the restart preview modal; the exec planner builds the plan (fixture mode: the pure snapshot preview) and nothing runs until Confirm. A guarded target opens the modal in its protected state (no Confirm) |
| Memory `Suggest alternatives` / `↻ Regenerate` | click | One explicit advisor request (or cache read) for the selected app; the card renders loading → result / cached / unavailable / error |
| Memory `Inspect in Processes` | click | Processes view with the app's largest pid (or the selected proc pid) |
| Restart modal `Restart <App>` / `Cancel` / `Close` | click | Apply the previewed plan (live only, never in fixture QA) or close; a protected/blocked target has only `Close` |
| Startup row | click | Select item → inspector (facts, why, notes, other items, actions gated by `startup_can_act`) |
| Startup action button (`Disable agent…` etc.) | click | Open the Startup action modal; the exec planner builds the preview between turns (fixture mode: the pure N1 preview) |
| Startup modal `Reveal plist` / `Open Login Items settings` | click | `/usr/bin/open` on the plist or `x-apple.systempreferences:com.apple.LoginItems-Settings.extension` (suppressed in fixture/QA mode) |
| MCP row | click | Select server → inspector (attribution, pids, config path, notes, review queue block) |
| MCP `Uninstall MCP…` | click | Open the MCP uninstall modal; the N3 planner builds the preview for the current harness selection (fixture mode: preview only) |
| MCP harness checkbox / `All referencing config harnesses` / stop orphan / quarantine install | click | Re-plan the preview (`mcp_modal_sig` invalidates a stale doc) |
| MCP `Reveal configs` / `Open in Processes` | click | `/usr/bin/open` on the config paths, or jump to the Processes view |
| Overlays | scrim click / `Esc` | Close palette / uninstall / restore / Startup / MCP overlay |

Only one Disk drill level is stored; drill state is reset when navigating to Disk from the rail/palette.

---

## 7. States

| State | Where | As implemented |
| --- | --- | --- |
| Loading / scanning | content area before first report | Panel "Scanning this Mac" with copy: reads process table, ports, launchd, disk metadata; "A cold scan takes about 10 s on this Mac; a rescan about 1 s. Nothing is changed by a scan."; topbar `Scanning…` disabled |
| Load error | fixture/corpus unreadable | Panel "Cannot read the scan" + error (`fixture corpus unreadable: …`) |
| Rescanning | loaded view while `want_scan` | Banner (accent dot) "Rescanning this Mac…" — "The previous numbers stay on screen until the new read finishes." The startup scanning card is proven in captures; the click/tick-driven rescan repaint path is unverified (KI-16 update) |
| Incomplete scan | `report.scan != "complete"` | Amber banner "Scan incomplete — totals are lower bounds" + `<N> path(s) could not be read (permission): <first>` (N5a: `${numer(n, "path")} could not be read …` → `1 path could not be read`) |
| Unreadable paths (complete scan) | `errors.len() > 0` | Amber dot note "`<N>` unreadable path(s) named in the scan. Totals are lower bounds." (`numer`: `1 unreadable path named …` / `3 unreadable paths named …`) |
| Empty | per view | Overview atlas: "No reclaimable residue found…"; trees: "No live agent session tree…"; Start here: rowless message; Processes: "No process matches this filter."; Ports: "No listening port matches this filter."; Memory: "No history yet — start `curfew witness` for trends" / "History not ready · N samples, span N s (need ≥ 3 samples over ≥ 1800 s)" / "Ready · no growth flagged (N samples, span N s)" / "No memory snapshot available" + collector errors when the memory fixture dir is absent; Disk: no tiles / no children / "Nothing reclaimable on this scan…"; Sessions: "No agent session stores found on this scan."; Apps: "No installed app matches this filter."; Sweep: no selection / no preview / empty journal / empty quarantine; inspector: "Nothing selected." |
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

**Keyboard shortcuts (exact bindings in `draw.blood:73-91`, palette overlay `draw.blood:296-326`)**

| Keys | Action |
| --- | --- |
| `⌘K` | toggle the `Jump to a view` palette (11 destinations; **text filter** — `a–z`/`0–9`/Space append to the query, Backspace drops the last scalar, Enter picks the first match, header count `N of 11` while filtering, `No matches` when nothing matches; with an empty query the list is the plain 11 rows). Lists `Overview ⌘1`, `Processes ⌘2`, `Memory ⌘3`, `Ports ⌘4`, `Disk ⌘5`, `Sessions ⌘6`, `Startup ⌘7`, `MCP ⌘8`, `Apps ⌘9`, `Sweep · preview ⌘0`, `Settings ⌘,`; query line shows `Type to filter…` (or the query with a caret); footer `Type to filter · Enter picks first · Esc closes · ⌘R rescans` |
| `⌘1` … `⌘9` | items 0–8 in rail order: Overview, Processes, Memory, Ports, Disk, Sessions, Startup, MCP, Apps |
| `⌘0` or `⌘⏎` | item 9: Sweep (`Sweep · preview` in the palette) |
| `⌘,` | item 10: Settings (also `Settings ⌘,` in the palette) |
| `⌘R` | Rescan (resets backoff; disabled while scanning) |
| `Esc` | close the open overlay: palette, Startup action, MCP uninstall, restart preview or restore confirm (`CloseOverlay`) |

The shortcut handlers are registered on the window root. Because a full-viewport overlay backdrop isolates unscoped window shortcuts, the palette overlay re-declares `Esc`, `⌘K`, `⌘1`–`⌘0` and `⌘⏎` inside its own scope and each modal (`modals.blood`) declares its own `Esc` (KI-67). While the Startup or MCP view is open with no overlay, printable keys (`a–z`, `0–9`, `-`, `.`, Space) and Backspace own the local search field. On Settings, while a field has focus (1 key, 2 URL, 3 model, 4 path) printable ASCII 32–126 and Backspace go to that field only; Esc clears focus (`CloseOverlay`). Selection of rows, tiles and checkboxes is pointer-driven (`on_click`); the app does not implement Tab focus traversal, arrow-key selection or a visible focus ring, and the `WindowInfo` focus flag only gates auto-refresh. Disabled controls attach no handler, so a click is a no-op.

**Accessibility as implemented**
- Status is always dot + word (verdict chips, banners, rail witness); colour is never the only signal.
- Text is real text rendered in the UI tree (not baked into canvas) for tables, badges and sentences; canvas is used only for the logo, session trees and treemap shapes. The labels inside treemap tiles are real text children.
- The theme control's accessible name is its text (`◐ Paper` / `◑ Night`); the palette's button label is `⌘K  Jump to…`.
- Contrast: values in §2 are the full palette; no contrast-ratio audit or automated a11y assertion exists in this repo for the app (only the M0 spike headless test observed `a11y_count > 0`). `faint` is reserved for canvas connectors and quiet captions.
- `NO_COLOR`: the CLI emits plain text with zero ANSI/ESC sequences (byte-checked), so the clause is satisfied for terminals; the app is a GUI (theme from the button or `CURFEW_THEME=paper`) and no system-appearance auto-switch exists. Keyboard focus traversal/visible focus ring is not wired in the app: pkg/ui implements Tab traversal and the ring only for styles declaring `focus_for`, and `curfew.app` declares none. `CURFEW_THEME`, `CURFEW_VIEW` (incl. `memory|startup|mcp`), `CURFEW_DRILL`, `CURFEW_SIZE` are QA/capture overrides read at launch; the fixture-dir and `CURFEW_QA_*` memory/restart/advice overrides are listed in `FUNCTIONAL-SPECIFICATIONS.md` §2.3 and §11 below.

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
| N4 | `n4/n4-<view>-{night,paper}-{1280x880,1024x768}.png` | 36 view captures = 9 views (Overview, Processes, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep) × night/paper × 1280×880/1024×768; `n4-modal-{startup_disable,startup_refused,mcp_uninstall,mcp_refused}-night-1280x880.png`, `n4-modal-startup_disable-paper-1280x880.png`, `n4-modal-mcp_uninstall-{night,paper}-1280x880.png` |
| N5a | `n4/` (recaptured in place) | all 36 view captures recaptured after the KI-85/86 copy and cell fixes, plus 11 modal captures: the N4 six at 1280×880 and five at 1024×768 (`n4-modal-{startup_disable,startup_refused,mcp_refused}-night-1024x768.png`, `n4-modal-mcp_uninstall-{night,paper}-1024x768.png`) proving the KI-87 pinned-footer fix. `n4/provenance.json` holds the window id/bounds and env for every capture |
| M2 | `m2/` | 40 view captures = 10 views (Memory 3rd, 10-item rail) × night/paper × 1280×880/1024×768 (`m2-<view>-{night,paper}-{1280x880,1024x768}.png`) + 8 Memory state controls (`m2-memory-ready-{night,paper}-1280x880.png`, `m2-memory-notready-night-1280x880.png`, `m2-memory-below-night-1280x880.png`, `m2-memory-error-night-1280x880.png`, `m2-memory-tall-{night,paper}-1280x1400.png`, `m2-memory-tall-ready-night-1280x1400.png`). Vision-read in M2: the 12 Memory cells only; the 36 non-Memory cells carry the new rail but were **not** re-read in M2 (KI-109/KI-110/KI-111/KI-112) |
| M3 | `m3/` | 13 captures: `m3-memory-{night,paper}-{1280x880,1024x768}`, `m3-memory-tall-night-1280x1400` (clamped to 1280×1022), `m3-memory-hermes-night-1280x880`, `m3-restart-app-{night,paper}-1280x880`, `m3-restart-app-night-1024x768`, `m3-restart-service-{night,paper}-1280x880`, `m3-restart-protected-app-night-1280x880` (Hermes), `m3-restart-protected-service-night-1280x880` (`ai.hermes.gateway`, protected state). All 13 vision-read; the exec `refused:…` modal branch and the live apply outcome have no fixture capture (KI-114/KI-117) |
| M4 Settings | `m4s/` | 44 view captures (11 views × night/paper × 1280×880/1024×768) + 24 Settings/update state captures; 69 PNG incl. the scrolled-About capture; `provenance.json` |
| M4 | `m4/` | 13 captures: `m4-memory-{night,paper}-{1280x880,1024x768}`, `m4-advice-{cached,unavailable}-{night,paper}-1280x880`, `m4-advice-{loading,idle,error}-night-1280x880`, `m4-advice-tall-{night,paper}-1280x1400` (clamped to 1280×1022) + one scratch scroll probe `m4-advice-scrolled-night-1280x1022.png` that shows the card bottom (KI-118/KI-119). All 13 vision-read sequentially; no capture renders an `Installed` chip (KI-120) |

Each capture was also downscaled to `*-s.png` for the vision read. Approved mockup references remain at `docs/plans/mockups/2026-12-22-curfew-rewrite/` (`overview-{dark,light}.png`, `processes-{dark,light}.png`, `disk-dark.png`, `disk-drilldown-dark.png`, `sessions-dark.png`, `apps-dark.png`, `apps-uninstall-dark.png`, `ports-dark.png`, `sweep-dark.png`) and `docs/plans/mockups/2026-12-23-memory-relief/` (`startup.html` + `startup-{night,paper,modal}.png`, `mcp.html` + `mcp-{night,paper,modal}.png`).

**Capture matrix (as built).** The app now has **11 views** — Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep, **Settings** — so the matrix is 11 views × 2 themes × 2 sizes = **44 view captures**, plus state/modal controls. The §10 rows above are per-milestone sets; `n4/` is the historical 9-view set.

**M4 Settings set (`scratch/m4s/`; verdicts in `docs/plans/mockups/2026-12-24-settings-and-updates/verdicts-2026-12-24.md`).** 44 view captures (`m4-<view>-{night,paper}-{1280x880,1024x768}.png`) + 24 Settings/update state captures (`m4-state-settings-{key-cleared,key-saved,protection-list,full-page}`, `m4-state-settings-scrolled-about`, `m4-state-update-{available-card,available,uptodate,checkerror,downloading,verifying,ready,installing,done,failed}` incl. paper/1024 variants) under a throwaway TempDir `CURFEW_STORE`, seeded TempDir `CURFEW_QA_MCP_HOME`, clean fixture `HOME`, `CURFEW_QA_KEYRING=fake|saved`, `CURFEW_QA_UPDATE`, `CURFEW_VIEW=settings`; provenance in `m4s/provenance.json`; vision-read sequentially (5 direct + contact sheets for unchanged views/variants; all PASS after fixes). Screen height is 1024 so tall captures clamp to 1280×1022; About verified via the scroll capture.

**Final M5 recapture (M5c polish; vision audit complete: 40/40 views + 26/26 controls all PASS).** `~/.hermes/profiles/builder/cache/scratch/m5/` holds **40 view captures** (`m5-<view>-<theme>-<1280x880|1024x768>.png` for the 10 views) + **26 state/modal controls** (`m5-advice-*`, `m5-startup-*`, `m5-mcp-*`, `m5-restart-*`) with `provenance.json` — 66 PNGs, TempDir QA store empty, real store untouched, no real action/network. The set was recaptured after the M5c polish (whole-word treemap labels in Overview/Disk; Memory inspector + advice card moved after the metrics) and after the M5c review fix (plural `processes`, 10:55–11:08 CST 2026-12-24). The fresh reviewer's Phase 1/1b/2 vision audit read 40/40 views and 26/26 controls clean (all PASS, no new visual defects; documented residuals KI-93/108/114/124/125 matched their ledger rows); recorded in `Evidence — M5c` / `Evidence — M5d`. The `n4/` table above remains the historical N5a record.

---

## 11. Known gaps and deviations (pointers)

Tracked in `docs/known-issues.md`: text truncation uses a byte-budget estimate, not measured width (KI-18, KI-19, KI-32); no SVG nav/topbar icons (text-only theme button); clock labels are UTC; Disk inspector lacks a "held open by `<process>`" line (held disk rows are Keep-excluded; Processes inspector lists holders); no headless UI tests (app state wiring exercised by the QA harness); fixture report stays static after apply (KI-31); `History` enabled only from ledger events; `Sweep` QA-only flags `CURFEW_QA_*` (KI-31). The palette text filter is built since `052e715` (KI-18 updated).

Memory additions to this list:
- **11-item nav is final (2.0.1).** Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep, **Settings** (11th, `⌘,`, palette row 11 `Settings ⌘,`); `⌘3` Memory, `⌘6` Startup, `⌘7` MCP, `⌘0`/`⌘⏎` Sweep; the palette lists the same 11. Rail rows use 5.5 pt vertical padding so 11 rows + the witness footer fit at 1024×768 (vision-read). Historical sets: `n4/` 9-view, `m5/` 10-view, `m4s/` 11-view (44 + 24 states, §10).
- **Two explicit network paths (2.0.1).** (1) The Memory inspector's `Better-citizen alternatives` card and `curfew advise` send one explicit, on-demand redacted request; the card is advisory only — no install button, no URL, no command, no restart authority. (2) The Settings **Updates** check / `curfew updates --check` queries GitHub Releases of `adelvillar1/curfew` (metadata only) when the user clicks Check now or opts into the default-off daily auto-check; asset downloads happen only after the explicit Download & verify click. Nothing else in the app or CLI opens a socket (no scan, witness tick, restart, app launch or background timer); no telemetry; no Gitea endpoint/token/selector exists (`docs/features/settings-updates.md`).
- **Restart is graceful only.** The Memory view's restart buttons open a preview modal; a guarded/protected target (Hermes, Curfew itself, system/Apple, app-managed `application.*`, non-user domain) renders `Protected — <reason>` with a single `Close` and no Confirm; no `SIGKILL` or force-kill exists in the restart layer; a restart is not reversible (KI-113..KI-117).
- **Memory fold and truncation family (M5c):** the Memory view now places the inspector and the alternatives card directly after hero+metrics (M5c). At 1280×880 the whole inspector and the whole advice card (header, advisory label, alternatives, `sees only:`/`never:`/`advisory only`) are above the fold; the atlas is visible and history starts below the fold. At 1024×768 the inspector is fully visible (two-column facts|processes) and the card shows its header, label, provenance and the first alternatives above the fold; the rest of the card, the atlas, history, top apps and top processes scroll below (KI-118 residual; KI-119 resolved by the recaptured set). The content column scrolls and nothing clips horizontally at 1024 (KI-62/KI-109/KI-110/KI-111 family; KI-109's footer/5th-row note remains at 1280×880). Treemap tile labels are whole-word (`curfew.model.tile_label_lines`): full name, short bucket label or a two-line carry, a word-boundary ellipsis on short tiles, and the complete verdict word (KI-89; a single token longer than the tile is the only hard cut — KI-123). The advice card's `Installed` chip is not visually verified (KI-120).
- **Memory / restart / advice QA overrides**: `CURFEW_MEMORY_FIXTURES`, `CURFEW_MEMORY_HISTORY`, `CURFEW_ADVICE_FIXTURES` (fixture dirs, read whenever present) and — only with `CURFEW_FIXTURES` + `CURFEW_STORE` — `CURFEW_QA_MEM_APP`, `CURFEW_QA_MEM_PROC`, `CURFEW_QA_RESTART`, `CURFEW_QA_ADVICE`. Fixture mode never applies a restart and never asks the provider.

Startup/MCP additions to this list:
- **BTM gap.** Background Items (SMAppService/BTM) are not enumerated: `/usr/bin/sfltool dumpbtm` hung >20 s on this host, so the app never calls it and shows `Background Items list unavailable — open System Settings → General → Login Items` + a settings deep link. Visible coverage is launchd plists + `launchctl` + System Events login items.
- **Startup/MCP views are rules-only.** No LLM call, no network, no model in any verdict, status, count or guard of the Startup/MCP views; the only model path in the product is the explicit Memory-inspector advisor card / `curfew advise`, which never feeds a Startup/MCP row.
- **Modal bodies scroll** when a preview is taller than the window (`max_h` from `win_h`), with a hint line above the pinned footer (KI-87); at 1024 the fold can slice the next body line (KI-93). Scroll position is not preserved when the preview re-plans after a checkbox change.
- **Short treemap tiles** (<56 px high) fold the verdict word into the size line and drop the size when the pair does not fit (KI-86 fixed for the Disk atlas tile; the Overview tile shows `Needs review` alone). Tile labels are whole-word since M5c (`curfew.model.tile_label_lines`) — short bucket labels (`Worktrees`, `Library`, `Packages`), two-line wrap on tall tiles, word-boundary ellipsis on short tiles; a single overlong token is the only hard cut (KI-123).
- **Startup/MCP QA overrides**: `CURFEW_STARTUP_FIXTURES`, `CURFEW_MCP_FIXTURES`, `CURFEW_QA_TARGET`, `CURFEW_QA_MODAL` (`startup-disable|startup-enable|startup-quarantine|startup-login-remove|mcp-uninstall`), `CURFEW_QA_FROM`, `CURFEW_QA_INSTALL_QUARANTINE`, `CURFEW_QA_STOP`, `CURFEW_QA_MCP_HOME` — honored only with `CURFEW_FIXTURES` + `CURFEW_STORE`; fixture mode never applies.

Observed while writing this document — resolved since (kept for history):

1. KI-51 fixed: Clear-now Reap inspector copy now describes the wired Sweep preview/confirm flow.
2. KI-52 fixed: session-tree legend reads “rust ring = parent gone”, matching `paint_tree`.
3. Spec §6.7 clauses: `NO_COLOR` is satisfied for the CLI (plain text, zero ESC/CSI bytes; GUI is not a terminal); there is no keyboard focus traversal/visible focus ring in the app (KI-53 open sub-item); auto-refresh is a 3 s tick × 10 (~30 s) then doubling to 40 ticks (~120 s), paused unfocused — a documented deviation from the spec's "every 3 s with backoff" (verified, KI-16 resolved; KI-53 wording).
4. KI-54 fixed: `curfew apps [--json]` exists since burn-down A; apps are also in `scan --json` (`Apps`) and the Apps view.
