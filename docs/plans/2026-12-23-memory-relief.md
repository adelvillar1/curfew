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

## Evidence — M0

Date: 2026-12-23 (CST, probes at 21:58–22:00Z). Scope: **M0 only** — `curfew.memory` model, `curfew.scan` memory collector, rules/thresholds, `curfew memory [--json] [--top N] [--fixtures DIR] [--store DIR]`, fixtures/golden/tests. **Not** in this pass: witness memory samples/trend (M1), restart actions (M3), AI advisor (M4), Memory UI (M2), docs/reviewer/package (M5), startup/MCP changes. Started from `ba362cf`; commits `ceda844`, `1e402f5`, `19c2fad`, `8b59ede`. Plan stays `active`.

**Files**

- `packages/curfew.memory/{package.blood,memory.blood}` (new package): thresholds as code constants (pressure red swap ≥ 70% / free < 15%; amber swap ≥ 30% / free < 30%; app restart candidate ≥ 1 GB or ≥ 8% RAM or growing; app watch ≥ 500 MB or ≥ 4% RAM; proc high ≥ 1 GB or ≥ 5% RAM, watch ≥ 500 MB; service high ≥ 500 MB; growing = ≥ 3 samples over ≥ 30 min, +25% and +200 MB), `mem_pressure`, `mem_free_pct`, `mem_growing`, `mem_app_flags`/`mem_proc_flags`/`mem_service_flags`, `mem_bundle_root`/`mem_proc_app_path`/`mem_proc_name`, protection metadata, per-app aggregation, `memory_doc`, `memory_exit_code`. Pure: no I/O, no process, no network, no model call.
- `packages/curfew.scan/memory.blood`: pure parsers (`mem_size_token`, `parse_swapusage`, `parse_memory_pressure`, `parse_vm_stat`, `mem_info_fields`), `assemble_memory`, live `collect_memory` (bounded absolute tools), deterministic `collect_memory_fixture`.
- `packages/curfew.cli/{memory.blood,main.blood}` + `package.blood`: table render, `run_memory`, `--top` parsing, usage line, `--top` guard for other verbs, dispatch.
- `fixtures/memory/{meta,memsize,pagesize,swapusage,memory_pressure,vm_stat,ps,launchctl_list,apps}.txt`, `fixtures/memory_contract.golden`.
- `tests/memory_tests.blood` (15 tests), `tests/package.blood`, `workspace.blood`, `packages/curfew.scan/package.blood`, `packages/curfew.cli/package.blood`.
- `docs/known-issues.md`: KI-95..KI-99 appended (see below).

**Checks, builds, tests**

