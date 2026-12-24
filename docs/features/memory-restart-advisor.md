# Feature: Memory, graceful restarts and AI alternatives

Three related surfaces: a **Memory view** that answers "what is eating memory, and is an app
really not releasing it?", two **restart** actions (a running app, a user launchd service)
that preview, quit gracefully and reopen without force-killing, and an **explicit, on-demand
AI alternatives advisor** that can only suggest — never install, change settings or authorize
a restart. Facts, pressure states, flags and guards are rules-only; the advisor request is
the one explicit network path in Curfew.

## Problem

Memory pressure and runaway apps were visible only as scattered RSS numbers in Processes:

- Measured on the owner's Mac, 2026-12-23 (16 GB RAM, 1,048,576 pages of 16 KB,
  `memory_pressure -Q` 55 % free, swap 2.00 GB total with 1.32 GB used = 66 % → **amber**):
  609 processes summing 8.88 GB RSS; apps by summed RSS **Firefox 1.57 GB / 16 procs**,
  **Hermes Agent 1.56 GB / 11**, **Opera 870 MB / 17**, Open Design 254 MB / 8, Tern
  116 MB / 3.
- **Summed RSS double-counts shared pages**, so app totals are never physical memory and
  are never added into a "used" sum; the numbers are a comparable per-app/per-process
  measure.
- Runaway processes are not always orphans: a launchd user service (`com.dsh.web`, 268 MB),
  a Hermes gateway (`ai.hermes.gateway`, protected) or browser/app helpers can accumulate
  memory without leaving residue, and the owner may want to recover sanity by restarting a
  single app or service — or see what lighter alternatives exist.
- Restarting must not become a disguised force-kill: unsaved work, protected Hermes
  runtime/gateway, system/Apple apps and Curfew itself need explicit guards, and an
  Automation (TCC) denial must leave the app untouched.

> Numbers in this page are **host-conditional measurements** taken on the owner's Mac on
> 2026-12-23 (M0–M4 Evidence in `docs/plans/2026-12-23-memory-relief.md`) unless they come
> from the deterministic fixture corpus (`fixtures/memory/`, `fixtures/memory_contract.golden`).
> The host moved between probes (see "Host-conditional numbers and time-shift").

## Users and use cases

Primary user: the Mac owner running AI coding agents locally (single uid 501, no root).

- **M** — See a single pressure state (`green`/`amber`/`red`) with the rule reason, the
  physical/swap/free facts, the memory atlas, the top apps and top processes.
- **N** — See which apps/processes/services carry review flags (`mem.app_restart_candidate`,
  `mem.app_watch`, `mem.proc_high`, `mem.proc_watch`, `mem.service_high`) and which have a
  restart path (`app:<bundle>` / `service:<label>` / none).
- **O** — See whether an app is actually **growing** across witness history before acting;
  without history, never be shown a fabricated trend.
- **P** — Restart a running app or a user launchd service after an exact preview; know that
  the quit is graceful (no SIGKILL), and that a still-running app is left alone.
- **Q** — Read exactly why a target is refused (Curfew self/ancestor, system/Apple,
  Hermes, app-managed job, metadata-less bundle, standalone process, non-running/unknown).
- **R** — Explicitly ask the configured model for better-citizen alternatives from a
  redacted payload, knowing what is sent and what is never sent, and read the advice as
  advisory only.

## Screens and views

Nav order is **10 items**: Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup,
MCP, Apps, Sweep — Memory is inserted **3rd** (`⌘3` Memory, `⌘6` Startup, `⌘7` MCP,
`⌘0`/`⌘⏎` Sweep). `⌘K` lists the same 10 destinations and has a text filter (type
`a–z`/`0–9`/Space to filter, Backspace edits, Enter picks the first match, `No matches`,
`N of 10` count; the empty-query palette is the 10-row list). Full visual spec in `DESIGN.md`
§5 (Memory) and §6 (modal/card).

