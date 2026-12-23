---
status: draft
created: 2026-12-23
updated: 2026-12-23
slug: memory-relief
---

# Plan: Curfew — resource relief (memory, restart, startup items & AI alternatives)

## Context

The residue rewrite is complete and installed (`~/Applications/Curfew.app`, `dev.curfew.app` 2.0.0). It watches processes, ports, disk, sessions, apps and the sweep. It does **not** yet answer the other half of "what is left behind": memory that processes and apps take and never release.

Measured on this Mac, 2026-12-23 (16 GB RAM, 1,048,576 pages of 16 KB; `memory_pressure -Q` = 55% free; `sysctl vm.swapusage` = 2.00 GB total, **1.32 GB used (66.0%)**):

- Apps by summed RSS (helpers included): **Firefox 1.57 GB / 16 procs**, **Hermes Agent 1.56 GB / 11 procs**, **Opera 870 MB / 17 procs**, Open Design 254 MB / 8, Tern 116 MB / 3; other processes 4.8 GB. Sum of all process RSS 8.88 GB over 609 processes.
- Top processes: Hermes renderer 666 MB, Hermes gateway python 617 MB, Firefox plugin-container 392 MB, omp 360 MB, Firefox plugin 292 MB, Firefox 273 MB, node DSH web 268 MB, Opera 214 MB, omp 162 MB, Firefox plugin 151 MB.
- RSS double-counts shared pages across processes; app totals are "summed RSS", never claimed as physical memory.
- Related processes: `com.dsh.web` (launchd user service, node, 268 MB), `omp` sessions, Hermes gateway (`ai.hermes.gateway`, protected) and Firefox/Opera helpers.

The owner wants to see **runaway processes and app memory that never releases**, restart the app or process where that restores sanity (without fixing the app itself), **use AI to suggest alternative apps that are better resource citizens**, and **make startup items and launchd jobs visible** — things that run before the first click, can be invisible, and may consume resources for no obvious benefit.

Startup probe on this Mac, 2026-12-23: **34 user LaunchAgents** (`~/Library/LaunchAgents`), **7 `/Library/LaunchAgents`**, **11 `/Library/LaunchDaemons`**, **8 login items** (`OneDrive Sync Service, Otter, Microsoft 365 Copilot, Google Drive, LM Studio, DigUp, MiniMax Agent, Comet`). Real examples: `com.adelvillar1.curfew-menubar.plist` (legacy 0.2.1 agent still present), `com.dsh.restart-head-once` (last exit 127), `com.dsh.web`, `ai.hermes.gateway`, Microsoft/Google/Zoom auto-updaters, `local.agent-config-backup`, plus custom `local.*`/`com.adelvillar1.*` agents. `/usr/bin/sfltool dumpbtm` **timed out after 20 s** on this host (do not depend on it; Background Items beyond login items open System Settings instead, with a named note; avoid calling it without a strict timeout). `osascript` System Events login-item names work; several login items report no path (show `path not reported`, resolve by app name if installed). Apple `/System/Library` jobs are protected and hidden from the actionable inventory (count only).

The mockup is at `docs/plans/mockups/2026-12-23-memory-relief/` (`index.html`, `memory-night.png`, `memory-paper.png`, `restart-modal.png`, `startup.html`, `startup-night.png`, `startup-paper.png`, `startup-modal.png`): a new **Memory** nav view (pressure, metrics, memory atlas, top apps, selected-app inspector, AI alternatives card, top processes, restart modal) and a **Startup** nav view (startup inventory, filters, selected-item inspector, disable/quarantine modal); night/paper captures and tall 1280×1500/1280×1000 review images; tokens are the approved night/paper palette. Nav becomes 9 items: Overview, Processes, Memory, Ports, Disk, Sessions, Startup, Apps, Sweep.

## Approach