- `~/.blood/bin/blood check` → `ok: check` (exit 0).
- `~/.blood/bin/blood test` — full-suite stability after M0 (code state `fbd3575` = M0 + the KI-101 fix): **3 consecutive runs** → `ok listed=0 picked=206 executed=143 passed=206 failed=0 skipped=0 refused=0 cached=63` each (logs `~/.hermes/profiles/builder/cache/scratch/m0-fix-run{1,2,3}.log`), and **2 consecutive runs with `BLOOD_NO_VERDICT_CACHE=1`** (every test executed) → `ok listed=0 picked=206 executed=206 passed=206 failed=0 skipped=0 refused=0` each (`m0-fix-nocache-run{1,2}.log`). Baseline 190 → 206 (+15 memory tests + 1 KI-101 regression test), all 190 existing tests green.
- **Intermittent failure reproduced and fixed (KI-100 → KI-101).** One full run on the docs-only commit `45414ca` printed `picked=205 executed=142 passed=204 failed=1 cached=63` and its failure line was lost (`blood test | tail -1`); it did not reproduce in the next 6 full runs, 200 seeds of the new memory property test, 100 seeds of all 8 property tests, 10× `blood test -k memory` or 8× the witness real-spawn e2e — all green (`m0-flake-run{1,2,3}.log`, `m0-flake-nocache-run{1,2,3}.log`). Three later full runs then failed **3/3 in a row** with `fail cases=1: blood trap: utf8_boundary in curfew.model:curfew.model.mcp_tokens at packages/curfew.model/mcp.blood:366` in `curfew.tests.mcp live collector` (backtrace `mcp_match_process ← assemble_mcp ← collect_mcp`; `m0-flake-final-run{1,2,3}.log`). Root cause: `mcp_tokens` copied each argv token byte-by-byte (`s[i..i + 1]`), trapping on any multi-byte UTF-8 scalar in a live process command line (a transient process with non-ASCII argv; none in `ps` afterwards, hence the on/off pattern), and `mcp_toml_string` had the same byte-slice pattern for TOML `command`/`args` (a non-ASCII config arg). Fixed in `fbd3575`: `mcp_tokens` slices whole runs between ASCII delimiters, `mcp_toml_string` iterates `out.chars()`/`from_scalar`; ASCII output unchanged (MCP goldens untouched). Regression test `mcp: multi-byte UTF-8 commands and config args never trap (KI-101)` fails on the stashed pre-fix code with the identical trap and passes after (`blood test -k multi-byte`). No rule or golden was weakened. On the committed tree (`7302591`, docs-only delta after `fbd3575`) 3 further consecutive runs also printed `ok listed=0 picked=206 executed=143 passed=206 failed=0 skipped=0 refused=0 cached=63` (`m0-final-tree-run{1,2,3}.log`) and `blood check` → `ok: check`.
- `~/.blood/bin/blood test -k memory` → `picked=15 executed=13 passed=15 failed=0`.
- `~/.blood/bin/blood build curfew.main -o build/curfew` → `ok: built curfew.main -> build/curfew`; `~/.blood/bin/blood build curfew.app.main -o build/curfew-ui` → `ok: built curfew.app.main -> build/curfew-ui` (app build untouched by M0).
- Note on test registration: the brief said "registered in `tests/all_tests.blood`"; `tests/all_tests.blood` is the `curfew all` test suite and `blood test` auto-discovers `tests/*_tests.blood`, so the new file is `tests/memory_tests.blood` alone (verified picked=206 above).

**Real-machine run** (`./build/curfew memory --json --store <scratch>/m0/store`, 3 runs at 21:59Z, exit 1 on each; store dir kept empty, `ls` → no entries; real `~/Library/Application Support/Curfew` untouched: `curfew-app.lock, evidence-archive, journal.jsonl, quarantine, runs.json, scan-cache.json`; a `--store` path that does not exist is **not** created)

