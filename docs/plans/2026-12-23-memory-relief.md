---
status: active
created: 2026-12-23
updated: 2026-12-23
slug: memory-relief
---

# Plan: Curfew — memory relief (runaway memory, restart apps/services & AI alternatives)

## Context

The residue rewrite is complete and installed (`~/Applications/Curfew.app`, `dev.curfew.app` 2.0.0). It watches processes, ports, disk, sessions, apps and the sweep. It does **not** yet answer the other half of "what is left behind": memory that processes and apps take and never release.

Measured on this Mac, 2026-12-23 (16 GB RAM, 1,048,576 pages of 16 KB; `memory_pressure -Q` = 55% free; `sysctl vm.swapusage` = 2.00 GB total, **1.32 GB used (66.0%)**):

- Apps by summed RSS (helpers included): **Firefox 1.57 GB / 16 procs**, **Hermes Agent 1.56 GB / 11 procs**, **Opera 870 MB / 17 procs**, Open Design 254 MB / 8, Tern 116 MB / 3; other processes 4.8 GB. Sum of all process RSS 8.88 GB over 609 processes.
- Top processes: Hermes renderer 666 MB, Hermes gateway python 617 MB, Firefox plugin-container 392 MB, omp 360 MB, Firefox plugin 292 MB, Firefox 273 MB, node DSH web 268 MB, Opera 214 MB, omp 162 MB, Firefox plugin 151 MB.
- RSS double-counts shared pages across processes; app totals are "summed RSS", never claimed as physical memory.
- Related processes: `com.dsh.web` (launchd user service, node, 268 MB), `omp` sessions, Hermes gateway (`ai.hermes.gateway`, protected) and Firefox/Opera helpers.

The owner wants to see **runaway processes and app memory that never releases**, restart the app or process where that restores sanity (without fixing the app itself), and **use AI to suggest alternative apps that are better resource citizens**. Startup items/launchd and MCP servers are planned separately: `docs/plans/2026-12-23-startup-mcp-visibility.md`; their mockups live in the same mockup directory.

**Sequencing (owner instruction, 2026-12-23):** *"Execute the memory plan after this one."* This plan is approved for execution **after** `2026-12-23-startup-mcp-visibility.md` completes (N5 + reviewer). Do not dispatch this plan while startup/MCP work is open; the orchestrator flips `status: draft → active` when that plan closes. It rebases onto the resulting **9-item shell** (Overview, Processes, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep): Memory is inserted **3rd**, making **10 nav items** — Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep. The Memory mockup (`index.html`) predates Startup/MCP and shows an 8-item rail; M2 must update the rail to the 10-item final order and capture the full matrix.