New pure package `curfew.memory` for memory facts/rules/trends; extend `curfew.scan` with a memory collector and a startup collector; extend the witness sampler with bounded memory samples; extend `curfew.exec` with restart and startup actions; add `curfew.advise` (AI advisor) and CLI verbs; add the **Memory** and **Startup** views and their modals to `curfew.app`; pack the app as before. Rules remain the only authority for pressure, candidates, eligibility and guards. The AI advisor is the only networked path, on explicit request, advisory only, and cannot authorize a restart.

### 1. Memory facts and rules (`curfew.memory`, `curfew.scan`)

- **System**: total RAM (`sysctl hw.memsize`), page size, `memory_pressure -Q` free %, `vm_stat` active/wired/compressed/purgeable/free, `sysctl vm.swapusage` (used/total/free); no root. Fallbacks if `memory_pressure -Q` fails (derive from vm_stat and say so).
- **Processes**: existing `ps` RSS snapshot (add `%mem = rss / total RAM`) + start time/age; map each process to an app bundle path when its command/exe is under `.../*.app/Contents/` (helpers/plugins under `X.app/...` belong to X); app bundle id/name/version from the existing app records; standalone processes keep their own row. Aggregate per app: total RSS, process count, oldest age, largest process, top PIDs; also launchd label and cwd/source from existing facts.
- **Pressure state** (amber/red): `red` when swap used ≥ 70% of swap total or free < 15%; `amber` when swap used ≥ 30% or free < 30%; else `green`. (Sample: 66% swap / 55% free → amber.)
- **Runaway flags** (rules; review labels, never automatic actions):
  - `mem.app_restart_candidate`: app total RSS ≥ 1 GB or ≥ 8% RAM, or growing ≥ 25% and ≥ 200 MB across the observed window.
  - `mem.app_watch`: ≥ 500 MB or ≥ 4% RAM.
  - `mem.proc_high`: process RSS ≥ 1 GB (or ≥ 5% RAM); watch at ≥ 500 MB.
  - `mem.growing`: RSS increased across ≥ 3 samples over ≥ 30 min (minimum 25% and 200 MB) — "does not release".
  - `mem.service_high`: running launchd user service process RSS ≥ 500 MB.
  - Trend requires witness history; without samples show `No history` — never fabricate growth.
- **Candidates** list: app rows (sorted total RSS desc, name), process rows (RSS desc), service rows; each carries a restart path: `app:<bundle>` / `service:<label>` / none (standalone process — inspect/why only).
- **RSS caveat**: UI and docs always say summed RSS, shared pages counted per process; do not add app totals to "used" memory as a physical sum.

### 2. Witness memory ledger (`curfew.witness`, `curfew.memory`)

- Every witness sample also appends a bounded memory record: `{ts, free_pct, swap_used, swap_total, apps:[{bundle,name,rss,procs,oldest}], procs:[{pid,rss}]}` — top 12 apps/top 12 processes, 7-day retention like the ancestry ledger, same 8 MiB/day cap. No paths/commands in memory samples beyond existing ledger fields.
- `curfew.memory.trend` compares current vs oldest/last-n samples (1 h / 24 h windows) when available; `curfew memory --json` exposes `History: {available, samples, window, note}`; UI shows "Witness armed · N samples" or "Start `curfew witness` for trends".
- No new daemon: witness remains `curfew witness [--interval] [--once] [--store]`; optional launchd agent stays out of scope (KI-accepted), memory view shows current snapshot when no witness runs.

### 3. Restart actions (`curfew.exec` + CLI + UI)

Two new plan/apply actions, same preview → journal intent → act → verify → journal outcome, no auto, no root, no force-kill by default:

- **Restart app**: target `app:<bundle-id>` (or bundle path/name resolved to one running app). Guards: app is running; not Curfew itself; not in Curfew's ancestor chain; not under `/System/Applications`; not Finder/Dock/WindowServer/SystemUIServer/Control Center; Hermes Agent allowed only when not an ancestor and after explicit warning that the agent/gateway session ends; no app with protected-only eligibility. Preview names bundle, path, PIDs, process count, total RSS, oldest age; warning that unsaved work closes. Apply: `osascript -e 'tell application id "<bundle>" to quit'` (Apple Events) → wait up to 8 s polling PIDs gone → if any remain, stop with `refused:still-running` and change nothing further (no SIGKILL) → `open -a "<bundle path>"` → wait up to 10 s for a new PID in the bundle → verify; record old/new PIDs and a post-start RSS sample after 3 s (best effort); journal intent/outcome. If quit raises a save dialog/timeout, the app stays; the outcome says so. Graceful only; a separate future force-quit confirmation is out of scope.
- **Restart service**: target `service:<label>` with a running pid in `gui/<uid>/<label>` (user domain only). Refuse system/Apple labels, `ai.hermes.gateway` and any Hermes process (runtime protected), and non-running jobs. Preview names label, domain, PID, RSS; apply `launchctl kickstart -k gui/<uid>/<label>`; verify a new PID or running state; journal. No `sudo`, no `/Library/LaunchDaemons`.
- **Standalone processes** (omp, node not under launchd, etc.): no UI restart button; `Inspect` / `curfew why` only. If an app-owned process is chosen, the action is "Restart app"; if launchd user job, "Restart service"; otherwise show why no action.
- CLI: `curfew memory [--json] [--top N]`; `curfew restart app <bundle|name> [--dry-run|--yes]`, `curfew restart service <label> [--dry-run|--yes]` (default dry-run; exact plan; exit codes 0–6; never auto); JSON shapes/goldens; journal under the existing store; QA `--store`.
- Tests: guard table (self/ancestor/system/Hermes/service/system-label/none); fake runner unit tests; **real TempDir dummy app** built with `osacompile` (opens, quits on AppleEvent, relaunches) for one e2e restart without touching real apps; launchd restart via injected runner + optionally a temporary test agent only if safe, else unit/fixture and KI; no real user app/service is restarted in tests.
- Packaging/UI: Memory view adds an 8th nav item (Overview, Processes, **Memory**, Ports, Disk, Sessions, Apps, Sweep); ⌘K gets Memory (8 destinations, filter list updated); `⌘1–⌘7` view shortcuts shift/keep; tests for palette list; 28 → 32 capture matrix (8 views × 2 themes × 2 sizes) plus restart modal captures.

### 4. AI alternatives advisor (`curfew.advise`, `curfew.cli`, UI)

- Explicit on-demand only: Memory inspector button `↻ Regenerate` / CLI `curfew advise <app> [--json] [--refresh]`. Never called by scan/restart; no background network.
- Provider: OpenAI-compatible chat endpoint of the owner's configured provider (OpenCode Go, `OPENCODE_GO_API_KEY` from environment or `~/.hermes/.env`; never printed/logged/journaled), default model `deepseek-v4.1-flash`, override `CURFEW_ADVISOR_MODEL`; timeout 20 s; if key missing or network fails → `unavailable` state with reason; no fabricated alternatives.
- Payload (redacted): app name, bundle id, version, architecture, RAM GB, measured total RSS/process count/oldest age/summed RSS, top process names + RSS, macOS major version, **installed app names + bundle ids** (to prefer installed/system alternatives), and the app's memory flags. No paths, usernames, command lines, env, or file contents.
- Prompt asks for strict JSON: `[{name, kind: "system"|"installed"|"third_party", why, tradeoff, confidence}]`, 1–4 alternatives, prefer system/installed apps, honest uncertainty, no install commands, no URLs required. Validate schema, sanitize, cap lengths; mark `installed` by checking scan apps (system apps from `/System/Applications` too); never auto-install, never change settings, never authorize restart.
- Cache: `<store>/advice/<sha256>.json`, TTL 7 days, key includes app/bundle/version/metrics bucket/model; `--refresh`/Regenerate bypasses; cache header shows generated time/model.
- UI: card in selected-app inspector (`Better-citizen alternatives`, `AI suggestion · advisory, not a benchmark`; chips System / Installed / Not installed; `why`/`tradeoff`; generated time/model; Regenerate; loading/error/unavailable states; the model sees only the redacted fields stated on the card). Suggestions do not replace the restart action; no "install" button.
- Tests: stub local HTTP server fixture (no real API calls); golden JSON; schema rejection; installed/system tagging; redaction assertion (payload contains no `/Users`, command, env); no-key/offline/timeout states; cache hit/miss/refresh; sanitizer; exit codes.
- Model-fit note: this is an explicit exception to "v1 makes no runtime network call" — only the advisor, only on request; rules still decide pressure, thresholds, eligibility and whether a restart is allowed; AI output is narrative advice only. The shadow Jev heads remain off.