- `CapturedAt` 1798063181 · `Hostname` `Alejandros-MacBook-Air.local` · `Version` `2.0.0-memory-m0` · `TotalRam` **17179869184** · `PageSize` **16384** · `Top` 10 · `Errors` `[]`.
- `Pressure` `{"State":"amber","FreePct":52,"FreeSource":"memory_pressure","SwapUsedPct":63,"Reasons":["swap used 63% >= 30% (amber)"]}`.
- `Swap` `{"Used":1361513021,"Total":2147483648,"Free":785970626}` ← `sysctl -n vm.swapusage` = `total = 2048.00M  used = 1298.44M  free = 749.56M  (encrypted)` (1298.44 × 1048576 = 1361513021 exact; 63.4% → 63 floor).
- `Vm` `{"Free":1199177728,"Active":3786178560,"Inactive":3756310528,"Wired":2386771968,"Compressor":5394628608,"Purgeable":59588608}` = `vm_stat` page counts × 16384 (compressor = `Pages occupied by compressor`; a later `vm_stat` probe read free 74,773 / active 223,529 / inactive 231,439 / wired 144,836 / occupied 333,871 / purgeable 885 pages — same tool, ~90 s apart, so the page counts move).
- `History` `{"Available":false,"Samples":0,"Note":"no history: witness memory samples arrive in M1 (mem.growing needs ≥3 samples over ≥30 min); run `curfew witness` for trends"}`; no `mem.growing` flag anywhere.
- `Totals` `{"Processes":627,"Apps":60,"Services":255,"Rss":7915995136,"Flagged":4}`.
- Top apps (run 3): Firefox `org.mozilla.firefox` 1372127232 B / 16 procs `mem.app_restart_candidate` → `app:org.mozilla.firefox`; Hermes Agent `com.nousresearch.hermes-bundled` 1102839808 B / 13 procs `mem.app_restart_candidate`, `Protected: true`; Opera 729284608 / 16 `mem.app_watch`; Open Design 231620608 / 8; Stocks 128942080 / 2 with `BundleID: ""` (KI-99). Top processes: pid 87724 Hermes 608813056 `mem.proc_watch` app Hermes Agent; 28403 plugin-container 427687936; 1316 node 355893248 standalone (`RestartKind` none); …; top services `application.org.mozilla.firefox.222439722.432796219` pid 76317, `application.com.operasoftware.Opera…` pid 49404, `application.com.apple.stocks…` pid 29462.
- Drift vs plan Context (host moved since the morning probe): plan had Firefox 1.57 GB / 16, Hermes 1.56 GB / 11, Opera 870 MB / 17, swap 1.32 GB (66%), free 55%. Run 3: Firefox 1.37 GB / 16, Hermes 1.10 GB / 13, Opera 729 MB / 16, swap 1.30 GB (63%), free 52%. Shapes identical (Firefox/Hermes/Opera the top three, helpers under the bundle), numbers differ — the fixture pins deterministic values, live numbers are quoted as measured.
- Cross-check against live `ps -axo pid=,ppid=,uid=,rss=,etime=,command= -ww` for the `CapturedAt` 1798063085 document: a probe taken right after the capture read 625 rows summing 7,615,184,896 B vs doc `Totals.Rss` 7,595,720,704 B (+19.5 MB / −1 proc); a second probe a minute later read 624 rows summing 7,590,215,680 B (−5.3 MB / −3 procs) — the process table churns between reads, the collector is not re-reading it. Every top process pid is present in both with slightly different RSS (e.g. pid 28403 doc 440582144 vs ps 440844288; 1316 doc 358039552 vs 359366656); per-app recomputation from the first probe ps by outer bundle path: Firefox 16/16 procs (+15.8 MB), Hermes 12/12 (+4.5 MB), Open Design 8/8, Tern 3/3, Google Drive 5/5, Tailscale 2/2, Siri AI 1/1, loginwindow 1/1, Finder 1/1; Opera 17 vs 16 (one helper exited between capture and probe).
- Capture cost: internal note `capture: 50–53 ms` (runs 2/3), `208 ms` on the first cold run; wall `0.06 s` / `0.07 s` warm, `0.40 s` first run. Under the < 300 ms target after warm-up; the note text is `capture: <ms> ms — /bin/ps, /usr/sbin/sysctl hw.memsize/hw.pagesize/vm.swapusage, /usr/bin/memory_pressure -Q, /usr/bin/vm_stat, /bin/launchctl list, /usr/bin/plutil on running bundle Info.plist only; every call bounded; no root; no network; no model call; no disk walk`.
- Secret grep over the live JSON: `API_KEY`, `TOKEN`, `SECRET`, `PATH=`, `HOME=`, `process.env`, `sk-`, `/.hermes/.env` → all False. Commands sanitized/truncated to 160 B (`curfew.model.sanitize_max`), hostname sanitized (`sanitize_max` 64 B), no env read.

**JSON contract** (as built): `CapturedAt, Hostname, Version, TotalRam, PageSize, Top, Pressure{State,FreePct,FreeSource,SwapUsedPct,Reasons[]}, Swap{Used,Total,Free}, Vm{Free,Active,Inactive,Wired,Compressor,Purgeable}, Apps[{Name,BundleID,Path,Version,Rss,MemPct,Procs,OldestSecs,LargestName,LargestPid,LargestRss,Pids[],Flags[],RestartKind,RestartTarget,Protected}], Processes[{Pid,Ppid,Name,Command,Rss,MemPct,AgeSecs,App,AppBundleID,Flags[],RestartKind,RestartTarget,Protected}], Services[{Label,Pid,Rss,Flags[],RestartKind,RestartTarget,Protected}], History{Available,Samples,Note}, Totals{Processes,Apps,Services,Rss,Flagged}, Errors[], Notes[]`. Extras over the brief's minimum: `Top`, `Totals`, `MemPct`, `Pids`, `Protected`, `FreeSource`. Units: RAM/swap/Vm/Rss in bytes; `FreePct`/`SwapUsedPct`/`MemPct` are floored integer percents (rules use exact integer ratios, not the floored percent). `RestartTarget` is `app:<bundle id>` when the bundle resolves, `service:<label>` for services, `null` otherwise; `RestartKind` is `app`/`service`/`none`. Nothing executes in M0. Notes always carry `rss: summed RSS; shared pages counted per process — app totals are not physical memory`, the swap units, the proxy note when used, the metadata-missing bundle paths, the top cap, protected metadata, and "flags are review labels only".