**Memory view.** Header title, pressure state line with the rule reason (e.g.
`Memory is under pressure — swap used 66% >= 30% (amber)` — word + reason, never
colour-only) and scope sentence. Four metric cards: **Physical** (`16 GB · 1048576 pages ·
16 KB`), **App memory** (`2.2 GB · 4 apps · 7 procs` — summed RSS), **Swap used**
(`1.3 GB of 2 GB · 66.0%`), **Free** (`54% · memory_pressure · amber`; source is shown so a
`vm_stat-proxy` fallback is visible). The **selected-app inspector** and the **AI
alternatives card** come next (wide: inspector beside the card; narrow: inspector then
card) — at 1280×880 the whole card is above the fold and at 1024×768 the inspector and the
first alternatives are — followed by a **memory atlas** bar + wrapped legend (top apps,
`Other processes`, `Free / reclaimable`) with the explicit independence note: the segments
are different measures (summed app RSS, residual process RSS, free bytes) normalised into
one bar, not a physical-memory accounting. Then a **Memory history** panel (headline, the
`Available · Ready · Samples · Span · LatestAge · Window` line, and the note) and a **top apps**
table (top 5 rows shown, full list in `curfew memory --json`: summed-RSS bar, procs, oldest,
state chip `Restart candidate` / `Watch` / `Normal` + a `mem.growing` line where present,
flags note). The **selected-app inspector** opens with the header `Selected app · <name>`
and its counted sub-line `N processes · RSS` (matching the approved mockup; the compact
metric card keeps `N procs`), then shows path/version, state chip, protected
notice, Total RSS / % RAM, Oldest, History trend line, Largest process, Restart path
metadata, Flags, `Inspect in Processes`, `Restart <App>…` and the app's top processes. A
**top processes** table (top 5 rows shown: PID, Process/bundle, App/source, RSS, Age, Flags,
`Restart` column: `Restart app…`, `Restart service…` for a shown launchd user job,
`Inspect only` for a standalone process, or the block word for a guarded row). Empty/error
state: `No memory snapshot available` plus collector errors/notes, no invented numbers.

**Restart preview modal.** Built from the exact planner document, never a copy-paste shell
block: title `Restart <App|label>?`, meta (`app · <bundle> · N processes · RSS · oldest`, or
`launchd user service · gui/<uid>/<label> · pid N · RSS`), path/program line, pids line, an
unsaved-work box (app) or kill-and-restart warning (service), the graceful-only warning,
extra warnings, numbered `Commands (planned — this preview is the contract; no force-kill
exists)`, `Not reversible`, the full guard line, notes (capped with `… and N more note`),
the fixture note in QA, and an outcome block after apply (`Done/Refused/Failed · result ·
verified · journal`, old → new pids, new RSS). Footer: `Cancel` / `Restart <App>` — in
fixture QA the confirm button reads `Preview only` and is disabled. A **protected/blocked
target** renders `Protected — <reason>` and a single `Close` button, with **no Confirm at
all**; nothing is planned and nothing changes.

**AI alternatives card** (beside the selected-app inspector at wide, directly under it at narrow, right after the metrics). Title
`Better-citizen alternatives`, button by state (`Suggest alternatives` idle, `Asking…`
loading and disabled, `↻ Regenerate` for result/cached/unavailable/error), label
`AI suggestion · advisory, not a benchmark`, a state dot + headline (`Generated on
request`, `Cached answer — not a fresh call`, `Asking the configured model…`,
`Advisor unavailable`, `Advisor reply rejected`), two provenance lines (`generated
HH:MM:SS · fresh|cached`, `model deepseek-v4.1-flash`), alternative rows (name, chip
`System` / `Installed` / `Not installed`, confidence %, `why`, `tradeoff`), an idle or
error branch (`Generated on request: press Suggest alternatives.` / `Nothing was
fabricated: …`), then the two redaction lines and `advisory only — no install, no settings
change, no restart; rules stay authoritative.` There is **no install button**, no URL and
no command, and the card never replaces the restart button.

**Folds (1024 and 1280, M5c).** The Memory view order is hero → 4 metric cards →
selected-app inspector + advice card → memory atlas → Memory history → Top apps → Top
processes. At **1280×880** the whole inspector and the whole advice card (header, advisory
label, provenance, all alternatives, `sees only:` / `never:` / `advisory only`) are above
the fold; the atlas is visible and the history panel starts below it (KI-109's footer/5th
row note remains; KI-118 fixed at 1280; KI-119 resolved by the recaptured committed set).
At **1024×768** the inspector is fully visible (facts and the app's processes in two
columns) and the advice card shows its header, advisory label, provenance and the first
alternatives above the fold; the rest of the card and everything below it scrolls (KI-118
residual, recorded). No horizontal overflow or mid-word clipping at either size. The
340-px wide inspector wraps History/Flags multi-line, and the UI tables cap at 5 rows
(the JSON keeps all `--top` rows; KI-110). Either way the content column scrolls.

## How to read the pressure state and flags

**Pressure state — first match, code constants in `curfew.memory`:** `red` when swap used
≥ **70 %** of swap total or free < **15 %**; `amber` when swap used ≥ **30 %** or free
< **30 %**; else `green`. `FreePct` comes from `memory_pressure -Q`; if that fails it is
derived from `vm_stat` (`free + inactive + speculative + purgeable` pages) with
`FreeSource: "vm_stat-proxy"` and a Note. **The proxy is not the same quantity** as
`memory_pressure -Q` (29 % vs 52 % measured on this host, KI-96) and can trip the free rule
on its own; if both are unavailable `FreePct` is `null` and no state is claimed. The state
word and the rule reason (`Pressure.Reasons`) are always shown; colour is never the only
signal.

**Runaway flags** (review labels only; `FLAGS_NOTE` says so — **never** an automatic
action):