### 5. CLI / JSON contracts

- `curfew memory [--json] [--top N] [--store DIR]`: `{CapturedAt, TotalRam, PageSize, Pressure, Swap:{used,total,free}, FreePct, Apps:[{Name,BundleID,Path,Version,Rss,Procs,Oldest,Flags,RestartKind,RestartTarget}], Processes:[{PID,Name,App,Rss,Age,Flags,RestartKind,RestartTarget}], Services:[...], History:{available,samples,note}, Errors, Notes}`; golden + fixture tests.
- `curfew advise <app> [--json] [--refresh]`: doc `{App, BundleID, GeneratedAt, Model, Cached, Alternatives:[{Name,Kind,Installed,Why,Tradeoff,Confidence}], Note, Error}`; exit 0 ok / 2 app not found/not running / 4 usage / 5 provider/internal.
- `curfew restart ...`: plan/apply shapes parallel to sweep; dry-run prints exact plan; exit 0/2/3/4/5; journal records `intent` then `outcome` with `verified`; QA/`--store` isolated.
- `scan --json` unchanged except additive `memory` block? Prefer `memory` as its own verb/collector; scan does not walk memory history; UI calls memory collector or uses scan process facts + memory stats. Runtime: memory collector should be light (<300 ms) on top of ps; no disk walk.

### 6. Startup items and launchd (`curfew.startup`, `curfew.scan`, `curfew.exec`, UI)

- **Inventory sources**: `~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons` (`plutil -convert json` metadata: Label, Program/ProgramArguments, RunAtLoad, KeepAlive, StartInterval, StartCalendarInterval, WatchPaths, QueueDirectories, MachServices/Sockets, Disabled, AssociatedBundleIdentifiers, LimitLoadToSessionType, StandardOut/ErrorPath); running/loaded state from `launchctl list` + `launchctl print gui/<uid>/<label>` (state, pid, runs, last exit code, program/args); login items via `osascript -e 'tell application "System Events" to get {name, path, hidden} of every login item'` (path missing → `path not reported`, resolve app by name if installed); loaded labels not in the plist dirs (app-managed jobs) as `unregistered` (inspect only); Apple `/System/Library` jobs excluded/count only. `/usr/bin/sfltool dumpbtm` is not called by default (hung >20 s on this host): show `Background Items list unavailable — open System Settings → General → Login Items` and a button that opens `x-apple.systempreferences:com.apple.LoginItems-Settings.extension`.
- **Row model**: kind (`agent` / `daemon` / `login_item` / `unregistered`), scope (`user` / `system` / `login` / `apple`), plist path, label/name, program + args, trigger summary (RunAtLoad, KeepAlive, every N, calendar, watch path, login, on-demand), state (`running pid` + RSS, `loaded idle`, `disabled`, `missing program`, `unloaded`), runs since boot, last exit, holding (process count, summed RSS, listening ports from existing facts), owner/vendor (bundle/associated app or custom), verdict: `Retired app` (e.g. label `com.adelvillar1.curfew-menubar` from legacy 0.2.1 not v2), `Orphaned` (program/script missing or plist body empty/`.bak`), `Restart loop` (last exit ≠ 0 and runs ≥ 3, or KeepAlive with repeated spawns), `App-managed` (label/bundle belongs to installed app/vendor), `Protected` (Apple/Hermes/Curfew v2), `Admin required` (`/Library` third-party), `Normal` (healthy user agent), `Disabled`.
- **Filters**: All, Login items, User agents, System-wide, Running, Review (Retired/Orphaned/Restart loop), Disabled. Search field local to the table (60 rows at 1280).
- **Actions** (preview → journal intent → act → verify → journal outcome; no auto, no root):
  - **Disable user LaunchAgent** (`~/Library/LaunchAgents` only): `launchctl disable gui/<uid>/<label>` + `launchctl bootout gui/<uid>/<label>`; verify disabled and unloaded/pid gone; record old pid/RSS; reversible via **Enable** (`launchctl enable` + `launchctl bootstrap gui/<uid> <plist>`; verify loaded/running). Refuse Apple, Hermes (`ai.hermes.gateway`, `com.nousresearch.hermes*`), Curfew v2 self, `/Library` system-wide (report "Admin required — change in vendor app/System Settings"), unregistered labels.
  - **Quarantine plist** (user agents only): bootout if running, move plist to Curfew's restorable quarantine with manifest, verify gone; restore puts it back and optionally re-bootstraps; never delete; refuse protected/system-wide.
  - **Login item**: `Remove login item…` via `osascript -e 'tell application "System Events" to delete login item "<name>"'` (Apple Events permission; if denied → `refused:apple-event-denied`, unchanged); preview names item and path; journal; does not delete the app. `Open Login Items settings` always available.
  - **System-wide `/Library`** and **Apple** items: inspect only; buttons disabled with reason ("Requires admin", "Protected").
  - Legacy `com.adelvillar1.curfew-menubar`: allowed under user-agent guards with a clear "legacy 0.2.1 agent — v2 does not use it" warning; disabling it is the showcase action.