**CLI contract, exit codes, `--top`**

- `--top N`: integer `1..200`, default 10; caps `Apps`, `Processes` **and** `Services` rows (sorted RSS desc before the cap); `Totals` and `Totals.Flagged` cover the full capture so the exit verdict never depends on the cap (tested). `--top 0`, `--top 201`, `--top abc`, missing value, and `--top` on any other verb → exit 4 (whole usage block on stderr, KI-95).
- Exit codes (chosen here, documented in the `run_memory` comment; plan §5 did not specify): **0** green pressure, no `mem.*` flag, no collector error; **1** pressure amber/red, or any `mem.*` flag in the full set, or a collector error; **2** no processes captured; **4** invalid flags/usage; **5** fixture dir missing. Verified: fixture amber+flags 1, fixture green-with-flags 1, synthetic clean green 0, empty ps 2, fixture dir missing 5, `--dry-run/--yes/--fresh/--user/--id/positional` 4, `--top` invalid 4, `scan/apps/startup --top 3` 4, `--help` 0 and lists `curfew memory [--json] [--top N] [--fixtures DIR] [--store DIR]` plus every existing verb.
- `--fixtures DIR` (default `fixtures/memory`) added for tests/goldens, matching startup/mcp (`curfew memory --json --fixtures fixtures/memory` → byte-identical to the golden, exit 1).
- Fixture variants run through the CLI: green (`swap 102.40M used`, free 60%) → `state green, reasons []`, exit 1 from the existing flags; red by swap (1536.00M used = 75%) → `state red, reasons ["swap used 75% >= 70% (red)"]`; red by free (9%) → `state red, reasons ["memory free 9% < 15% (red)"]`; `memory_pressure.txt` removed → `FreeSource vm_stat-proxy, FreePct 50`, proxy note present, amber; empty `ps.txt` → exit 2 with note `ps: no process rows captured`.

**Fixture golden** `fixtures/memory_contract.golden` — `sha256 7c8852ca5c3c2ac300709b01d9a53db2554fa8e45f7ba9293f0c7a77dbe01141` at commit `19c2fad`; regenerated in `8b59ede` when the metadata-missing note started naming the bundle paths → **`sha256 a4be571acaeb55d757f1d0b558cd380a1698d7e4607bcbef30e89716a5517977`** (6,380 B), and `./build/curfew memory --json --fixtures fixtures/memory | shasum -a 256` returns the same hash. Deterministic fake data: 16 GB / 16384-page host, swap 66% used, `memory_pressure` 54% → amber; Aurora `com.example.aurora` 1120 MB (main + nested helper bundle = `mem.app_restart_candidate`), Hermes Agent 600 MB (`mem.app_watch`, `Protected`), Beacon 550 MB (`mem.app_watch`), Tiny 30 MB (no Info.plist metadata → path name, `RestartTarget: null`); processes 3100 omp 1.05 GB `mem.proc_high` standalone, 2100 aurora 640 MB `mem.proc_watch`, 3200 node 600 MB `mem.proc_watch`; services `application.com.example.aurora.111.222` 640 MB and `com.example.beacon-agent` 600 MB `mem.service_high`, `ai.hermes.gateway` `Protected`; 13 processes / 4 apps / 4 services / `Flagged: 8`; top 10 → 10 of 13 processes shown.