| Flag | Rule |
| --- | --- |
| `mem.app_restart_candidate` | app summed RSS ≥ **1 GB** or ≥ **8 % RAM**, or growing per `mem.growing` |
| `mem.app_watch` | app summed RSS ≥ **500 MB** or ≥ **4 % RAM** |
| `mem.proc_high` | process RSS ≥ **1 GB** or ≥ **5 % RAM** |
| `mem.proc_watch` | process RSS ≥ **500 MB** |
| `mem.service_high` | running launchd user service process RSS ≥ **500 MB** |
| `mem.growing` | RSS up across **≥ 3 observations over ≥ 1800 s** with at least **+25 % and +200 MiB** (`209,715,200 B`) vs the oldest in-window observation — "does not release" |

Each app/process/service row also carries a **restart path**: `RestartKind: "app"` +
`RestartTarget: "app:<bundle id>"`, `RestartKind: "service"` + `RestartTarget:
"service:<label>"` (a shown launchd user job), or `none` (a standalone process — inspect
with `why`/Processes only, no restart button). A bundle whose `Info.plist` metadata cannot
be read has no bundle id (`RestartTarget: null`, displayed `app (no target)`, KI-99).

**Candidate list and per-app facts:** every process whose command/executable is under
`.../*.app/Contents/` is mapped to its outer app bundle (helpers and nested `X.app` plugins
belong to the outer bundle); per app the doc keeps summed RSS, process count, oldest age,
largest process and top PIDs. `curfew memory --json` exposes the full `MemoryDoc`
(`Apps`, `Processes`, `Services`, `Totals`, `History`, `Notes`, `Errors`).

## History and trends (witness memory samples)

The witness tick now appends a bounded memory record right after the ancestry sample, in
the same day file (`<store>/witness/YYYYMMDD.jsonl`, same 7-day retention and 8 MiB/day
cap): `{kind:"memory", ts, free_pct, swap_used, swap_total, apps:[{bundle, name, rss,
procs, oldest}], procs:[{pid, rss}], capture_ms}` with only the **top 12 apps and top 12
processes by RSS** (`MEM_RECORD_TOP`) and no paths/commands. Readers filter `kind`
(KI-105). There is no new daemon: `curfew witness [--interval SECS] [--once] [--store DIR]`
is the same command; without a running witness there is simply no history.

`History` in the JSON (`{Available, Ready, Samples, WindowSecs: 86400, SpanSecs,
LatestAgeSecs, Note}`): `Available` = at least one memory sample in the last 24 h;
`Ready` = ≥ 3 observations spanning ≥ 1800 s; observations within 5 s merge newest-wins
(`HISTORY_DEDUPE_SECS`), and `Samples` counts raw in-window ledger samples before dedupe
(the merged count is in `Note`). An app absent from the oldest sample is not evaluated for
`mem.growing` (the app is outside the top-12 record — the Note says so). **`mem.growing`
can appear only when `Ready` and the app matches the oldest observation**; no history,
not-ready history, a span under 1800 s or a short burst of ticks never produces a growth
flag (proven with three quick ticks: Samples 3, SpanSecs 10, not ready, zero `mem.growing`).

The history panel reads: `No history yet — start curfew witness for trends` (`Available
false`), `Witness armed · N samples` (available not ready), `History not ready · N
samples, span Ns (need ≥ 3 samples over ≥ 1800 s)`, `Ready · no growth flagged`, or
`History Growing` (ready + `mem.growing`; fixture `ready_growing`: 3 samples, span 7200 s,
latest age 600 s, Aurora `mem.growing`). In fixture QA the panel can read `Witness armed`
while the rail witness card reads `Witness not started` (the QA store is empty — KI-108).
Fixture history cases: `ready_growing`, `below_threshold`, `missing_app`, `two_samples`,
`three_short`, `one_sample`, `old_ignored`, `duplicate_newest`
(`fixtures/memory/history/`), selected in the app with `CURFEW_MEMORY_HISTORY`.

## Safe actions: restart app and restart service

Every action is **preview → journal intent → act → verify → outcome**, dry-run by default
in the CLI (`--dry-run`|`--yes`; default dry-run) and an explicit Confirm in the app modal
(disabled/`Preview only` in QA fixtures). A guard refusal runs **no** command, writes no
journal line and changes nothing. A restart is **not reversible**: there is no restore
entry (`QID` is `""`, `Reversible` is false).

**Restart app** (`app:<bundle id>`, or a bundle name/path resolved to exactly one running
app). The preview names bundle id, path, version, PIDs, process count, summed RSS, oldest
age, the unsaved-work warning, the graceful-only warning and the exact commands. Apply
runs `/usr/bin/osascript -e 'tell application id "<bundle>" to quit'`, polls every 250 ms
up to **8 s** for every old PID to leave the process table, and only then runs `/usr/bin/open
-a "<bundle path>"`, polling up to **10 s** for a PID under the bundle that is not in the
old set; a best-effort RSS sample is taken 3 s after reopen. If any old PID is still alive
the outcome is `refused:still-running`, `open` is never called and the app is left running
— **there is no SIGKILL and no force-kill fallback anywhere in the layer**. A quit failure
is `failed:quit(exit N)`, an open failure `failed:open(exit N)`, and no new PID
`failed:no-new-pid` (never reported as restarted).

