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
- **Status — first match wins:** `Broken` (config command/script path missing) → `Orphaned` (running MCP process, no harness config reference, no launchd/app owner) → `Disabled` (`enabled=false`, not running) → `Remote idle` (URL entry, no local process; never probed) → `App-managed/launchd` (launchd job/app-owned MCP, no harness config) → `In use` (running and referenced by harness config or observed parent) → `Configured idle` (enabled config, no process; stdio may start on demand — **not called unused**). "Not started since boot" is an observation, not a verdict. Review queue = Disabled/Orphaned/Broken; any entry can be explicitly uninstalled.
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
- [ ] S4 MCP inventory: 15 running servers grouped/attributed DSH 10, Hermes 3, launchd/app 2; shared pdfcraft/wordcraft/sys1 show both; Hermes 6/Codex 3 (computer-use disabled, tinyfish remote host-only)/OpenCode 1/Claude 0; DSH read-only if no safe adapter; redaction asserted; no network.
- [ ] S5 MCP status precedence: In use, Configured idle (not called unused), Disabled, Orphaned (running, no config, no launchd/app owner), Broken (missing path), Remote idle, App-managed/launchd; fixtures; no fabricated "unused".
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
- **MCP attribution edges:** two harnesses each spawn a same-named server → two pids; uninstall from one harness leaves the other; same canonical command groups rows; same name/different command stays separate; orphan requires no config **and** no launchd/app owner.
- **Model fit:** Jev matched 6/6 + 6/6 on simple rule-derived samples and still returns 0.51 on a safe MCP uninstall; rules remain authoritative; no model heads in v1; optional shadow only with labelled data.
- **Mockup provenance:** Startup/MCP captures are sample fixture UI; real facts (labels/counts/legacy not running) are in Context; some rows are illustrative; tall 1280×1000/1250 captures are full-page review controls.