**Tests** (`tests/memory_tests.blood`, 15): fixture golden + round trip + structure; app rows (helper/nested mapping, metadata, order); process rows + services + protected; pressure green/amber/red boundaries and reasons; `memory_pressure` fallback to the vm_stat proxy and both-unavailable (`FreePct: null`); flag thresholds by bytes and by percent (app candidate/watch, proc high/watch, service high); `mem_growing` rule (samples/window/+25%/+200 MB, absent without history); app mapping (outer bundle, nested helper, `node` helper command, standalone, relative path, name fallback); top caps + totals + cap-independent exit code; parsers (US / `1.298,44M` / `1 298,44M` / `G` suffix / garbage; `memory_pressure` percent; `vm_stat` pages + header page size; `plutil` Info.plist fields); sanitize (ESC escaped, 160 B cap, hostname, no env/secret); exit codes (0/1/2, amber/red/flags/error/no-ram); source safety (absolute bounded tools, no `run_argvs`/`run_batch`, no `std.sys.run_status`, no sudo / osascript / kickstart / write / network / model / journal in model+collector, collector never reads `HOME`); live collector read-only with `--store` TempDir empty and totals reconciled; seeded property test (totals reconcile, per-app sums, cap never changes the verdict, flags obey thresholds, JSON deterministic).

**Known issues filed (all Low, accepted/documented, none fixed here)**

- **KI-95** invalid `--top` values / `--top` on other verbs print the whole usage block without naming the flag (KI-91 family).
- **KI-96** the `vm_stat` free-% fallback is not the same quantity as `memory_pressure -Q`: proxy 29% vs 52% measured on the same host; can trip the free rule when `memory_pressure` fails (`FreeSource` + Note say so).
- **KI-97** `Services` rows include app-managed `application.*` jobs and Apple agents with `service:<label>` targets and no guard — M3's restart-service guard table must refuse them.
- **KI-98** process `Name`/`LargestName` truncates at the first space of a bundle path (`Aurora Helper` → `Aurora`, `hermes` → `Hermes`); display-only, from `parse_ps` `exe` first-token (KI-8 family).
- **KI-99** an `Info.plist` that fails `plutil -convert json` (e.g. `/System/Applications/Stocks.app`) yields no bundle id/version → path name, `RestartTarget: null`; `plutil -extract … raw` fallback not implemented (affects M3 bundle resolution).
- **KI-100** one full `blood test` run reported `passed=204 failed=1` — reproduced as a host-conditional trap and root-caused to KI-101 (fixed in `fbd3575`); closed as a symptom.
- **KI-101** (`Medium`, **fixed** in `fbd3575`) `mcp_tokens` / `mcp_toml_string` sliced UTF-8 byte-by-byte → `utf8_boundary` trap on non-ASCII process commands or TOML config args (live MCP collector crash; surfaced as KI-100). Fixed + regression test.

**Ledger recount** (`docs/known-issues.md` summary line updated in this pass): **101 KI rows (KI-1..KI-101) — 40 fixed, 4 verified/resolved, 40 accepted/documented in the category lists below, 17 accepted/documented table-only rows (KI-68..KI-84, startup/MCP era), 0 open** (40 + 4 + 40 + 17 = 101; verified by scripting the table rows against the category lists). The previous line ("73 KIs — 39 fixed, 4 verified, 30 accepted") did not reconcile with the 94-row table it sat above: the fixed list is 39 (now 40 with KI-101), verified 4, the accepted list held 34 (not 30), and the 17 KI-68..KI-84 rows were never in any category. KI-95..KI-100 are listed in the accepted bullet list and as table rows, KI-101 in the fixed list; the `### Accepted / documented` heading now reads `40 listed here; 57 with the 17 table-only rows`.

**Remaining for M1** (not started): witness memory samples (`{ts, free_pct, swap_used, swap_total, apps:[…], procs:[…]}`, top 12/12, 7-day retention, 8 MiB/day cap), `curfew.memory.trend`, `History{Available,Samples,Window,Note}` from the ledger, feeding `mem_growing` per app (`memory_doc` currently calls `mem_growing([])` and `History` is always `false/0`), witness `--once --store` e2e. M3 (restart actions/guards), M2 (UI), M4 (advisor), M5 (docs/reviewer/package) untouched.