**Restart service** (`service:<label>`, user domain `gui/<uid>/<label>` only). The preview
names label, domain, PID, program, RSS and `/bin/launchctl kickstart -k gui/<uid>/<label>`.
Apply runs it and polls up to 8 s for a new PID (`restarted:service`); a job that comes
back loaded with no running PID is `restarted:service-idle`, recorded as loaded, not
running. A no-op kickstart is `refused:still-running`, a denial
`refused:permission-denied`, another failure `failed:kickstart(exit N)`. No `sudo`, no
`/Library/LaunchDaemons`, no `launchctl bootstrap/bootout`.

**What was actually run (M3 Evidence, host-conditional):**

- **Dry-run on this Mac (read-only, TempDir `--store` stayed empty):** `restart app
  Firefox --dry-run --json` → exit 0 in **0.139 s**, 16 PIDs, summed RSS 1,940,226,048 B
  (1.94 GB), oldest 215,665 s, commands `osascript … quit` + `open -a /Applications/Firefox.app`;
  `restart service com.dsh.web --dry-run --json` → exit 0, pid 1146, 671,744 B, command
  `/bin/launchctl kickstart -k gui/501/com.dsh.web`.
- **One real dummy-app e2e (TempDir only, no user app touched):** a minimal AppKit app
  built with `xcrun swiftc` (an `osacompile` applet did not stay resident on this host —
  KI-113) was opened, restarted by `curfew restart app com.curfew.test.dummy-app --yes
  --json` → exit 0 in **4.8 s**, old pid 78073 → new pid 78163, new RSS 60,293,120 B
  (58 MB), 2 journal lines (`intent` + `outcome` with `verified=true`).
- **No real user app or launchd service was restarted**; every mutation path is also
  exercised with the injected `SimRestartTools` runner in `tests/restart_tests.blood`.

## What is refused, and why

Guards run **before any command** (the UI guard blocks protected rows before the modal is
even planned; the planner re-checks every rule independently).

| Target | Refusal | Exit |
| --- | --- | --- |
| caller uid 0, or an app with a uid-0 process | `refused:root-not-allowed` | 4 |
| empty/malformed target, bad bundle id/label | `refused:invalid-target` / `invalid-bundle-id` / `invalid-label` | 4 |
| snapshot unavailable (`ps` empty) | `refused:snapshot-unavailable` | 5 |
| no running app/job matches | `refused:not-found` | 2 |
| two running apps match the name | `refused:multiple-matches` | 4 |
| bundle path not on disk (live) | `refused:bundle-missing` | 4 |
| Curfew app / `dev.curfew.app` / this process | `refused:protected-curfew-self` | 4 |
| any target pid in Curfew's ancestor chain | `refused:protected-ancestor` | 4 |
| app under `/System/Applications` or `/System/Library` (Finder, Dock, Stocks) | `refused:protected-system` | 4 |
| `com.apple.*` or an Apple UI app | `refused:protected-apple` | 4 |
| service `ai.hermes.*` / `com.nousresearch.hermes*` | `refused:protected-hermes` | 4 |
| `dev.curfew.*` service | `refused:protected-curfew-self` | 4 |
| bundle without a readable `CFBundleIdentifier` (KI-99) | `refused:no-bundle-id` | 4 |
| `application.*` label, or a launchd pid inside an app bundle | `refused:app-managed` | 4 |
| loaded job with no running pid | `refused:not-running` | 4 |
| launchd pid missing from the process table | `refused:identity-mismatch` | 4 |
| service pid owned by root / another uid | `refused:root-not-allowed` / `refused:not-user-domain` | 4 |
| apply-time Automation (Apple Events) denial | `refused:apple-event-denied` (app untouched) | 3 |
| apply-time kickstart denial | `refused:permission-denied` | 3 |
| app still running after 8 s | `refused:still-running` (left running, no kill) | 4 |
| no new pid after 10 s / job gone | `failed:no-new-pid` / `failed:job-gone` | 1 |
| quit/open/kickstart failed | `failed:quit(exit N)` / `failed:open(exit N)` / `failed:kickstart(exit N)` | 1 |
| journal unreadable / append failed | `journal-unreadable` / `journal-intent-failed` / `journal-outcome-failed` | 5 |

