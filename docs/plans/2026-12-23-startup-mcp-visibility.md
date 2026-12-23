---
status: active
created: 2026-12-23
updated: 2026-12-23
slug: startup-mcp-visibility
---

# Plan: Curfew — startup items & MCP servers (visibility, harness usage, uninstall)

## Context

Curfew v2 lives at `~/Applications/Curfew.app` (`dev.curfew.app` 2.0.0) and already scans processes, ports, disk, sessions and apps through a rules engine with preview → journal → apply/restore. This plan covers the two **new additions** requested after the Memory plan: making **startup items / launchd** visible and manageable, and making **MCP servers** visible together with **which harnesses use them**, so genuinely unused ones can be uninstalled.

The Memory plan (`docs/plans/2026-12-23-memory-relief.md`) owns the Memory view, restart app/service and explicit AI-alternatives advisor. This plan adds two views and their actions; final navigation is 10 items: Overview, Processes, Memory, Ports, Disk, Sessions, **Startup**, **MCP**, Apps, Sweep. It is built on the memory plan's shell or rebased onto the existing 7-view app (9 nav items without Memory). Shared conventions from the memory plan apply: approved night/paper tokens, preview → journal intent → act → verify → journal outcome, no root, no auto, no network during scan, protected `~/.hermes` runtime/cache, `--store` QA isolation.

### Measured facts (this Mac, 2026-12-23)

**Startup items:** 34 user LaunchAgents (`~/Library/LaunchAgents`), 7 `/Library/LaunchAgents`, 11 `/Library/LaunchDaemons`, 8 login items (`OneDrive Sync Service, Otter, Microsoft 365 Copilot, Google Drive, LM Studio, DigUp, MiniMax Agent, Comet`; only OneDrive and Google Drive report paths — others `missing value`). Apple `/System/Library` jobs are protected and hidden from the actionable inventory (count only). Real findings:

- `com.adelvillar1.curfew-menubar` — user LaunchAgent, `RunAtLoad=true`, `KeepAlive=false`, **not running** (`launchctl list` `- 0`). Its plist still carries the legacy 0.2.1 label but `ProgramArguments` now resolve to `/Users/alejandrodelvillar/Applications/Curfew.app/Contents/MacOS/Curfew --background` — the installed v2 binary. The v2 app does not use this label; it is a retired/legacy autostart that should be shown as **Retired app** and can be disabled/quarantined. (The mockup's earlier "pid 1126 / 28 MB" was a sample artifact and is corrected to "not running".)
- `com.dsh.restart-head-once` — user LaunchAgent, `ProgramArguments = [/bin/bash, /tmp/dsh-restart-head-once.sh]`, `RunAtLoad=true`; `/tmp/dsh-restart-head-once.sh` **does not exist**; `launchctl list` `- 127` (last exit 127), **runs 1** (`launchctl print`). Live verdict **Orphaned** under the rule (Restart loop requires exit ≠ 0 and runs ≥ 3); the Restart loop branch is covered by a fixture with runs 14.
- `com.dsh.web` — user LaunchAgent, `KeepAlive=true`, `/bin/bash ~/Projects/dsh-salvage/scripts/dsh-web-agent.sh`, running pid 1146; **App-managed · DSH**.
- `ai.hermes.gateway` — user LaunchAgent, running pid 87719, last exit 75; **Protected · Hermes** (never disabled/restarted).
- `local.agent-config-backup` — user LaunchAgent, `StartCalendarInterval` 09:00, script exists, loaded idle; **Normal**.
- `/Library/LaunchAgents` / `/Library/LaunchDaemons` third-party jobs are **Admin required** (visible, inspect only; Curfew never uses root).
- `/usr/bin/sfltool dumpbtm` **hung >20 s** on this host: never invoked by default or tests; show `Background Items list unavailable — open System Settings → General → Login Items` and a button opening `x-apple.systempreferences:com.apple.LoginItems-Settings.extension`.

**MCP servers:** 15 running MCP-related processes, ~156 MB summed RSS.

- **DSH web (pid 1316):** 10 stdio children — fleet `sys1`, `sdm1`, `sem1`, `gen1`, `blend1` (`fleet/services/*/service/mcp_server.py`), `wordcraft` (1420), `gridcraft` (1421), `deckcraft` (1422), `pdfcraft` (1423), Open Design `daemon-cli.mjs mcp` (62544).
- **Hermes Agent (gateway 87724):** 3 children — `pdfcraft` (87750), `wordcraft` (87751), `sys1` (87752).
- **Launchd/app-managed:** `dev.dsh.bridge` → `dsh-salvage/bridge/bridge-mcp.mjs` (pid 1137); `application.io.open-design.desktop…` → Open Design `--headless --od-mcp-managed` (pid 66813).
- **Config entries:** Hermes `~/.hermes/config.yaml` has 6 enabled (`pdfcraft`, `wwjd`, `sys1`, `wordcraft`, `deckcraft`, `gridcraft`; only 3 children running — `wwjd`/`deckcraft`/`gridcraft` configured idle). Codex `~/.codex/config.toml` has `node_repl`, `computer-use` (`enabled=false`), `tinyfish` (remote URL; host only shown). OpenCode `~/.config/opencode/opencode.json` has `railway mcp` enabled, not running. Claude `.claude.json` has empty `mcpServers` sections (no entries). omp/ZCode none found. DSH config path to be discovered; if its format/path is not safely editable (project file/unknown syntax) it is **read-only, manual removal needed**.
- **N2 live re-measure (2026-12-23, later than the probe above):** 18 running MCP processes — DSH 10, Hermes **5** (pdfcraft, wordcraft, sys1, **deckcraft 87754, gridcraft 87755**), launchd/app 2, plus `wwjd` (pid 42099) matched to Hermes config and omp config. Shared servers **5** (pdfcraft, wordcraft, sys1, deckcraft, gridcraft). Config entries **15**: Hermes 6, Codex 3, OpenCode 1, **Claude 1** (`tinyfish` remote), **omp 1** (`wwjd`), **ZCode 3** (`memory`/`cloudflare` idle, `openship` remote), DSH read-only/manual (no parseable MCP config; observed parent only). The deterministic fixture golden encodes the original 15/DSH10/Hermes3/launchd2 gate; the live probe reports exact current counts and explains the drift rather than padding. `Orphaned` requires **no harness config reference, no observed harness parent, and no launchd/app owner**.
- **Mockups:** `docs/plans/mockups/2026-12-23-memory-relief/` — `startup.html` + `startup-night.png`/`startup-paper.png`/`startup-modal.png`, `mcp.html` + `mcp-night.png`/`mcp-paper.png`/`mcp-modal.png`. Startup sample rows are fixture values except the real labels/counts; MCP rows match the measured 15-server set plus configured-idle entries. Night/paper tokens; no clipping; review captures are tall full-page controls.

## Scope

### A. Startup items & launchd

- **Sources:** `~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons` via `plutil -convert json` (Label, Program/ProgramArguments, RunAtLoad, KeepAlive, StartInterval, StartCalendarInterval, WatchPaths, QueueDirectories, MachServices/Sockets, Disabled, AssociatedBundleIdentifiers, LimitLoadToSessionType, stdout/err paths); `launchctl list` + `launchctl print gui/<uid>/<label>` (state, pid, runs, last exit); System Events login items (`name, path, hidden`; missing path → `path not reported`, resolve installed app by name); running labels with no plist as `unregistered` (inspect only). Apple `/System` jobs counted/hidden.
- **Program-target resolution:** beyond `ProgramArguments[0]` existence, resolve script targets for interpreters (`/bin/bash <script>`, `/usr/bin/osascript -l JavaScript -e …`, `node <script>`, `python3 <script>`): a missing script path is a missing target (`Orphaned`, or `Restart loop` if exit≠0 & runs≥3). This is how `com.dsh.restart-head-once` is caught though `/bin/bash` exists.
- **Fields:** kind (agent/daemon/login_item/unregistered), scope (user/system/login/apple), plist path, label/name, program + args (redacted display), trigger summary, state (`running pid` + RSS, `loaded idle`, `disabled`, `missing program`, `unloaded`), runs, last exit, holding (procs, summed RSS, ports), owner/vendor (associated bundle/app or custom).
- **Verdict rules — first match wins:** `Protected` (Apple/Hermes/Curfew v2 self) → `Retired app` (plist/label belongs to retired app/legacy version not used by current app) → `Restart loop` (last exit ≠ 0 and runs ≥ 3) → `Orphaned` (program/script target missing) → `Admin required` (`/Library` third-party) → `Disabled` (`Disabled` flag) → `App-managed` (current app/vendor-owned) → `Normal`. This precedence is a code rule and is fed to the model-fit test explicitly.
- **Filters:** All, Login items, User agents, System-wide, Running, Review (Retired/Orphaned/Restart loop), Disabled; local search (60 rows at 1280).
- **Actions (preview → journal intent → act → verify → outcome; no auto, no root):**
  - Disable user LaunchAgent: `launchctl disable gui/<uid>/<label>` + `launchctl bootout gui/<uid>/<label>`, verify disabled/unloaded, record old pid/RSS; Enable reverses with `launchctl enable` + `launchctl bootstrap gui/<uid> <plist>`.
  - Quarantine plist (user agents): bootout, move plist to restorable quarantine with manifest; restore puts it back and optionally re-bootstraps; never delete.
  - Remove login item via System Events (`delete login item "<name>"`), refusal on permission denial (`refused:apple-event-denied`, unchanged); Open Login Items settings always available.
  - Refuse Apple/Hermes/Curfew v2/self/ancestor, `/Library` system-wide (`Admin required`), unregistered labels; `/Library` and Apple inspect-only.
  - `com.adelvillar1.curfew-menubar` is allowed under user-agent guards with the exact warning: "legacy 0.2.1 label; this plist now points at the installed Curfew.app with --background; v2 does not use it; not running."
- **CLI:** `curfew startup [--json] [--user|--system|--login|--review|--running]`; `curfew startup disable|enable|quarantine <label> [--dry-run|--yes]`; `curfew startup login-remove <name> [--dry-run|--yes]`; dry-run default; exit 0–6; `--store` QA; JSON goldens.
- **Tests:** fixture plists (normal, orphan, restart loop, disabled, empty/.bak, system-wide, Hermes, legacy Curfew, interpreter-missing script, unregistered); login-item fixture with missing paths; verdict precedence table; guard table; dummy user LaunchAgent in TempDir + injected `launchctl` runner for disable/enable/quarantine; login runner stub; **no real startup item or login item changed**; `sfltool` never invoked.

### B. MCP servers, harness usage & uninstall

- **Process inventory:** match running processes by MCP argv/executable (`mcp` subcommand, `mcp_server.py`, `*mcp*.mjs`, `daemon-cli.mjs mcp`, `--od-mcp-managed`, or exact config command/args), parent ancestry, launchd label, RSS/age/ports; group same server across harnesses by canonical key (name + command path or URL).
- **Config readers (read-only, no secrets):** Hermes YAML `mcp_servers`; Codex TOML `[mcp_servers.*]`; OpenCode JSON `mcp`; Claude `~/.claude.json`/`~/.claude/settings.json`/project `.mcp.json`; omp/ZCode only if config exists; DSH adapter read-only if not safely editable. Emit names, transport, command path, args (redacted display), URL **host only**, enabled; never env values, `env_vars`, API keys, bearer tokens, or URL query/tokens. Redaction tests with fixture secrets.
- **Harness attribution:** configured (config entry references server) + observed (running pid parent chain under harness gateway/web process or launchd label); chips show source (`config`, `observed`, both); shared servers list all harnesses; standalone/launchd/app-managed show `launchd`/`app-managed`.
- **Status — first match wins:** `Broken` (config command/script path missing) → `Orphaned` (running MCP process, no harness config reference, **no observed harness parent**, no launchd/app owner) → `Disabled` (`enabled=false`, not running) → `Remote idle` (URL entry, no local process; never probed) → `App-managed/launchd` (launchd job/app-owned MCP, no harness config) → `In use` (running and referenced by harness config or observed parent) → `Configured idle` (enabled config, no process; stdio may start on demand — **not called unused**). "Not started since boot" is an observation, not a verdict. Review queue = Disabled/Orphaned/Broken; any entry can be explicitly uninstalled.
- **Uninstall/restore (preview → journal intent → act → verify → outcome; no auto, no root):** preview lists selected harness entries, config paths, pids/RSS, install source, shared-harness warning, harness reload note. Config entry: back up whole config 0600 to quarantine, remove only the named entry via adapter (Hermes YAML, Codex TOML, OpenCode/Claude JSON), preserve unrelated keys, re-parse/validate, atomic replace, rollback on failure. Hermes exception: explicit user-initiated config edit only; `~/.hermes/cache/**` never traversed; gateway never restarted; new sessions pick up. DSH/unknown/project configs read-only with manual instructions. Running processes: SIGTERM after config removal (or Stop orphan), wait 5 s, verify; no SIGKILL; `partial:still-running` if still alive; no harness restart. Optional quarantine install dir only user-local `~/.local/share/<tool>/<version>`; never delete project source (`~/Projects/**`, `~/Developer/**`), system paths, `/Applications`, Hermes runtime, or shared managers; second explicit confirmation. Restore config backup/entry and optionally install dir; journal; verify. Remote entries config-only.
- **CLI:** `curfew mcp [--json] [--running|--review|--idle]`; `curfew mcp uninstall <server> [--from harness]… [--all] [--stop] [--quarantine-install] [--dry-run|--yes]`; `curfew mcp restore <journal-id>`; dry-run default; exit 0–6; `--store`; JSON goldens.
- **Tests:** fixture harness configs (YAML/TOML/JSON + unsupported DSH) with fake secrets → no secret in JSON/UI/journal; process/ancestry fixtures (DSH fleet, Hermes children, shared server, launchd bridge, Open Design, orphan, broken path); config edit preserves unrelated entries, backup/restore round-trip, failure rollback; stop runner stub; quarantine boundary; no real config edited, no real MCP process stopped; no network.

### C. UI (on shared shell)

- **Startup view** matching `startup.html`: metrics, filter chips, startup inventory, selected-item inspector, disable/quarantine modal, Login Items settings button, BTM-unavailable note.
- **MCP view** matching `mcp.html`: metrics, filters, server table with harness chips, selected-server inspector, unused/review panel, uninstall modal.
- Nav order: Overview, Processes, Memory, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep (10 items); if the Memory plan is not yet built, 9 items without Memory and captures use the implemented views. ⌘K includes Startup and MCP. Capture matrix: final 40 (10 views × 2 themes × 2 sizes) + Startup/MCP modals; with Memory absent, 36. Night/paper at 1280×880 and 1024×768; tall controls for full-page review; vision-read clean.

## wwjd atomization & model fit

**Method.** The MCP `what_would_jev_do` tool in this session had no framing model (plugin process lacked the provider key), so per the `what-would-jev-do` skill the same plugin `server.mjs` was driven over stdio with the credential loaded inside the child process (never printed):

1. `strategy: "atomize"`, `execute: false` on the additions brief → **12 atoms, verdict `partial`** (`~/.hermes/cache/scratch/wwjd_newadditions.json` → `.out`).
2. Custom heads battery, `execute: true` on 6 startup samples + 6 MCP samples + 2 safety nouls (`wwjd_newadditions_heads.json` → `.out`).

**Atomization (12 atoms) and reviewed route**

| # | Atom | wwjd family / result | Review decision |
| --- | --- | --- | --- |
| 1 | Parse launchd plists, `launchctl`, System Events login items | code (`none`) | **Code** — exact parsing |
| 2 | Compute startup fields (trigger, state, runs, last exit, ports, scope, owner) | code (`none`) | **Code** — parse/join/threshold |
| 3 | Classify each startup item into the 8 verdicts | Jev / `startup_item_class` Choice (`full`) | **Code rules** — closed-set lookup over measured fields; Jev matched 6/6 (0.79–1.00) but adds no authority; no head in v1 |
| 4 | Match MCP processes by argv/path/ancestry | code (`none`) | **Code** — deterministic matching |
| 5 | Read harness configs (Hermes YAML, Codex TOML, OpenCode/Claude JSON, DSH guard) | agent (`none`) | **Code** — deterministic adapters, agent implements; DSH read-only if unsafe |
| 6 | Group same MCP server, attribute harness, assign status | GLiDE / `mcp_server_status` Choice (`partial`) | **Code** — grouping/attribution code; status rules; Jev matched 6/6 (1.00) but is lookup |
| 7 | Select review queue (disabled/orphaned/broken; explicit uninstall any) | Jev (`rules`) | **Code** — filter over statuses |
| 8 | Build redacted AI advisor payload | agent (`none`) | **Code** — field selection/redaction (advisor remains Memory-plan scope) |
| 9 | Advisor request state machine (schema/cache/errors) | Jev (`rules`) | **Code** — HTTP/schema/cache state machine; narrative suggestion stays explicit-request LLM exception |
| 10 | Enforce advisory label / non-authorization | Jev (`rules`) | **Code** — schema/policy validation |
| 11 | Startup remediation action + pre-action safety | agent + `startup_remediation_safe` noul | **Exec + code guards** — Jev `yes p=0.85`; no authority |
| 12 | MCP uninstall action + pre-action safety | agent + `mcp_uninstall_safe` noul | **Exec + code guards** — Jev `yes p=0.51 [confirm]`; shows a model head can stall a guard-approved plan; no authority |

**Heads battery — agreement with code rules**

| Head | Samples | Agreement | Probabilities |
| --- | --- | --- | --- |
| Startup verdict Choice (+ companion noul) | `curfew`, `restart_once`, `hermes_gateway`, `custom_backup`, `onedrive_updater`, `orphan_demo` | **6/6** | Retired app **0.79** (curfew); Restart loop, Protected, Normal, Admin required, Orphaned all **1.00**; companion nouls 0.99–1.00 |
| MCP status Choice (+ companion noul) | `pdfcraft`, `wwjd`, `computer_use`, `bridge`, orphan, broken | **6/6** | In use, Configured idle, Disabled, App-managed/launchd, Orphaned, Broken all **1.00**; companion nouls 1.00 |
| `startup_remediation_safe` noul | legacy Curfew user agent disable | — | **yes 0.85** `[act]` |
| `mcp_uninstall_safe` noul | pdfcraft config quarantine + SIGTERM + safeguards | — | **yes 0.51** `[confirm]` |

**Warnings / limits:** the tool flagged "no companion noul" on each Choice even though companion nouls were supplied (mechanical check); the 13-node budget stopped expansion; 6 startup + 6 MCP samples are **not** a calibration corpus; Jev's 0.79 on the retired-Curfew boundary is uncertainty where the code rule is deterministic; the MCP safety noul at 0.51 would route to confirm even though the preview lists all guards and the action is reversible — evidence that a model head must not gate or authorize. GLiDE/GLiNER/embeddings/agent families were not run for classification beyond framing; no real API goes through Curfew.

**Model-fit decision**

- **Startup/MCP v1 is rules-only.** No Jev, GLiDE, GLiNER, embeddings or LLM call for inventory, verdicts, filters, harness attribution, uninstall, restore or safety guards. No runtime network. Model output cannot authorize an action.
- **Optional shadow heads stay off.** If a labelled corpus of adjudicated startup/MCP cases ever exists, `startup_item_class` / `mcp_server_status` could be evaluated as shadow-only heads to find rule gaps; not in this plan, off by default, never authoritative.
- **Future model-worthy atom:** "purpose unclear / likely vestigial" advisory for healthy non-orphan items requires a grounded purpose catalogue + labelled evaluation; not v1. Do not turn "Configured idle" into "unused".
- **AI alternatives advisor** stays exactly as written in the Memory plan: explicit on-demand, redacted, schema-validated, advisory only; this wwjd pass does not widen it.

Provenance: `~/.hermes/cache/scratch/wwjd_newadditions.{json,out}`, `wwjd_newadditions_heads.{json,out}`; no credentials printed.

## Milestones

| M | Scope | Gate |
| --- | --- | --- |
| **N0** | Startup collector/model/verdict precedence + `curfew startup --json` + fixtures/goldens; login-item path handling; program/script target resolution | Counts match 34/7/11/8; legacy Curfew facts correct (not running, v2 `--background` path); `restart-head-once` Orphaned (runs 1, exit 127, missing script); fixture proves Restart loop; no `sfltool`; tests green |
| **N1** | Startup actions + CLI: disable/enable/quarantine user agents, login-item remove, guards, journal, dummy-agent e2e, TempDir `--store` | Dry-run no journal; dummy agent disabled/restored; refusals; no real startup item changed |
| **N2** | MCP collector + config adapters + attribution + status precedence + `curfew mcp --json` + goldens; secret redaction | 15 servers DSH 10/Hermes 3/launchd-app 2; shared pdfcraft/wordcraft/sys1; Hermes 6/Codex 3/OpenCode 1/Claude 0; no secrets/network |
| **N3** | MCP uninstall/restore: config quarantine/rollback, SIGTERM stop, optional user-local install quarantine, guards, journal; fixtures + runner stubs | Preview names entries/pids; build/restore round-trip; boundary refusals; no real config/MCP changed |
| **N4** | Startup + MCP views on shared shell: 10 nav (or 9 without Memory), filters/inspectors/modals, ⌘K, captures 40/40 (36 without Memory) + modals | Night/paper × 1280/1024 vision-read clean; no clipping; tokens match mockups |
| **N5** | Docs (DESIGN/FUNCTIONAL/TECHNICAL/feature/README), CLI goldens, Evidence, reviewer gate, package/install, ledger | Reviewer SHIP; tests green; app repackaged; no real startup/MCP mutation in tests |

## Acceptance criteria

- [ ] S0 `blood check && blood test` green; existing tests unbroken; builds `curfew.main` and `curfew.app.main`.
- [ ] S1 Startup inventory: 34 user agents, 7 `/Library/LaunchAgents`, 11 `/Library/LaunchDaemons`, 8 login items on this Mac; Apple system jobs hidden/counted; login items missing path show `path not reported`; `sfltool` never called; BTM note + Login Items settings button.
- [ ] S2 Startup facts/rules: `com.adelvillar1.curfew-menubar` shown **not running**, legacy label, plist points to installed `Curfew.app --background`, verdict Retired app; `com.dsh.restart-head-once` script missing + exit 127 + runs 1 → **Orphaned** (Restart loop requires runs ≥ 3; fixture with runs 14 proves that branch); `com.dsh.web` App-managed; `ai.hermes.gateway` Protected; `local.agent-config-backup` Normal; `/Library` Admin required; fixture precedence table; triggers/fields/ports/RSS shown.
- [ ] S3 Startup actions: disable/enable/quarantine user LaunchAgents + remove login item with preview, guards (self/ancestor/Apple/Hermes/system-wide/unregistered), journal intent/outcome, reversible; TempDir dummy LaunchAgent e2e; no real startup/login item changed in tests.
- [ ] S4 MCP inventory (host-conditional): fixture golden encodes 15 running servers attributed DSH 10 / Hermes 3 / launchd-app 2, shared pdfcraft/wordcraft/sys1, config entries Hermes 6 / Codex 3 / OpenCode 1 / Claude 0; live probe on this Mac reports exact current counts with host drift explained, no secret/env/token leakage, no network. N2 live: 18 running (DSH 10 / Hermes 5 / launchd-app 2 / wwjd 1), shared 5, entries Hermes 6 / Codex 3 / OpenCode 1 / Claude 1 / omp 1 / ZCode 3, DSH read-only/manual.
- [ ] S5 MCP status precedence: In use, Configured idle (not called unused), Disabled, Orphaned (running, no config, no observed harness parent, no launchd/app owner), Broken (missing path), Remote idle, App-managed/launchd; fixtures; no fabricated "unused".
- [ ] S6 MCP uninstall/restore: preview entries/config paths/pids/install source/shared warning; config quarantine + whole-file backup + restore/rollback; SIGTERM stop + 5 s verify (no force-kill, no harness restart); optional user-local install dir quarantine only; project source/system/Hermes cache untouched; backups 0600, secrets redacted; fixtures + runner stubs; no real MCP/config changed.
- [ ] S7 CLI: `curfew startup` and `curfew mcp`/`uninstall`/`restore` JSON + goldens + exit codes 0–6; dry-run default; `--store` QA; help/docs.
- [ ] S8 UI: Startup + MCP views with filters/inspectors/modals/unused panel; nav 10 with Memory (or 9 without); 40/40 captures (36 without Memory) + Startup/MCP modals, vision-read clean; ⌘K includes Startup/MCP; no clipping.
- [ ] S9 Docs: DESIGN tokens/views, FUNCTIONAL rules/actions/guards, TECHNICAL packages/contracts/privacy, feature page, README; Evidence mapping each S0–S11; KI ledger disposition; reviewer SHIP; app repackaged/reinstalled.
- [ ] S10 Model-fit: plan records wwjd atomization + heads review; Startup/MCP v1 rules-only; no Jev/GLiDE/GLiNER/embedding/LLM call in inventory/triage/actions; model safety nouls not used; AI advisor unchanged from Memory plan.
- [ ] S11 Safety/privacy: no root; no secret in JSON/UI/journal; Hermes runtime/cache untouched; no auto-disable/uninstall; preview+confirm; real-machine mutations only TempDir/dummies in tests; real scans visible in Evidence.

## Verification

- **S1/S2:** `curfew startup --json` vs `ls`/`launchctl list`/`plutil`/System Events login items; fixture plist corpus; precedence tests; `sfltool` absence asserted in test log; capture tall controls.
- **S3:** guard matrix; TempDir dummy LaunchAgent + injected `launchctl` runner (disable/enable/quarantine); login runner stub; CLI dry-run/apply on dummy; journal lines; no real mutation.
- **S4/S5:** `curfew mcp --json` vs live `ps` ancestry/config probes; fixture configs with fake secrets → grep redaction; shared-harness cases; status precedence tests; no network spies.
- **S6:** config edit/backup/restore/rollback round-trip; stop runner stub; quarantine boundary tests; `--store` isolation; no real config/MCP process changed.
- **S7/S8/S9:** goldens, exit matrix, docs links; `blood check`/`blood test`; 40/40 capture matrix (36 without Memory) + modals; vision reads; reviewer matrix; package/install.
- **S10:** wwjd outputs retained in scratch and summarized in this plan; code grep asserts no model/network call in startup/MCP paths.

## Decisions / risks

- **Legacy Curfew plist:** label/plist is 0.2.1, but it resolves to the installed v2 binary with `--background` and is not running; show exact facts and warning; do not assert it is currently consuming resources.
- **Restart-loop measurement correction:** `com.dsh.restart-head-once` reports `runs = 1` (`launchctl print`, 2026-12-23), not 14; its 14-runs sample came from the mockup, not the host. Live verdict is Orphaned (missing script, last exit 127); the Restart loop rule is unchanged (exit != 0 and runs >= 3) and is exercised by a fixture. Do not fabricate run counts.
- **Startup BTM gap:** Background Items (SMAppService/BTM) are not fully enumerated; `sfltool dumpbtm` hung >20 s; login items + launchd plists cover the visible set; System Settings deep link for the rest; document as a limit.
- **Startup safety:** disabling a user agent can stop a vendor updater/helper; preview states what stops; Enable/Quarantine restore; Apple/Hermes/self guarded; `/Library` admin required; no root.
- **MCP uninstall limits:** only supported config formats edited; DSH/unknown/project read-only; uninstall = config entry quarantine + SIGTERM matching pids; package/install-dir quarantine opt-in and user-local only; project source/system deps/Hermes cache never deleted; no hot reload/harness restart; config backups may contain secrets → 0600, never rendered, removed with quarantine.
- **MCP attribution edges:** two harnesses each spawn a same-named server → two pids; uninstall from one harness leaves the other; same canonical command groups rows; same name/different command stays separate; orphan requires no config **and** no observed harness parent **and** no launchd/app owner.
- **Host time-shift:** live MCP counts/entries changed between the first probe (15 running, Claude 0/omp 0/ZCode 0) and N2 (18 running, Claude 1/omp 1/ZCode 3; Hermes 5 children) because harnesses spawned more children and configs existed/were discovered. Fixture golden pins the approved gate set; live evidence records exact current counts and drift; do not treat fixture counts as a host promise.
- **Orphaned clarification:** a DSH server is not Orphaned when only observed-parent attribution exists (DSH config is read-only/unparseable); Orphaned needs no config reference **and** no observed harness parent **and** no launchd/app owner.
- **Model fit:** Jev matched 6/6 + 6/6 on simple rule-derived samples and still returns 0.51 on a safe MCP uninstall; rules remain authoritative; no model heads in v1; optional shadow only with labelled data.
- **Mockup provenance:** Startup/MCP captures are sample fixture UI; real facts (labels/counts/legacy not running) are in Context; some rows are illustrative; tall 1280×1000/1250 captures are full-page review controls.

## Evidence — N0

Date: 2026-12-23 (CST). Scope: N0 only — Startup inventory collector/model/rules + `curfew startup [--json]` + fixtures/golden/tests. No Startup actions (N1), no MCP (N2/N3), no UI (N4), no docs/reviewer/package (N5); plan status stays `active`.

**Build, lint, tests**
- `~/.blood/bin/blood check` → `ok: check` (exit 0).
- `~/.blood/bin/blood test` → `ok listed=0 picked=139 executed=85 passed=139 failed=0 skipped=0 refused=0 cached=54` (baseline 126; +13 new `startup` tests — fixture golden/round-trip/counts, named items, verdict precedence table, plist/launchctl parsers, program/script targets, login items + denied, unregistered/apple-hidden/strays, redaction, filters + exit matrix, sfltool absence, live read-only `--store`).
- `~/.blood/bin/blood build curfew.main -o build/curfew` → `ok: built curfew.main -> build/curfew`.

**Live run on this Mac (read-only, TempDir `--store`)**
- Store: `/Users/alejandrodelvillar/.hermes/profiles/builder/cache/scratch/n0-store.6COKP3`; command `./build/curfew startup --json --store "$STORE" > /tmp/n0-live.json`; exit **1** (review items present); `ls -A "$STORE" | wc -l` → **0** (nothing written; `--store` note present in Notes); JSON sha256 `e406338ee20feb88c9d28b18376f342b461ae6aa9411fc81fd8594f0f578365f`; `CapturedAt` 1798048254; `Errors: []`.
- `Counts`: User **34** (UserPlists **32**, UserStray **2**), SystemAgents **7**, SystemDaemons **11**, Login **8**, Unregistered **19**, AppleHidden **912**, Total **77** (Apple-loaded `com.apple.*`/`application.com.apple.*` labels with no local plist hidden: 537).
- `Summary`: Protected 3 · RetiredApp 1 · RestartLoop 1 · Orphaned 7 · AdminRequired 15 · Disabled 2 · AppManaged 28 · Normal 20 · Total 77.
- Capture time: `capture: 248 ms` (one bounded pass: `/bin/launchctl list/print-disabled/print` batch, `/usr/bin/plutil` batch, `/bin/ps`, `/usr/sbin/lsof -iTCP -sTCP:LISTEN`, `/usr/bin/osascript`; capacity PRINT_CAP 140; every call `std.sys.timeout`-bounded). `sfltool` never invoked: the only 3 JSON mentions are BTM note text (`BTM.Available=false`, `BTM.SettingsURL=x-apple.systempreferences:com.apple.LoginItems-Settings.extension`); test `startup safety: no sfltool command in startup sources` asserts the scan collector never names the binary.
- Named facts (live):
  - `com.adelvillar1.curfew-menubar` — agent/user, `State: loaded idle`, `Running: false`, `PID: null`, Runs 1, Exit 0, `Program: /Users/alejandrodelvillar/Applications/Curfew.app/Contents/MacOS/Curfew`, Args `["--background"]`, verdict **Retired app** (`startup.retired_app`), Warning `legacy 0.2.1 label; this plist now points at the installed Curfew.app with --background; v2 does not use it; not running.` (warning carries "not running"; the item is not claimed to consume resources).
  - `com.dsh.restart-head-once` — `State: missing program`, Runs **1**, Exit **127**, Args `["/tmp/dsh-restart-head-once.sh"]`, note `interpreter script target missing: /tmp/dsh-restart-head-once.sh`, verdict **Orphaned** (`startup.orphaned`) per the corrected rule (Restart loop requires runs ≥ 3; live runs = 1 — measurement corrected in `87c3077`; the loop branch is proven by the fixture below).
  - `com.dsh.web` — `State: running`, `PID: 1146`, runs 1, exit 0, RSS 485,539,840 B, Trigger `RunAtLoad · KeepAlive`, verdict **App-managed** (`startup.app_managed`), owner `dsh`.
  - `ai.hermes.gateway` — `State: running`, `PID: 87719`, runs 3, exit 75, RSS 746,700,800 B, Trigger `RunAtLoad · KeepAlive`, verdict **Protected** (`startup.protected_hermes`), inline `-e` JS arg redacted (`…(575 bytes redacted)`), `EnvironmentVariables` never read/emitted.
  - `local.agent-config-backup` — `State: loaded idle`, runs 5, exit 0, Trigger `StartCalendarInterval 09:00`, `/bin/bash /Users/alejandrodelvillar/.local/bin/agent-config-backup`, verdict **Normal** (`startup.normal`).
  - `/Library/LaunchAgents` (7) + `/Library/LaunchDaemons` (11) third-party jobs → **Admin required** (inspect only; no system non-Admin rows).
  - Login items (8): `OneDrive Sync Service` and `Google Drive` resolve to installed apps (`/Applications/OneDrive.app`, `/Applications/Google Drive.app`) → **App-managed**; the other six (`Otter`, `Microsoft 365 Copilot`, `LM Studio`, `DigUp`, `MiniMax Agent`, `Comet`) report `path not reported by System Events` → Normal.
- Live findings not fixed in N0 (inspect-only): `com.workbuddy.converter` program `.venv/bin/python` missing → Orphaned (KI-69); `so.stencil.tern.remote` in `launchctl list` but `launchctl print gui/501/…` not found → Runs null (KI-70); five empty Google Keystone placeholder plists → Orphaned with placeholder note (KI-71).

**Deterministic fixture corpus + golden (no host dependence)**
- `./build/curfew startup --fixtures fixtures/startup --json` → exit 1; output sha256 `a68b95b66a11b37320e3fc69df24bf6a132fc1f906ed6106f2a1a15b44ef3264` == `fixtures/startup_contract.golden` (`blood test` golden equality + round-trip decode).
- Fixture counts: User 25 (23 plist, 2 stray: `.bak` file + dir), SystemAgents 3, SystemDaemons 3, Login 8, Unregistered 4, AppleHidden 42, Total **41**. Summary: Protected 5 · RetiredApp 2 · RestartLoop 1 · Orphaned 5 · AdminRequired 6 · Disabled 2 · AppManaged 4 · Normal 16.
- Fixture proves: `com.dsh.restart-head-once` runs **14**, exit 127, missing `/tmp/dsh-restart-head-once.sh` → **Restart loop** (precedence over Orphaned); legacy Curfew → Retired app + warning; `ai.hermes.gateway` → Protected · Hermes; `com.dsh.web` Holding Processes `[1146, 1200]`, RSS 5,242,880 B, Ports `[8787]`, App-managed; `local.agent-config-backup` calendar `09:00` Normal; `/Library` → Admin required; interpreter missing scripts (node/python/bash) → Orphaned; empty keystone `{}` → Orphaned + placeholder note; osascript inline `-e` → Normal; Disabled flag and launchctl print-disabled → Disabled; unknown/unregistered → inspect-only; secrets (`FAKE-*`, `Bearer`, env values) absent from golden (0 matches).
- `--store` isolation: TempDir store stays empty after live run (`0` entries) and after the fixture read (test `startup live collector: read-only, --store writes nothing, every tool bounded`); `startup` writes no journal/state in N0.

**Gate mapping (N0)**
- Counts 34/7/11/8 + Apple hidden 912 → live run above.
- Legacy Curfew facts + warning → live + fixture (`com.adelvillar1.curfew-menubar`).
- `restart-head-once`: live Orphaned (runs 1, exit 127, missing script); fixture Restart loop (runs 14) → tests `startup named items` + fixture golden.
- No `sfltool` invocation → source grep test + live Notes/`BTM` fields.
- Tests green → `blood check` ok, `blood test` 139/139.
- Verdict precedence table → test `startup precedence: Protected beats Retired/Restart/Orphaned/Disabled; first match wins`.
- Program/script target resolution → test `startup program target…` (bash/zsh -lc/osascript/node/python, inline vs script, missing script).
- Login item path handling → fixture login items + tests (`path not reported`, resolved app, missing reported path Orphaned, denied → exit 3).

## Evidence — N1

Date: 2026-12-23 (CST). Scope: N1 only — startup actions (disable/enable/quarantine user LaunchAgents, login-item remove, quarantine restore) with guards, previews, journal intent/outcome, CLI verbs and tests. No UI (N4), no MCP (N2/N3), no memory plan, no docs/reviewer/package (N5); plan status stays `active`. Started from `8681f5e`; commits `061c576` (core + tests) and `d4475dd` (CLI).

**Build, lint, tests**
- `~/.blood/bin/blood check` → `ok: check` (exit 0).
- `~/.blood/bin/blood test` → `ok listed=0 picked=152 executed=98 passed=152 failed=0 skipped=0 refused=0 cached=54` (baseline 139; +13 new N1 tests in `tests/startup_exec_tests.blood`, all action tests pass).
- `~/.blood/bin/blood build curfew.main -o build/curfew` → `ok: built curfew.main -> build/curfew`.
- Fixture inventory unchanged: `./build/curfew startup --fixtures fixtures/startup --json` → exit 1 (review rows), sha256 `a68b95b66a11b37320e3fc69df24bf6a132fc1f906ed6106f2a1a15b44ef3264` == `fixtures/startup_contract.golden` (same as N0).

**N1 action tests (all with injected `SimStartupTools`; no real launchctl/osascript mutation; TempDir home/store)**
- Guard matrix: Apple / Hermes / Curfew self refuse before any tool call; `/Library` and Apple system plists (injected system roots) refuse `admin-required` / `protected-apple`; unregistered loaded label → `refused:unregistered` (exit 6); missing label → `refused:not-found` (exit 2); symlink plist, symlinked LaunchAgents dir, directory named `.plist` → `refused:path-escape`; parse error → `refused:plist-parse-error`; Label mismatch → `refused:label-mismatch`; invalid label; uid 0 → `refused:root-not-allowed`; no journal written and no mutating command issued.
- Ancestor guard: running pid 4242 made parent of the test process in the ps fixture → `refused:protected-ancestor`; normal running pid 2000 preview records PID, RSS 4,194,304 B, runs 2, exit 0 and `stops running process pid 2000 (4 MB RSS)` warning.
- Dry-run: legacy `com.adelvillar1.curfew-menubar` preview (loaded idle, not running, verdict `Retired app`, exact N0 warning, commands disable+bootout, reversible enable) with `FAKE-SECRET` env/arg redacted (`API_TOKEN=***`), non-legacy `com.example.curfew-helper` allowed, no journal, store empty, no mutating commands; enable/quarantine/login/restore previews also checked.
- Disable apply: running pid 2000 → commands disable+bootout, sim list row removed/print gone/disabled set; journal intent+outcome (seq 1/2, action Disable, plan has label/pid/RSS, outcome `disabled` verified true, balanced); not-loaded target skips bootout with note; bootout failure rolls back `enable` and leaves list/print/disabled unchanged, outcome `failed:bootout(exit 1)` verified false (exit 1).
- Enable apply: disabled+unloaded → enable+bootstrap, sim loaded/print created, outcome `enabled`; bootstrap failure rolls back `disable` leaving original state; RunAtLoad=true with no pid/runs fails verification and rolls back disable+bootout (state unchanged).
- Quarantine/restore round-trip: manifest + `startup.json` written beside `payload/0_<basename>`, plist bytes and mode preserved, original gone, bootout issued, journal Quarantine intent+outcome with QID in plan; restore dry-run previews optional bootstrap with no journal/no tool call; restore apply by journal entry id `startup:quarantine:local.demo-agent` restores original bytes+mode, removes payload, writes marker, runs optional bootstrap, journal Restore intent+outcome; second restore `already-restored` no-op; bootout failure leaves plist/list unchanged; unloaded quarantine skips bootout and restore leaves unloaded with no bootstrap call; conflict destination leaves replacement + quarantine intact (exit 4); invalid id; `--store` isolation (second store → `refused:not-found`, empty store); not-found exit 2.
- Login-remove: exact name in stub System Events list; preview command `/usr/bin/osascript -e 'tell application "System Events" to delete login item "Otter"'` with non-reversible warning, no delete call; apply deletes + re-lists + journals LoginRemove; missing name exit 2; quote/newline/backslash names `refused:invalid-login-name`; Hermes/Curfew/Apple guarded; list-denied → `refused:apple-event-denied` exit 3 no journal; delete-denied → intent+outcome `refused:apple-event-denied`, login item unchanged, exit 3.
- Unreadable journal: apply returns `journal-unreadable` exit 5, no mutating command, journal bytes unchanged; restore same. Exit matrix 0/1/2/3/4/5/6; `StartupActionDoc` JSON round trip; source grep: no `sfltool`, no network calls in startup action sources.

**Real-machine dry-run proof (read-only; `--store` TempDir; no mutation)**
- `./build/curfew startup disable com.adelvillar1.curfew-menubar --store /tmp/n1-live.2RUPPI` → exit 0; `Retired app`, loaded=true running=false pid=- runs=1 exit=0, exact warning `legacy 0.2.1 label; this plist now points at the installed Curfew.app with --background; v2 does not use it; not running.`, commands `/bin/launchctl disable gui/501/com.adelvillar1.curfew-menubar` + `bootout gui/501/com.adelvillar1.curfew-menubar`, `dry-run: no journal written (...)`.
- `./build/curfew startup quarantine com.dsh.restart-head-once --store ...` → exit 0; Orphaned, runs=1 exit=127, missing script note, bootout command, quarantine note with temp store path; `./build/curfew startup enable com.dsh.restart-head-once --store ...` → exit 0 (enable; bootstrap skipped: already loaded); `./build/curfew startup login-remove Otter --store ...` → exit 0 (System Events read-only list; exact delete command preview, non-reversible warning); `./build/curfew startup disable com.microsoft.OneDriveStandaloneUpdater --store ...` → exit 4 `refused:admin-required` (`/Library` job); `ai.hermes.gateway` → exit 4 `refused:protected-hermes`; `dev.curfew.app` → exit 4 `refused:protected-curfew-self`; `restore no-such-id` → exit 2 `refused:not-found`.
- `--json --store ...` on legacy → exit 0; JSON has Action/Mode/Target/Label/Scope/PlistPath/Program/Args/Loaded/Running/PID/RSSBytes/Runs/LastExit/Verdict/Rule/Warning/Commands/Reversible/ReversibleBy/Warnings/Notes/Refused/Ok/Verified/Result/QID/Journal/Errors. After all dry-runs `ls -A "$STORE" | wc -l` → **0**.
- Bad flags: `--yes --dry-run` → exit 4; `--fixtures` on an action → exit 4; unknown action `bogus` → exit 4.

**Deviations / notes for Steward**
- Restore CLI accepts either the quarantine id (`qid` printed on apply) or the journal entry id `startup:quarantine:<label>` (resolved via journal plan `QID`).
- `StartupRoots` lets tests point `/Library`/`/System` dirs at TempDir (production uses real paths); no real `/Library` write ever happens.
- Action exit mapping: 0 dry-run/ok, 1 failed, 2 not-found, 3 apple-event-denied/permission-denied, 4 invalid/refusal/conflict, 5 journal-unreadable, 6 unregistered (inspect-only).
- New KIs appended: KI-72 (cross-volume quarantine mode), KI-73 (no unresolved-intent replay for startup), KI-74 (manifest/meta metadata mode not 0600). No docs/reviewer/package changes (N5). Remaining: N2 (MCP collector/adapters/attribution/status + fixtures), N3 (MCP uninstall/restore), N4 (Startup+MCP UI), N5 (docs/reviewer/package).

## Evidence — N2

Date: 2026-12-23 (CST). Scope: N2 only — read-only MCP inventory, harness config adapters, process/ancestry attribution, status precedence, `curfew mcp [--json] [--running|--review|--idle] [--fixtures DIR] [--store DIR]`, fixtures/golden/tests. No uninstall/restore (N3), no UI (N4), no docs/reviewer/package (N5), no memory plan; plan status stays `active`. Started from `ddc1e81`; commit `792dc0d` (model/scan/cli/fixtures/golden/tests + KIs 75–76; `.secretscan-ignore` added for synthetic fixture paths only).

**Build, lint, tests**
- `~/.blood/bin/blood check` → `ok: check` (exit 0).
- `~/.blood/bin/blood test` → `ok listed=0 picked=163 executed=108 passed=163 failed=0 skipped=0 refused=0 cached=55` (baseline 152; +11 new `mcp` tests: fixture golden/counts/round trip, named servers/attribution, config readers, string parsers, redaction, canonical grouping, attribution + PID-reuse guard, status precedence, idle-not-unused/filters/exit matrix, read-only source safety, live `--store` isolation).
- `~/.blood/bin/blood lint` → advice/warnings only (project-wide `needless_clone` style, matches existing files; no errors).
- `~/.blood/bin/blood build curfew.main -o build/curfew` → `ok: built curfew.main -> build/curfew`.

**Deterministic fixture corpus + golden (host-independent)**
- `./build/curfew mcp --fixtures fixtures/mcp --json` → exit **1** (review items present); 21,780 bytes; sha256 `8bb974202cbe18a52b74ce5307f6340ea3c134cbc1fcf6731b7c6e258f12083e` == `fixtures/mcp_contract.golden`; `std.json.encode`/`decode` round trip pinned in `tests/mcp_tests.blood`.
- Fixture `Counts`: Running **16** (15 attributed + 1 orphan), RunningServers **13**, Servers **18**, Harnesses **6**, ConfigEntries **10** (Hermes 6 + Codex 3 + OpenCode 1; Claude 0; omp/ZCode none; DSH read-only), Shared **3**, Review **3**, Idle **3**, AppManaged **2**, InUse **10**, ConfiguredIdle **2**, RemoteIdle **1**, Disabled **1**, Orphaned **1**, Broken **1**; `Errors: []`.
- Fixture proves the plan gate: DSH 10 processes (`sys1/sdm1/sem1/gen1/blend1` + `wordcraft/gridcraft/deckcraft/pdfcraft` + `open-design-daemon` 62544), Hermes 3 (`pdfcraft` 87750, `wordcraft` 87751, `sys1` 87752), launchd `dev.dsh.bridge` (1137) + app-managed `application.io.open-design.desktop…` (66813); shared `pdfcraft` pids `[1423,87750]`, `wordcraft` `[1420,87751]`, `sys1` `[1412,87752]` each one row with `dsh(Observed)` + `hermes(Config+Observed)` chips; `loop` Orphaned; `node_repl` Broken (missing command in fixture manifest); `computer-use` Disabled; `tinyfish` Remote idle (host `agent.tinyfish.ai` only); `railway`/`wwjd` Configured idle with "not unused" warning/note; noise rows (Opera `enable-webmcp`, crashpad `enable_mcp_ipc_server`, `tail /…/mcp.log`, `bash -c … curfew mcp`, `build/curfew mcp`) never matched.
- Redaction: fixture carries fake secrets in Hermes env/args, Codex `env_vars`/`.env` table/URL query, OpenCode env, Claude keys/history, DSH marker file; `grep -c FAKE fixtures/mcp_contract.golden` → **0**; no `SYS1_API_KEY`/`OPENCODE_API_KEY`/`X-API-Key`/`env_vars`/`bearer_token_env_var`/`api_key=`/`X-API-Key`; JSON parse failure yields `error: "malformed"` (no raw bytes).
- Filters: `--running` count 13 (blend1, bridge, deckcraft, gen1, gridcraft, loop, open-design, open-design-daemon, pdfcraft, sdm1, sem1, sys1, wordcraft), `--review` count 3 (computer-use, loop, node_repl), `--idle` count 3 (railway, tinyfish, wwjd); exit 1 each (review queue exists); counts remain whole-capture (Servers 18). Exit matrix: `--review --running` → 4; `mcp uninstall loop` → 4 (no actions in N2); missing `--fixtures` dir → 5; `--bogus` → 4; `startup --idle` → 4; `--review`/`--idle` unknown filter refused (never match-all).

**Live run on this Mac (read-only, TempDir `--store`)**
- Store: `/Users/alejandrodelvillar/.hermes/profiles/builder/cache/scratch/n2-verify.DM2Edr`; `./build/curfew mcp --json --store "$STORE" > /tmp/n2-verify-live.json` → exit **1**; capture note `capture: 30 ms` (wall `time` 41 ms; one `/bin/ps` + `/bin/launchctl list` snapshot, bounded; configs read with `read_regular_bounded` 2 MiB cap); `Errors: []`; `ls -A "$STORE" | wc -l` → **0** (nothing written).
- `CapturedAt` 1798051589, `Hostname` `Alejandros-MacBook-Air.local`, `Version` `2.0.0-mcp-n2`.
- Live `Counts`: Running **18**, RunningServers **13**, Servers **20**, Harnesses **9**, ConfigEntries **15**, Shared **5**, Review **1**, Idle **6**, AppManaged **2**, InUse **11**, ConfiguredIdle **4**, RemoteIdle **2**, Disabled **1**, Orphaned **0**, Broken **0**.
- Time-shift vs plan's 15 (explained, not padded): at verification time Hermes gateway spawns **5** children (pdfcraft 87750, wordcraft 87751, sys1 87752, deckcraft 87754, gridcraft 87755) instead of 3, so DSH **10** + Hermes **5** + launchd/app **2** = **17** harness/owner-attributed processes, plus 1 running `wwjd` (pid 42099, matched by exact config command `node …/what-would-jev-do/server.mjs`, chips `hermes(Config)`, `omp(Config)`) → **18** running. Shared is **5** (pdfcraft, wordcraft, sys1, deckcraft, gridcraft) because Hermes now also runs deckcraft/gridcraft; plan's 3 was measured before those Hermes children existed.
- Live config entries **15**: Hermes **6** (pdfcraft/wwjd/sys1/wordcraft/deckcraft/gridcraft, all enabled), Codex **3** (`node_repl` Configured idle, `computer-use` Disabled enabled=false, `tinyfish` Remote idle host `agent.tinyfish.ai`), OpenCode **1** (`railway` Configured idle), Claude **1** (`tinyfish` Remote idle — `~/.claude.json` now has a top-level `mcpServers` entry; plan's 0 was measured earlier), omp **1** (`wwjd`, `~/.omp/agent/mcp.json`), ZCode **3** (`memory`/`cloudflare` Configured idle, `openship` Remote idle host `app.openship.io`), DSH **read-only/manual** (discovered config is `~/.dsh/profiles/*/package.json` plugin manifests + `cordis.yml`, no safely parseable MCP server config; no DSH config bytes read; attribution from observed parent).
- Live named facts: `bridge` App-managed/launchd owner `launchd` label `dev.dsh.bridge`; `open-design` App-managed/launchd owner `app-managed` label `application.io.open-design.desktop.428227193.428227349`; `pdfcraft`/`wordcraft`/`sys1` shared with both `dsh` and `hermes` chips; review queue = `computer-use` Disabled (`mcp.disabled`) (no Broken/Orphaned on this host at verification time); `tinyfish` merged one row with `claude(Config)` and `codex(Config)`.
- Secret-redaction live: counts in `/tmp/n2-verify-live.json` for `FAKE`, `OPENCODE_API_KEY`, `SYS1_API_KEY`, `X-API-Key`, `bearer_token`, `env_vars`, `api_key=`, `Authorization` → **0 each**; `URL` fields are bare hosts (no scheme/path/query).
- No config modified: `stat -f '%m %N'` on `~/.hermes/config.yaml`, `~/.codex/config.toml`, `~/.config/opencode/opencode.json`, `~/.claude.json`, `~/.omp/agent/mcp.json`, `~/.zcode/cli/config.json` before/after all runs → `diff` empty; no launchctl/ps signal or write from mcp paths.

**Clarifications / notes for Steward (no plan scope/criteria rewritten)**
- `Orphaned` requires **no observed harness parent** in addition to no harness config reference and no launchd/app owner. Without that, observed-only DSH servers (DSH config is unparseable) would be `Orphaned` and the explicit `In use (… or observed parent)` rule unreachable; fixture orphan `loop` has no parent/config/owner. Documented in the status-precedence note and tests.
- Live Claude/omp/ZCode entries differ from the plan's measured "Claude 0 / omp none / ZCode none"; this is a host time-shift, reported exactly above. The deterministic fixture still encodes the plan gate numbers (Hermes 6 / Codex 3 / OpenCode 1 / Claude 0 / omp 0 / ZCode 0 / DSH read-only).
- Noise exclusion is token-based: shell wrappers (`bash -c …`), Curfew's own `mcp` verb, browser `webmcp` flags, crashpad annotations and unrelated `mcp` strings are never matched (fixture rows prove it).
- Exit codes for `curfew mcp`: 0 clean, 1 review items or collector errors, 2 no filter matches, 4 invalid flags / no actions in N2 (`uninstall`/`restore` not implemented), 5 fixture dir missing. `--idle` is MCP-only (startup rejects it → 4).
- New KIs appended: KI-75 (`startup_redact_arg` masks `--author` via `auth` substring), KI-76 (positional config-target matching can miss wrapper-spawned servers). `.secretscan-ignore` lists the five synthetic fixture files (fake-only values; commit message notes it). Remaining: N3 (MCP uninstall/restore), N4 (Startup+MCP UI), N5 (docs/reviewer/package).