- **CLI**: `curfew startup [--json] [--user|--system|--login|--review|--running]`; `curfew startup disable <label> [--dry-run|--yes]`, `enable <label>`, `quarantine <label>`, `login-remove <name>`; dry-run default, exit codes 0–6, `--store` QA, JSON goldens. UI calls the same exec functions.
- **Tests**: fixture plists (normal, orphan, loop, disabled, empty body, `.bak`, system-wide, Hermes, legacy curfew, unregistered), login-item fixture; classification/trigger/verdict rules; guards (self/ancestor/Apple/Hermes/system-wide/unregistered); dummy user agent in TempDir + injected `launchctl` runner for disable/enable/quarantine; no real user agent or login item is disabled/removed in tests; `sfltool` never invoked (timeout-safe).
- **No new daemon**; startup inventory is read on scan/memory refresh and cached in the report; no mutation on scan.

## Milestones

| M | Scope | Gate |
| --- | --- | --- |
| **M0** | `curfew.memory` model + collector (`ps` aggregation, `vm_stat`/`swapusage`/`memory_pressure`), rules/thresholds, `curfew memory --json`, fixtures/goldens | Real numbers match probes; tests green; no UI |
| **M1** | Witness memory samples/retention + trend/history; `--store`; tests | Witness root→child e2e still green; trend absent without history; bounded ledger |
| **M2** | Memory view in `curfew.app` matching mockup (nav 8, pressure, atlas, top apps/processes, inspector, empty/error states, palette 8); captures 32/32 | Night/paper × 1280/1024 vision-read clean; tokens match; no clipping |
| **M3** | Restart app/service in `curfew.exec` + CLI + modals; guards; journal; QA dummy-app e2e | Dry-run no journal; dummy app restarted+verified; refusals; no real app touched |
| **M4** | AI advisor `curfew.advise` + UI card; provider client, redaction, schema, cache, errors; stub tests | Payload redaction asserted; no-key/offline graceful; no auto-call; advisory label |
| **M5** | Docs (DESIGN/FUNCTIONAL/TECHNICAL/feature/README), CLI docs/goldens, Evidence, reviewer, package/install, ledger | Reviewer SHIP; tests green; app installed `~/Applications/Curfew.app` |
| **M6** | Startup collector/model + `curfew startup` JSON/goldens; Startup view + 9 nav items; disable/enable/quarantine user agents + login-item removal with guards/journal; dummy-agent e2e; BTM timeout-safe note + Login Items settings button | Inventory matches plist counts/login items; 36/36 captures vision-read; dummy agent disabled/restored; no real startup item changed; legacy agent shown as Retired app |