**Hermes.** Hermes is protected in normal use: the Memory view marks the Hermes app and
`ai.hermes.gateway` `Protected` and offers no restart action. The planner allows a Hermes
**app** only when it is *not* an ancestor of Curfew, always with the explicit warning that
quitting ends the Hermes conversations/gateway renderer and that `ai.hermes.gateway` is
never restarted. In normal agent-launched Curfew it is an ancestor →
`refused:protected-ancestor` (observed live with `restart app "Hermes Agent"` → pid 87719;
`restart service ai.hermes.gateway` → `refused:protected-hermes`). Live refusals also
observed: `Finder`, `Dock`, `/System/Applications/Stocks.app` → `protected-system`;
`com.example.nope` → `not-found`; `application.org.mozilla.firefox.1…` → `app-managed`.

**TCC / Apple Events denial.** The first `osascript … quit` may prompt Automation
permission. If it is denied (`-1743`), the outcome is `refused:apple-event-denied` (exit 3),
the app stays exactly as it was, and there is no kill fallback. No TCC denial occurred on
this host during M3; the denial path is covered by the injected test and the stub/CLI e2e.

**Standalone processes** (no bundle, no launchd user job) have **no restart button**; the
inspector explains why and offers `Inspect in Processes` / `why` only.

**Exit codes:** 0 dry-run preview or verified apply; 1 `failed:*`; 2 `refused:not-found`;
3 `refused:apple-event-denied` / `refused:permission-denied`; 4 any other refusal
(including `--dry-run --yes`, bad kind, missing target); 5 `refused:snapshot-unavailable`
/ journal failures. `--dry-run --yes` together, an unknown kind or an empty target is
exit 4. CLI text: `restart <verb>: <subject> — dry-run (plan only)` / `applied: <result>`
/ `<refusal>`, the exact commands, `reversible: no`, warnings, notes, and old/new PIDs +
new RSS after an apply; `--json` is `RestartActionDoc` pinned by
`fixtures/restart_{app_preview,service_preview,refused}.golden`.

## AI alternatives advisor

The advisor is **explicit and on-demand only**: `curfew advise <app> [--json] [--refresh]
[--store DIR]` or the Memory inspector's `Suggest alternatives` / `↻ Regenerate` button.
It is the **only** networked path in Curfew — never called by a scan, a witness tick, a
restart, an app launch or a background timer. There is no auto-install, no settings change
and no restart authority.

**Provider.** The owner's OpenAI-compatible chat endpoint (default
`https://opencode.ai/inference/go/openai/v1/chat/completions`), model
`deepseek-v4.1-flash` (override `CURFEW_ADVISOR_MODEL`), key from `OPENCODE_GO_API_KEY`
(environment or a `KEY=value` line in `~/.hermes/.env`; overrides
`CURFEW_ADVISOR_API_KEY`, `CURFEW_ADVISOR_URL`). A missing key is `unavailable:no-api-key`
and **nothing is sent**. Hard budgets: 20 s overall (the HTTP child gets 18 s), reply
≤ 256 KiB, no retry. The key is passed only through the child's environment and the
payload only through its stdin; neither the key nor any header is ever printed, journalled
or cached. The transport is a bounded `/usr/bin/python3` stdlib-`urllib` child — on a host
without Command Line Tools the advisor degrades to `unavailable` rather than speaking HTTP
natively (KI-121).

**What is sent, and what is never sent** (states verbatim on the card as `ADV_NOTE_SEES` /
`ADV_NOTE_NEVER`):

- **Sent:** app name, bundle id, version, architecture, memory stats (summed RSS / process
  count / oldest age) and the app's memory flags, top process **names** + RSS (≤ 5), total
  RAM GB, macOS major version, and installed app names + bundle ids (≤ 400).
- **Never sent:** paths, usernames, hostname, command lines or arguments, environment,
  files, config or secrets.

**Strict reply.** A JSON array of 1–4 objects, each exactly `{name, kind: "system" |
"installed" | "third_party", why, tradeoff, confidence (0–1)}` with length caps. Prose,
fenced blocks, wrong keys, extra entries or control characters reject the **whole** reply
(`error:bad-shape`, `Alternatives: []`); `Nothing was fabricated: …` is shown. The
`Installed` and `System` chips are then re-derived locally from this Mac's app dirs
(`/Applications`, `~/Applications`, `/System/Applications`) — never trusted from the model.

**States, provenance and cache.** The card renders `idle` (a prompt to press the button;
nothing is sent), `loading` (`Asking the configured model…`, `Asking…`, no rows),
`result` (`Generated on request`), `cached` (`Cached answer — not a fresh call`),
`unavailable` (`Advisor unavailable`; reason `unavailable:no-api-key`, `unavailable:offline`,
`unavailable:http-<status>`, `unavailable:timeout`) and `error` (`Advisor reply rejected`;
`error:bad-shape` / `error:bad-envelope` / `error:reply-too-large` / `error:transport` /
`error:provider`). Every failure writes no cache and fabricates nothing. Results are cached
for **7 days** (`ADV_TTL_SECS`) under `<store>/advice/<64-hex>.json`; the key covers app +
bundle id + version + a 256 MiB summed-RSS bucket + a 4-process bucket + model (KI-122), so
a small memory change reuses an answer and crossing a bucket re-asks. A hit returns
`Cached: true` with the original `GeneratedAt` and makes no call; `--refresh` / `Regenerate`
bypasses the read and rewrites the entry; errors are never cached; an unreadable/expired
entry is ignored.

