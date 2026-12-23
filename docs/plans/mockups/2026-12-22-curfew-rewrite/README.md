# Curfew v2 — residue watch (mockup)

**Status:** UI approved by owner · 2026-12-22 · plan draft pending approval
**Plan:** `../../2026-12-22-curfew-rewrite.md` · **Spec:** `../../2026-12-22-curfew-rewrite-spec.md`

Open `index.html` in a browser (or `python3 -m http.server` from this directory). The mockup is
interactive: the left rail switches views, the theme button toggles **night** and **paper**, treemap
tiles and process rows select, checkboxes drive the disk action bar, and `⌘K` opens the jump palette.

## What this is

A clean-slate UI for Curfew: a macOS console that shows what coding-agent sessions and builds leave
behind — orphan/unsupervised processes, listening ports, disk residue, worktrees, and session stores —
and lets the owner reclaim it with a previewed, journaled sweep.

**Not in this mockup:** real scanning, real mutations, the Blood implementation. Those are the plan's
build stages. The numbers are measured samples from this Mac (see Data provenance) and are not a
promise of what a finished scan will find.

## Design direction

**Reading this as:** a single-user macOS operations surface for a developer who wants to see what
agent sessions left behind, with a cool forensic-instrument language — graphite surfaces, one cobalt
accent, mint/amber/rose semantic status — built with SF Pro and SF Mono.

- **Dials:** `DESIGN_VARIANCE 5` · `MOTION_INTENSITY 2` · `VISUAL_DENSITY 6`. A utility used several
  times a day: quiet surfaces, dense data, no decorative motion. The only motion is state feedback.
- **The state is the title.** The hero is a sentence about the machine, not a dashboard label. The
  primary action is the one safe next step: **Preview sweep**.
- **No brown, no warm paper.** Both themes are cool graphite/white. Status never relies on a tinted
  card: tiles are neutral surfaces with a 3 px semantic top edge and a named verdict.
- **Two signature visuals:**
  - **Residue atlas** — a squarified treemap of measured disk bytes, grouped into four buckets whose
    sizes reconcile exactly with the three totals in the stats strip.
  - **Session trees** — each live agent session as a root ring with child nodes sized by RSS. A
    dashed node is reserved for a session root that exited with children still alive (none now).
- **Dividers, not cards.** One framed data panel per region; rows are hairlines. Buttons carry weight
  by consequence: bordered/primary for reversible or safe actions, ghost for inspect.
- **Plain words at the boundary.** The UI says "Clear now", "Regenerable", "Needs review", "Keep";
  the raw path, pid, label, and rule live in the detail panel and `--json` output.

## Tokens

`tokens.css` is the source of truth. The essentials:

| Token | Night | Paper |
| --- | --- | --- |
| `--bg` | `#0b0e13` | `#f4f6fa` |
| `--panel` | `#121821` | `#ffffff` |
| `--line` | `#263140` | `#d3dce7` |
| `--ink` / `--ink-2` | `#e9eef5` / `#bcc7d4` | `#101720` / `#36414f` |
| `--accent` | `#6aa9ff` | `#2563eb` |
| `--sage` (clear/keep-safe) | `#5fd3a0` | `#0f7a57` |
| `--amber` (regenerable) | `#f2b85c` | `#c97a00` |
| `--rust` (review) | `#ff7b8a` | `#be123c` |
| `--slate` (protected/keep) | `#8fa3b8` | `#5f7085` |
| `--tile` | `#151c26` | `#f7f9fc` |

Type: `SF Pro Display/Text` for everything; `SF Mono` for identifiers, paths, counts, and timestamps;
tabular numerals on metrics. No display serif in v2 — the modern read is sans + mono.

## Screens

| Screen | What it answers | Key interactions |
| --- | --- | --- |
| **Overview** | Is anything left behind? What is safe now, what needs a look, what is live? | Preview sweep; select tile/tree; **Open in Disk →** / **Open in Processes →** drilldowns; jump palette |
| **Processes** | Who is holding what? Which tree owns this pid? Is it supervised? | Select row → detail; session-filter chip with clear; orphan empty state |
| **Ports** | Which ports are owned by a launchd job, an app, a session, or nothing? | Read-only table; dead-job count |
| **Disk** | Where is the residue, what is the rule, and what would deleting cost? | Click tile → drill into children (breadcrumb + **← All residue**); select row; checkboxes; preview |
| **Sessions** | Which agent sessions are live, what did they spawn, what survives them? | Inspect tree → Processes filtered to that session; witness events; incident ledger |
| **Apps** | What is installed, when was it last used, how much residue does it carry, and what would uninstalling remove? | Select app → residue breakdown; **Uninstall…** → preview of bundle + residue → quarantine move; running apps refused |
| **Sweep** | Exactly what will be deleted/moved/signalled, and what was journaled? | Preview → Delete; confirm state; append-only log |

### States carried

- **Overview:** loaded; quiet (no live sessions, "The house is quiet."); empty (no residue);
  scanning; scan incomplete (a reason named, never "no findings" on a partial scan).
- **Processes:** loaded; zero orphans (shown); selected row; review row (omp worker daemon);
  permission-denied rows labelled "not reported"; tree scroll.
- **Disk:** loaded; nothing selected; safe-only preselection; protected rows disabled with a reason;
  review row opens detail instead of a reclaim action.