The memory mockup is at `docs/plans/mockups/2026-12-23-memory-relief/` (`index.html`, `memory-night.png`, `memory-paper.png`, `restart-modal.png`): pressure state, metrics, memory atlas, top apps, selected-app inspector, AI alternatives card, top processes and restart modal; night/paper tokens. Final nav is **10 items** after the Startup/MCP plan: Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep (the memory mockup's 8-item rail is updated in M2; capture matrix 10 views × 2 themes × 2 sizes = 40).

## Approach

New pure package `curfew.memory` for memory facts/rules/trends; extend `curfew.scan` with a memory collector; extend the witness sampler with bounded memory samples; extend `curfew.exec` with restart actions; add `curfew.advise` (AI advisor) and CLI verbs; add the **Memory** view and modals to `curfew.app`; pack the app as before. Rules remain the only authority for pressure, candidates, eligibility and guards. The AI advisor is the only networked path, on explicit request, advisory only, and cannot authorize a restart.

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
- Packaging/UI: on the post-Startup/MCP shell, Memory is inserted 3rd (10 nav items: Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep); ⌘K gets Memory (10 destinations, filter list updated); shortcuts/palette tests updated; capture matrix extends 36 → **40** (10 views × 2 themes × 2 sizes) plus restart modal captures. Update the Memory mockup rail to the 10-item order before captures.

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

## Milestones

| M | Scope | Gate |
| --- | --- | --- |
| **M0** | `curfew.memory` model + collector (`ps` aggregation, `vm_stat`/`swapusage`/`memory_pressure`), rules/thresholds, `curfew memory --json`, fixtures/goldens | Real numbers match probes; tests green; no UI |
| **M1** | Witness memory samples/retention + trend/history; `--store`; tests | Witness root→child e2e still green; trend absent without history; bounded ledger |
| **M2** | Memory view in `curfew.app` matching mockup (10-item nav, pressure, atlas, top apps/processes, inspector, empty/error states, palette 10); captures 40/40 | Night/paper × 1280/1024 vision-read clean; tokens match; no clipping; Startup/MCP views unbroken |
| **M3** | Restart app/service in `curfew.exec` + CLI + modals; guards; journal; QA dummy-app e2e | Dry-run no journal; dummy app restarted+verified; refusals; no real app touched |
| **M4** | AI advisor `curfew.advise` + UI card; provider client, redaction, schema, cache, errors; stub tests | Payload redaction asserted; no-key/offline graceful; no auto-call; advisory label |
| **M5** | Docs (DESIGN/FUNCTIONAL/TECHNICAL/feature/README), CLI docs/goldens, Evidence, reviewer, package/install, ledger | Reviewer SHIP; tests green; app installed `~/Applications/Curfew.app` |

## Acceptance criteria

- [ ] C0 `blood check && blood test` green; builds for `curfew.main` and `curfew.app.main`; no regression in existing 126 tests.
- [ ] C1 Memory facts match this Mac: total RAM, swap used/total, memory_pressure free%, top apps/processes checked against `ps`/`vm_stat`/`swapusage`; app totals sum all processes under the bundle; RSS shared-page caveat visible.
- [ ] C2 Rules: pressure amber/red/green, app restart candidate/watch, process high, growing (history only), service high; tests + fixture corpus; no fabricated trend.
- [ ] C3 Witness memory samples bounded (top 12/12, 7-day retention, 8 MiB/day cap) and accessible through `--store`; no real store written in tests.
- [ ] C4 Memory view: 3rd nav item in the 10-item shell (Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep), pressure state, metrics, atlas, top apps, selected-app inspector, top processes, restart modal, AI alternatives card; 40/40 captures (10 views × 2 themes × 2 sizes) + modal, vision-read clean; ⌘K includes Memory; no clipping/overflow.
- [ ] C5 Restart app: preview names bundle/path/PIDs/count/RSS; guards self/ancestor/system/Hermes-as-ancestor; graceful quit 8 s → verify gone → reopen → verify new PID; refusal leaves app running (no force kill); journal intent→outcome; dummy-app e2e passes; no real app restarted in tests.
- [ ] C6 Restart service: only running `gui/<uid>/<label>`; refuses Hermes/system/Apple; kickstart -k; verify; journal; tests.
- [ ] C7 Standalone processes have no restart button; inspector explains why and offers `why`/Processes.
- [ ] C8 AI advisor: explicit only; redacted payload asserted; strict schema validated; installed/system tags checked; no-key/offline/timeout states; cache/refresh; advisory label and model/time shown; cannot authorize restart; stub-server tests, no real API in tests.
- [ ] C9 CLI: `memory`, `advise`, `restart` JSON + goldens + exit codes 0–6; dry-run default; `--store` QA; help/docs.
- [ ] C10 Docs updated (DESIGN tokens/Memory view, FUNCTIONAL rules/restart/AI, TECHNICAL packages/contracts/privacy, feature page, README); KI ledger + Evidence; reviewer SHIP; app repackaged/reinstalled; legacy backup untouched.
- [ ] C11 Security/privacy: no root; no secret in output/journal/cache; Hermes runtime protected; no auto-install; no destructive action without preview+confirm; sanitized text; no network except explicit advisor call.
- [ ] C12 Real-machine safety: no real user app/service restarted, no real sweep/uninstall; all mutation/restart tests TempDir/dummy; real scans visible in evidence.

## Verification

- **C1/C2:** `curfew memory --json` compared to `ps`/`vm_stat`/`swapusage`/`memory_pressure -Q`; fixture golden; `blood test -k memory`.
- **C3:** witness `--once --store T` with memory samples; retention/cap tests; no history → flags absent.
- **C4:** `capture_matrix` extended to 10 views × 2 themes × 2 sizes (40); palette captures include Memory/Startup/MCP; vision reads; tall control.
- **C5/C6:** unit guard tests; dummy `.app` via `osacompile` in TempDir (launch, restart, verify new pid; quit timeout → refused); fake runner for kickstart; CLI dry-run/apply on dummy; journal lines.
- **C8:** stub HTTP server returns fixture JSON; assert request payload keys and absence of `/Users`/commands/env; schema reject; no-key; timeout; cache; CLI `advise --json`; UI capture of card.
- **C9/C10:** goldens, exit matrix, docs links; package/install; reviewer matrix.

## Decisions / risks

- **RSS semantics**: summed RSS double-counts shared pages; never call it physical usage; leader copy says so.
- **Apple Events/TCC**: `osascript` quit may prompt Automation permission the first time; if denied, outcome `refused:apple-event-denied` (app stays); no fallback kill by default; report honestly.
- **Unsaved work**: app restart closes windows; preview warning is explicit; graceful only, no force kill in v1.
- **Hermes**: Hermes app/gateway are protected from restart by this feature if in Curfew's ancestor chain; the memory list shows them but marks them `Protected · Hermes`. If the owner wants to restart Hermes, do it manually; not from Curfew.
- **AI**: provider availability, cost, latency, and hallucination risk; strict schema + installed tagging + advisory label + cache + explicit click; no auto-install; model suggestions may be generic; never used for verdicts.
- **Pressure formula**: `memory_pressure -Q` free% and swap ratio are proxies; thresholds are code constants and documented; calibration can follow.
- **No new daemon**: trends need `curfew witness` running; memory view otherwise shows current only and says so.
- **Mockup provenance**: `memory-night.png`/`memory-paper.png`/`restart-modal.png` are sample fixture data (Firefox/Hermes/Opera figures from this Mac's 2026-12-23 memory probe; AI alternatives are illustrative); real app uses live data. Tall 1280×1500 file is the full-page review capture; 1280×880 scrolls.