**Still advisory, not an authority.** `curfew advise --json` is `AdviseDoc` (`{App,
BundleID, GeneratedAt, Model, Cached, Alternatives[{Name, Kind, Installed, Why, Tradeoff,
Confidence}], Note, Error}`). Human output prints `AI suggestion · advisory, not a
benchmark`, the sent-facts line, provenance (`generated <ts> · model <id> · fresh|cached`),
the alternatives with chip + confidence, `no install action, no settings change, no
restart: suggestions are narrative only and rules stay authoritative`, the note and the
cache line. Exit codes: 0 answer (fresh or cached), 2 target not a running app (nothing
sent), 4 usage / ambiguous target / rejected flags, 5 provider or internal failure.
No install button, no URL and no command exists in the card or the CLI output.

**Evidence without a paid call (M4).** No live paid API call was made: every advisor proof
used the localhost stub (`fixtures/advice/stub_server.py`) or the built-in deterministic QA
fixture document. `tests/advice_cli_e2e.py` ran **28/28 checks** (fresh answer 3
alternatives from the stub; cache hit with the stub killed; `--refresh`; no key → exit 5
`unavailable:no-api-key`; offline → `unavailable:offline`; HTTP 500 →
`unavailable:http-500`; malformed → `error:bad-shape` with `Alternatives: []`; unknown app
→ exit 2; usage → exit 4; key absent from stdout/stderr/cache and every scratch file; no
`/Users` or `/Applications` or command token in the request body).

## Privacy and secrets

- **Memory collector:** bounded absolute-path reads only (`/usr/sbin/sysctl
  hw.memsize|hw.pagesize|vm.swapusage`, `/usr/bin/memory_pressure -Q`, `/usr/bin/vm_stat`
  only when memory_pressure fails, `/bin/ps`, `/bin/launchctl list`, `/usr/bin/plutil` on
  running bundle `Info.plist` only). No env read, no disk walk, no root, no network, no
  model call. Commands are sanitized/truncated to 160 B; no API key/token/env marker
  appears in live JSON (M0 secret grep all false).
- **Witness memory record:** top 12 apps + top 12 processes by RSS only (pid, rss, bundle,
  sanitized name, procs, oldest), no paths or command lines; same 7-day retention and
  8 MiB/day cap; readers filter `kind` (KI-105). Existing unbounded witness sampler tool
  calls are pre-existing (KI-106).
- **Restart journal:** paths/pids only, never file contents; a dry-run writes nothing; a
  guard-refused target writes no journal line.
- **Advisor:** only the redacted list above leaves the machine; the key lives only in the
  transport child's environment, the payload only on its stdin; no key, authorization
  header or payload is printed, cached, journalled or logged. The cache holds the model
  answer + metadata, nothing else.
- **No background network:** scans, witness ticks, restarts, app launches and timers make
  no network call. No telemetry.

## Host-conditional numbers and time-shift

These are measurements, not constants or promises. The deterministic contract is the
fixture corpus: `fixtures/memory/*.txt` → `fixtures/memory_contract.golden` (16 GB /
16,384-page host, swap 66 %, `memory_pressure` 54 % → **amber**; Aurora
`com.example.aurora` 1,120 MB main+helper → `mem.app_restart_candidate`; Hermes Agent
600 MB → `mem.app_watch`, `Protected`; Beacon 550 MB → `mem.app_watch`; Tiny 30 MB with no
Info.plist metadata → path name, `RestartTarget: null`; omp 1.05 GB → `mem.proc_high`
standalone; aurora 640 MB and node 600 MB → `mem.proc_watch`; services
`application.com.example.aurora.111.222` 640 MB and `com.example.beacon-agent` 600 MB →
`mem.service_high`; `ai.hermes.gateway` protected; 13 processes / 4 apps / 4 services /
`Flagged: 8`), plus `fixtures/memory_history_contract.golden` (ready + `mem.growing` for
Aurora) and the history cases above.

Live numbers moved on the same day: the plan Context probe (morning) had Firefox
1.57 GB / 16, Hermes 1.56 GB / 11, Opera 870 MB / 17, swap 1.32 GB used (66 %), free
55 %; the M0 live run had Firefox 1.37 GB / 16, Hermes 1.10 GB / 13, Opera 729 MB / 16,
swap 1.30 GB (63 %), free 52 %, 627 processes / 7.92 GB summed RSS, capture 50–53 ms warm
and 208 ms first cold; one tick later (M1) Firefox 2.27 GB / 18, Hermes 1.23 GB / 12,
Opera 948 MB / 17; the M3 dry-run showed Firefox at 1.94 GB / 16, oldest 215,665 s. The
process table churns between reads, so a `ps` probe taken a minute apart already differs
from the document; the collector is not re-reading it. A `vm_stat` probe 90 s apart showed
moving page counts. The live `plutil` metadata failures (`/System/Applications/Stocks.app`
→ `BundleID: ""`, KI-99) and name truncation at a space in a bundle path (`Aurora Helper`
→ `Aurora`, KI-98) are host-observed, not fixture behaviour. Expect different numbers,
different top lists, and different refusals on another Mac or at another hour.