## Acceptance criteria

- [ ] C0 `blood check && blood test` green; builds for `curfew.main` and `curfew.app.main`; no regression in existing 126 tests.
- [ ] C1 Memory facts match this Mac: total RAM, swap used/total, memory_pressure free%, top apps/processes checked against `ps`/`vm_stat`/`swapusage`; app totals sum all processes under the bundle; RSS shared-page caveat visible.
- [ ] C2 Rules: pressure amber/red/green, app restart candidate/watch, process high, growing (history only), service high; tests + fixture corpus; no fabricated trend.
- [ ] C3 Witness memory samples bounded (top 12/12, 7-day retention, 8 MiB/day cap) and accessible through `--store`; no real store written in tests.
- [ ] C4 Memory view: 8th nav item, pressure state, metrics, atlas, top apps, selected-app inspector, top processes, restart modal, AI alternatives card; night/paper at 1280×880 and 1024×768 captured (32/32) and vision-read clean; ⌘K includes Memory; no clipping/overflow.
- [ ] C5 Restart app: preview names bundle/path/PIDs/count/RSS; guards self/ancestor/system/Hermes-as-ancestor; graceful quit 8 s → verify gone → reopen → verify new PID; refusal leaves app running (no force kill); journal intent→outcome; dummy-app e2e passes; no real app restarted in tests.
- [ ] C6 Restart service: only running `gui/<uid>/<label>`; refuses Hermes/system/Apple; kickstart -k; verify; journal; tests.
- [ ] C7 Standalone processes have no restart button; inspector explains why and offers `why`/Processes.
- [ ] C8 AI advisor: explicit only; redacted payload asserted; strict schema validated; installed/system tags checked; no-key/offline/timeout states; cache/refresh; advisory label and model/time shown; cannot authorize restart; stub-server tests, no real API in tests.
- [ ] C9 CLI: `memory`, `advise`, `restart` JSON + goldens + exit codes 0–6; dry-run default; `--store` QA; help/docs.
- [ ] C10 Docs updated (DESIGN tokens/Memory view, FUNCTIONAL rules/restart/AI, TECHNICAL packages/contracts/privacy, feature page, README); KI ledger + Evidence; reviewer SHIP; app repackaged/reinstalled; legacy backup untouched.
- [ ] C11 Security/privacy: no root; no secret in output/journal/cache; Hermes runtime protected; no auto-install; no destructive action without preview+confirm; sanitized text; no network except explicit advisor call.
- [ ] C12 Real-machine safety: no real user app/service restarted, no real sweep/uninstall; all mutation/restart tests TempDir/dummy; real scans visible in evidence.
- [ ] C13 Startup inventory: 34 user agents / 7 `/Library/LaunchAgents` / 11 `/Library/LaunchDaemons` / 8 login items on this Mac classified correctly; Apple system jobs hidden/counted; `sfltool dumpbtm` not invoked (timed-out BTM note + Login Items settings button); login items with no path show `path not reported`.
- [ ] C14 Startup rules/verdicts: Retired app (legacy Curfew), Orphaned, Restart loop, App-managed, Protected (Hermes/Apple/self), Admin required, Normal, Disabled; triggers/program/runs/last exit/RSS/ports shown; fixture tests.
- [ ] C15 Startup actions: disable/enable/quarantine user agents only; login-item removal via System Events; preview names exact label/plist/pids; guards self/ancestor/Apple/Hermes/system-wide/unregistered; journal intent→outcome; TempDir dummy-agent e2e; no real startup item changed in tests.
- [ ] C16 Startup view: 9 nav items (Overview, Processes, Memory, Ports, Disk, Sessions, Startup, Apps, Sweep), filters/search, inspector, disable/quarantine modal; 36/36 capture matrix (9 views × 2 themes × 2 sizes) + startup modal, vision-read clean; ⌘K includes Memory and Startup.
- [ ] C17 Startup CLI/JSON: `curfew startup [--json]` shape/golden; disable/enable/quarantine/login-remove dry-run default, exit codes 0–6, `--store` QA; docs.