- **Sessions:** live, app-owned, ended-history, ledger incident; witness not yet started
  ("attribution is inferred/unknown").
- **Sweep:** preview; confirm step; applied + verified; partial failure; empty journal; restorable
  quarantine vs permanent deletion stated in words.

## Drilldowns

Every visualization is a door, not a dead end:

- **Overview → Disk:** selecting a Residue atlas tile and pressing **Open in Disk →** lands on the Disk view
  already drilled into that bucket.
- **Disk → children:** clicking a treemap tile (e.g. `~/.cache`) replaces the treemap with its child
  breakdown (uv 15.9 · huggingface 13.9 · hy3dgen 7.0 · other 5.2), lists the children with their
  rules, and shows a **← All residue** breadcrumb back. Clicking a child selects it in the inspector.
- **Overview → Processes:** clicking a session tree (ZCode / Hermes / omp) and **Open in Processes →**
  filters the process table to that session; a chip names the drill source and clears back to all.
- **Sessions → Processes:** **Inspect tree** drills into the same filtered process view.
- **Apps → residue:** selecting an app lists the exact bundle and residue paths (Application Support,
  Caches, Preferences, Logs, LaunchAgents, Containers) with sizes; **Uninstall…** opens a preview of
  every path to move to quarantine before anything is touched.
- **Sweep:** every preview row names its exact path/pid and reversibility; the log keeps the intent and
  outcome entries.

## Data provenance (measured 2026-12-22, this Mac)

- **Machine:** macOS 27.2.1, arm64, 16 GB, 4 d uptime; 739 processes; 37 listening TCP sockets.
- **Agent processes observed:** ZCode session (14 helpers, 111 MB), Hermes session (4 helpers, 330 MB),
  omp (Oh My Pi) session (3 helpers, 292 MB: `omp` 236.9 MB → `__omp_worker_js_eval_process` 33.6 MB,
  plus `__omp_worker_daemon` 21.1 MB with ppid 1 and no launchd job — review), DSH web launchd service
  (node 161.8 MB + 5 Python workers, 179 MB), Open Design app (5 helpers, 84 MB).
- **True orphans now:** 0. The 9 ppid-1 non-launchd user processes are app extensions, crashpad
  handlers, and the omp worker daemon; no dead-session keep-alive. The 21 Nov incident (1,232
  orphaned `tail -f /dev/null`, 580 MB, reaped) is from `~/Projects/dev-mode/docs/STATE-SNAPSHOT.md`.
- **Disk samples (du):** `~/.cache` 42.0 GB (uv 15.9, huggingface 13.9, hy3dgen 7.0, other 5.2);
  `~/Library/Caches` 25.7 GB (sccache 10.2, Homebrew 2.2, browsers, playwright 1.1, other);
  `~/Library/pnpm` 6.7 GB; `~/.npm` 4.7 GB; `~/.rustup` 2.3 GB; `~/.bun/install/cache` 1.5 GB;
  `~/.cargo/registry` 1.1 GB; project artifacts ~13.9 GB (commissiontracker node_modules 3.5 +
  .next 2.7, deepseek-harness-main node_modules 2.4, TTESS node_modules 1.9, cruisingintelligence
  node_modules 1.2, groupworks 1.0, dev-mode .build 0.58, others); worktrees 1.94 GB (two dirty,
  2 weeks old); `~/.codex/sessions` 167 MB (51 files > 14 d); `~/.local/share/opencode` 257 MB;
  `$TMPDIR` 565 MB total, 69 MB older than 2 days.
- **Apps sampled:** 8 apps with `mdls` last-used and bundle `du` sizes — Blender 907 MB / never used /
  2 MB residue; Antigravity 511 MB / never / 13 MB; Open Design 1.0 GB / 21 Dec / 2.2 GB residue;
  Firefox 531 MB / today / 1.2 GB; Opera 653 MB / today / 2.1 GB; OneDrive 1.0 GB / 18 Dec / 1.7 GB;
  Ollama 719 MB / 18 Dec / 5 MB; ZCode 933 MB / today / 406 MB. Last-used is from Spotlight
  (`kMDItemLastUsedDate`); a null date is shown as **Never** (not guessed).
- **Protected:** `~/.hermes/**` (runtime and cache — **off the table**), Curfew's own store, `/System`,
  `/usr`, system apps, running apps, `.git`, current session cwd, remote-access path. Hermes cache is
  excluded from every total and every sweep.
- **Not shown / not claimed:** per-item attribution where no session log or witness sample exists;
  a "regenerable" item is a decision, not a suggestion. Totals are samples, not a census.

## Visual checks done

- Rendered at 1280×880 in night and paper themes via Chrome CDP.
- Read the PNGs (`overview-dark.png`, `overview-light.png`, `processes-light.png`, `disk-dark.png`,
  `sessions-dark.png`, `sweep-dark.png`, `ports-dark.png`) and iterated: fixed bottom clipping of the
  priority list, consolidated treemap to four tiles that reconcile with the stats, removed brown
  washes (neutral tiles + semantic top edge), fixed table overflow, added omp to the trees/sessions,
  and brightened secondary text.
- Owner read is still the gate. Any change to the palette or layout after this should re-run the
  same capture + read pass.