## Model fit

Memory facts, pressure thresholds, `mem.*` flags, history growth rules and restart guards
are **rules-only** — no Jev, GLiDE, GLiNER, embedding or LLM call decides a state, flag,
eligibility or guard, and the Memory collector, witness tick and restart paths contain no
network. The AI alternatives advisor is the single, explicit, on-demand exception to the
"no runtime network call" rule; its output is narrative advice only and **cannot authorize
a restart, move a verdict, change settings or install anything** — rules stay authoritative.
The shadow Jev heads remain off.

## Evidence and verification

Recorded with real output in `docs/plans/2026-12-23-memory-relief.md` (Evidence M0–M5d) and
the KI ledger `docs/known-issues.md`.

- **Tests:** `blood check` → `ok: check`; `blood test` → **252 passed, 0 failed** (2026-12-24
  at `c5c9485`/`2443ed4`, 252/252 in 2 full runs; earlier 242 at `565b4e0`). Growth: 189 at
  `b1dbb22` → 206 (M0 + KI-101 regression) → 215 (M1) → 221 (M2) → 230 (M3) → 238 (M4) →
  242 (M5a: +4 golden tests) → 250 (M5c) → 252 (M5c review fix). Relevant suites:
  `memory_tests` (22), `restart_tests` (9), `advice_tests` (8), `memory_view_tests` (9),
  `tile_label_tests` (7), `action_golden_tests` (9), `witness_tests` (9), `palette_tests` (8).
  Every mutation path runs through `SimRestartTools` in a TempDir (no real
  `osascript`/`open`/`launchctl`); the advisor client runs only against the localhost stub;
  source-safety tests assert the memory model/collector/view copy never calls a shell,
  network, model or write.
- **Goldens:** `fixtures/memory_contract.golden`, `fixtures/memory_history_contract.golden`,
  `fixtures/advice_contract.golden`, `fixtures/restart_{app_preview,service_preview,refused}.golden`
  (plus the N5a startup/MCP action goldens — 9 action goldens total).
- **CLI proofs:** `memory --json` live read-only (TempDir store empty) and fixture golden
  byte-match; `restart app|service --dry-run --json` live read-only plans + refusals; dummy
  Swift app restart e2e; `python3 tests/advice_cli_e2e.py` 28/28 with the localhost stub.
- **Captures:** M2 set 40 views + 8 Memory state controls (`scratch/m2/`); M3 set 13
  captures incl. restart preview/protected modals (`scratch/m3/`); M4 set 13 captures incl.
  card states (`scratch/m4/`); vision-read per milestone. The **final M5 set** (`scratch/m5/`,
  recaptured after the M5c polish and the plural fix): 40 views + 26 state/modal controls,
  audited by the fresh reviewer (Phase 1/1b/2, 2026-12-24) — 40/40 views + 26/26 controls all
  PASS, no new visual defects; recorded in `Evidence — M5c` / `Evidence — M5d` of the plan.
  The `n4/` 36-view + 11-modal set is the historical N5a 9-view record. The app was packaged
  and installed from `2443ed4` (`sh scripts/package-app.sh --install`): `~/Applications/Curfew.app`,
  `dev.curfew.app` 2.0.0, codesign verified, legacy backup untouched (Evidence M5d).
- **Not run on the real machine:** a real user app/service restart (only the TempDir dummy
  app and injected simulator), a real `sweep --yes`/uninstall/restore, or a paid advisor
  provider call. All mutation/restart/advice evidence is fixtures, a TempDir `--store`,
  injected simulators, the one dummy app and the localhost stub, with the real
  `~/Library/Application Support/Curfew/v2` confirmed untouched afterwards.

## Scope and non-goals

**In scope:** read-only memory snapshot (pressure, swap, `vm_stat`, summed-RSS apps,
processes, user services); witness memory samples + 24 h history + `mem.growing`; the
Memory view (3rd of 10 nav items, atlas, tables, history panel, inspector, advice card);
graceful restart of a running app (osascript quit → 8 s poll → open → 10 s poll → verify)
and of a running user launchd service (`kickstart -k` → verify); guards and refusals
before any command; journal intent/outcome; dry-run-by-default CLI + JSON goldens; the
explicit AI-alternatives advisor (redacted payload, strict schema, local installed/system
re-derivation, 7-day cache, unavailable/error states); tests, one TempDir dummy-app e2e, a
localhost stub e2e, captures and vision reads.