## Verification

- **C1/C2:** `curfew memory --json` compared to `ps`/`vm_stat`/`swapusage`/`memory_pressure -Q`; fixture golden; `blood test -k memory`.
- **C3:** witness `--once --store T` with memory samples; retention/cap tests; no history → flags absent.
- **C4:** `capture_matrix` extended to 8 views × 2 themes × 2 sizes; palette captures with Memory; vision reads; tall control.
- **C5/C6:** unit guard tests; dummy `.app` via `osacompile` in TempDir (launch, restart, verify new pid; quit timeout → refused); fake runner for kickstart; CLI dry-run/apply on dummy; journal lines.
- **C8:** stub HTTP server returns fixture JSON; assert request payload keys and absence of `/Users`/commands/env; schema reject; no-key; timeout; cache; CLI `advise --json`; UI capture of card.
- **C9/C10:** goldens, exit matrix, docs links; package/install; reviewer matrix.
- **C13–C17:** `curfew startup --json` vs `ls`/`launchctl list`/System Events login items; fixture plist corpus; dummy LaunchAgent in TempDir + injected launchctl runner (no real agent changed); login-item runner stub; capture matrix 36/36 (9 views incl. Startup) + modal; vision reads; `sfltool` never called in test logs.

## Decisions / risks

- **RSS semantics**: summed RSS double-counts shared pages; never call it physical usage; leader copy says so.
- **Apple Events/TCC**: `osascript` quit may prompt Automation permission the first time; if denied, outcome `refused:apple-event-denied` (app stays); no fallback kill by default; report honestly.
- **Unsaved work**: app restart closes windows; preview warning is explicit; graceful only, no force kill in v1.
- **Hermes**: Hermes app/gateway are protected from restart by this feature if in Curfew's ancestor chain; the memory list shows them but marks them `Protected · Hermes`. If the owner wants to restart Hermes, do it manually; not from Curfew.
- **AI**: provider availability, cost, latency, and hallucination risk; strict schema + installed tagging + advisory label + cache + explicit click; no auto-install; model suggestions may be generic; never used for verdicts.
- **Pressure formula**: `memory_pressure -Q` free% and swap ratio are proxies; thresholds are code constants and documented; calibration can follow.
- **No new daemon**: trends need `curfew witness` running; memory view otherwise shows current only and says so.
- **Mockup provenance**: `memory-night.png`/`memory-paper.png`/`startup-night.png`/`startup-paper.png` are sample fixture data (Firefox/Hermes/Opera figures from this Mac's 2026-12-23 memory probe; startup counts and legacy/dsh labels from the same-day startup probe; some display rows are illustrative fixture data); real app uses live data. Tall 1280×1500/1280×1000 files are full-page review captures; 1280×880 scrolls.
- **Startup BTM gap**: modern Background Items (SMAppService/BTM) are not fully enumerated; `sfltool dumpbtm` hung on this host. Login items + launchd plists cover the visible set; BTM toggling stays in System Settings (button opens it); document as a limit, not a silent omission.
- **System-wide `/Library` jobs**: visible and explained but not disable-able without admin/root; Curfew never uses root; actions are inspect-only/Admin required.
- **Startup safety**: disabling a launchd agent can stop a vendor updater or helper; preview states what stops, last exit/runs, and the plist path; Enable/Quarantine restore are provided; Apple/Hermes/self guarded; no auto-disable.