**Non-goals / out of scope:** force-quit or `SIGKILL` of any kind; restarting standalone
processes, Hermes (app in normal use, or `ai.hermes.gateway`), Curfew itself, system/Apple
apps or `/Library` jobs; `sudo`/root; auto-restart or background/scheduled restarts;
restoring/undoing a restart; installing, downloading, configuring or changing settings for
any suggested alternative; automatic or background advisor calls or any other network
call/telemetry; calibration of the `vm_stat` proxy; a new witness daemon or launchd agent;
installing or packaging beyond `scripts/package-app.sh` (the reviewer 66-capture audit and
the package/install were completed 2026-12-24 — see the plan Evidence M5d).

## Links

- Plan + Evidence: `docs/plans/2026-12-23-memory-relief.md`
- Rules/behavior spec: `FUNCTIONAL-SPECIFICATIONS.md` §2.3, §4.8, §4.9, §4.10, §5, §8
- Technical reference: `TECHNICAL-DOCUMENTATION.md` §4 (memory collector), §5.3 (restart),
  §6 (witness), §7/§7.1 (CLI + JSON), §8.3 (Memory view / modals / card), §9 (tests)
- Design: `DESIGN.md` §5 (Memory, restart modal, advice card), §9 (keyboard/a11y),
  §10 (captures), §11 (boundaries)
- Known issues: `docs/known-issues.md` (KI-95..KI-125)
- Other feature pages: `docs/features/agent-residue.md`, `docs/features/startup-mcp.md`
- Quick start: `README.md`

## Known limits (pointers to the KI ledger)

All Low and accepted unless noted; the ledger rows carry evidence and `file:line`.

- **Facts / CLI:** KI-95 invalid `--top` values and `--top` on other verbs print the whole
  usage block without naming the flag; KI-96 the `vm_stat` free-% proxy is not
  `memory_pressure -Q` (29 % vs 52 % measured); KI-97 `curfew memory --json` `Services` rows
  include app-managed `application.*` jobs and Apple agents (the M3 guard refuses them at
  restart); KI-98 process `Name` truncates at the first space of a bundle path; KI-99 an
  `Info.plist` that fails `plutil -convert json` loses bundle id/version
  (`/System/Applications/Stocks.app`), so no restart target; KI-100 one flaky test run,
  root-caused to KI-101 (fixed in `fbd3575`); KI-101 fixed `mcp_tokens`/`mcp_toml_string`
  UTF-8 byte slicing; KI-107 `curfew memory` `Version` is still `2.0.0-memory-m0`.
- **Witness / history:** KI-102 the witness memory collector duplicates the M0 collector
  wiring (parsers/aggregation shared in `curfew.memory`); KI-103 `memory --fixtures DIR`
  needs collector files + `witness_samples.jsonl` in one dir; KI-104 a failed witness memory
  capture appends an empty record with no error field; KI-105 witness day files mix
  ancestry and `kind:"memory"` records (readers filter `kind`); KI-106 pre-existing witness
  sampler tool calls are unbounded; KI-108 in fixture QA the Memory history panel can read
  `Witness armed` while the rail witness card reads `Witness not started`.
- **View / captures:** KI-109 memory footer, capture note and 5th capped row sit below the
  1280×880 fold; KI-110 340-px inspector wraps History/Flags and UI tables cap at 5 rows;
  KI-111 atlas segments are independent measures normalised together (a 30 MB app is a
  ~1 px sliver named only in the legend); KI-112 fixture memory pids are not in
  `fixtures/corpus.json`, so `Inspect in Processes` selects pid 0 in QA; KI-123 a single
  treemap token longer than the tile is still hard-cut with an ellipsis (M5c tile labels
  never cut mid-word otherwise — short bucket labels / two-line wrap / word-boundary
  ellipsis; KI-89 short tiles keep the complete verdict word).
- **Restart:** KI-113 `osacompile` applets do not stay resident here, so the dummy-app e2e
  builds a `swiftc` Cocoa app instead; KI-114 exec-level `refused:…` modal states are not
  capturable in fixture QA (the UI guard blocks those targets before planning; refusal docs
  are CLI/test-proven); KI-115 Memory Top-processes shows `launchd` + the label in the
  sub-line (long labels can still middle-ellipsis); KI-116 live `restart_plan` spawns one
  `/usr/bin/plutil` per candidate bundle (cap 32); KI-117 the UI `RestartConfirm` → apply →
  outcome rendering is not exercised headlessly.
- **Advisor:** KI-118 folded (M5c): at 1280×880 the whole advice card is above the fold;
  at 1024×768 the inspector and the first alternatives are visible, with the rest of the
  card below the fold (scrollable). KI-119 resolved by the recaptured M5c set; KI-120 no
  capture renders an `Installed` chip (the fixture's Safari derives as `System`); KI-121
  provider transport depends on `/usr/bin/python3` (no CLT → `unavailable`); KI-122 cache
  key buckets (256 MiB RSS + 4-process bucket) and a fixed 7-day TTL.
