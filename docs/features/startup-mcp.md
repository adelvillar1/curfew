# Feature: Startup items and MCP servers

Two views that answer "what starts behind my back?" and "which MCP servers are actually
used, and by whom?" — read-only inventory first, then a small set of guarded, reversible
actions. Rules-only: no model, no network.

## Problem

Two residue classes were invisible in one place:

1. **Startup items.** User LaunchAgents, `/Library` agents and daemons, and login items run
   before you open anything. On the owner's Mac (2026-12-23) there were 34 user LaunchAgents,
   7 `/Library/LaunchAgents`, 11 `/Library/LaunchDaemons` and 8 login items — including a
   **legacy Curfew 0.2.1 autostart** (`com.adelvillar1.curfew-menubar`) whose plist now
   points at the installed v2 app with `--background`, a **restart-head script that no longer
   exists** (`com.dsh.restart-head-once`, missing `/tmp/dsh-restart-head-once.sh`, last exit
   127), a vendor helper whose interpreter path is gone (`com.workbuddy.converter`), five
   empty Google Keystone placeholder plists, and a protected Hermes gateway.
2. **MCP servers.** The same server is often launched by several harnesses (fleet `sys1`,
   `pdfcraft`, `wordcraft`, …) or by launchd/an app, and config entries exist that never
   started. On the owner's Mac 18 MCP-related processes were running (DSH 10, Hermes 5,
   launchd/app 2, wwjd 1) against 15 config entries across six harnesses, with five servers
   shared between harnesses.

## Users and use cases

Primary user: the Mac owner running AI coding agents locally (single uid 501, no root).

- **H** — See every startup item with its trigger, state, runs, last exit, held processes and
  a verdict; find the ones that are orphaned, looping, retired or admin-only.
- **I** — Quarantine a stale user LaunchAgent's plist (restorable), disable one, or remove a
  login item — never touching `/Library`, Apple or Hermes jobs.
- **J** — See which MCP servers are running, which harnesses reference or spawned them
  (config vs observed parent), which entries are idle/disabled/broken, and what a config
  uninstall would back up and stop.
- **K** — Remove an MCP server from the harness configs that reference it (or stop an
  orphan) and restore it from quarantine later, without editing configs by hand and without
  restarting any harness.
- **L** — Read exactly why an item is classified the way it is, in the same place (`Rule`,
  `Notes`, `Why it exists`).

## Screens and views

Nav order is 10 items: Overview, Processes, **Memory**, Ports, Disk, Sessions, **Startup**,
**MCP**, Apps, Sweep (`⌘6` Startup, `⌘7` MCP; Memory is 3rd, `⌘3`). Full visual spec in
`DESIGN.md` §5.

**Startup view.** Header state line (`N startup items need review`) and scope sentence, a
BTM tag (`sfltool BTM unavailable`) with an `Open Login Items settings` button in the
header (visible without scrolling at 1280 and 1024; the full BTM note
`Background Items list unavailable: sfltool dumpbtm hung >20 s and is never invoked. Open
System Settings → General → Login Items for Apple's view.` is in the inspector), four
metric cards (Startup items, Running now, Holding, Need review), 7 filter chips (All /
Login items / User agents / System-wide / Running / Review / Disabled) plus local search,
the inventory table (Item + plist path, Type, Scope, State, Verdict), and a selected-item
inspector (Trigger, Program, Holding, Scope, State, Runs, Last exit, Owner, Rule, why,
notes, action buttons).

**MCP view.** Header state line and scope sentence (`ps ancestry + config readers`,
`N harnesses scanned`), four metric cards (Running servers, Harnesses, Review, Config
entries with a per-harness breakdown), 6 filter chips (All / Running / In use / Review /
Configured idle / Disabled) plus local search, the server table (Server + command, Running,
Used by harness chips with a `cfg` / `obs` / `cfg+obs` source code, Config, Status), a
selected-server inspector (facts, `Which harness uses it`, rule, notes, review-queue block,
`Uninstall MCP…`, `Reveal configs`, `Open in Processes`) and the Review/unused panel.

**Modals.** Both actions open a modal whose body is the exact planner document: title,
item/server facts, refusals with the code and reason and no enabled action, warnings,
notes, reversibility, and (for MCP) numbered human plan steps — never a copy-paste shell
block. The modal body scrolls when the preview is taller than the window, the footer
buttons stay pinned, and a hint line says so (KI-87). The scroll viewport clips at pixel
granularity, so at 1024×768 the fold can slice the top of the next line (KI-93; the
header, hint and footer stay intact). In QA/fixture mode the confirm button
reads `Preview only` and is disabled.

## How to read the verdicts

**Startup verdicts — first match wins:**

| Verdict | Meaning | What you can do |
| --- | --- | --- |
| `Protected` | Apple job, Hermes runtime/gateway, or Curfew itself | Inspect only |
| `Retired app` | plist/label belongs to a retired app or legacy version not used by the current app | Disable / quarantine (user agent) |
| `Restart loop` | last exit ≠ 0 **and** runs ≥ 3 | Disable / quarantine |
| `Orphaned` | program or script target missing (`missing program`) | Quarantine the plist |
| `Admin required` | `/Library` third-party job | Inspect only (no root) |
| `Disabled` | `Disabled` flag or `launchctl print-disabled` | Enable |
| `App-managed` | owned by a current app/vendor | inspect (owner explains) |
| `Normal` | everything else | Disable / quarantine |

A `Retired app` row carries its exact evidence: for the legacy Curfew label,
`legacy 0.2.1 label; this plist now points at the installed Curfew.app with --background; v2
does not use it; not running.` — note **not running**: the item is not claimed to be
consuming resources. `com.dsh.restart-head-once` is **Orphaned** on this host (runs 1, exit
127, missing script); the `Restart loop` branch is proven by a fixture item with runs 14.

**MCP status — first match wins:**

| Status | Meaning |
| --- | --- |
| `Broken` | config command/script path is missing |
| `Orphaned` | running MCP process with no harness config reference, **no observed harness parent**, and no launchd/app owner |
| `Disabled` | config entry `enabled=false`, not running |
| `Remote idle` | URL entry, no local process (never probed) |
| `App-managed/launchd` | launchd job or app-owned MCP without a harness config |
| `In use` | running and referenced by a harness config or observed parent |
| `Configured idle` | enabled config, no process — **not** "unused" |

"Not started since boot" is an observation, never a verdict. The review queue is Disabled /
Orphaned / Broken; Configured idle is listed apart and labelled *not unused* because a stdio
server may start on demand. Any entry can still be explicitly uninstalled.

## Safe actions

Every action is **preview → journal intent → act → verify → outcome**, dry-run by default in
the CLI (`--yes` applies), and needs an explicit confirm in the app. Nothing is deleted: files
are moved into a dated quarantine with a manifest.

**Disable / enable a user LaunchAgent.** Disable runs
`launchctl disable gui/<uid>/<label>` + `launchctl bootout gui/<uid>/<label>` (bootout is
skipped with a note when the job is not loaded); enable runs `launchctl enable` +
`launchctl bootstrap gui/<uid> <plist>`. A failed command rolls back its pair. The preview
warns when a running process will be stopped (`stops running process pid N (M MB RSS)`).

**Quarantine / restore a user LaunchAgent plist.** Bootout, then move the plist to
`<store>/quarantine/<date>/<qid>/payload/0_<name>.plist` with `manifest.json` +
`startup.json` (bytes and POSIX mode preserved). `curfew startup restore <qid>` puts it back
and optionally re-bootstraps; a second restore reports `already-restored`. Same-volume store
only (a cross-volume copy cannot preserve the mode — KI-72).

**Remove a login item.** System Events `delete login item "<name>"` (list → delete → re-list
to verify). Not auto-reversible, and the preview says so. If System Events denies the Apple
Event, nothing is changed and the refusal is `refused:apple-event-denied` (exit 3).

**Uninstall an MCP server.** Pick the harness configs that reference it (or `--all`, or
`--from <harness>`), optionally `--quarantine-install` for a user-local versioned install
dir, or `--stop` for an Orphaned process. The apply order is: whole-file config backup (0600)
into `<store>/mcp-quarantine/<date>/<qid>/configs/…` in a 0700 dir → `mcp.json` meta →
optional install-dir move → per-config entry removal through the format adapter (Hermes
YAML, Codex TOML, OpenCode/Claude/omp/ZCode JSON) with re-parse + validation and rollback of
already-edited files on failure → `/bin/ps` identity check then `SIGTERM` (only SIGTERM, up
to 5 s, **no SIGKILL**) → journal outcome. No harness or gateway is restarted: a new session
picks the change up. `~/.hermes/cache/**` is never traversed.

**Restore an MCP server.** `curfew mcp restore <qid>` (or `mcp:uninstall:<qid>`) verifies
each live config's hash against the recorded post-uninstall hash **before** writing anything
(`refused:config-changed` if it moved), restores bytes and modes, moves the install dir back,
and writes a `restored` marker. A second restore is a no-op. MCP quarantine lives under
`<store>/mcp-quarantine/**`, deliberately separate from the sweep quarantine, so the sweep
`curfew restore <qid>` can never touch an MCP entry.

## What is refused, and why

- **Startup:** uid 0 (`refused:root-not-allowed`), Apple/Hermes/Curfew self
  (`refused:protected-apple` / `protected-hermes` / `protected-curfew-self`), a running pid in
  Curfew's own ancestor chain (`refused:protected-ancestor`), `/Library` third-party jobs
  (`refused:admin-required`), loaded labels with no plist (`refused:unregistered`, exit 6),
  symlinked plists or LaunchAgents dirs and `..` (`refused:path-escape`), unparseable plists,
  label mismatches, invalid labels/login names, wrong kind, and Apple Event denial.
- **MCP:** a shared server with no selector (`refused:select-harness`), an observed-only or
  DSH harness (`refused:config-readonly` — manual removal from
  `~/.dsh/profiles/<profile>/package.json`), a launchd/app-owned server
  (`refused:app-managed`), a project `.mcp.json` or a config outside `$HOME`
  (`refused:unsupported-config`), a symlinked config or install dir (`refused:path-escape`),
  an orphan without `--stop` (`refused:no-config`), an ambiguous server name
  (`refused:ambiguous-server`), a changed config at restore time (`refused:config-changed`),
  and unknown ids/flags.
- **Guards run before any command:** a refusal means nothing was written, no journal line, no
  signal. Exit codes: 0 dry-run/ok, 1 failed/partial, 2 not-found, 3 permission/Apple-event,
  4 refusal/conflict/invalid, 5 journal/quarantine IO, 6 unregistered.

## The BTM / login-items gap

macOS Background Items (SMAppService/BTM) are **not** enumerated: `/usr/bin/sfltool dumpbtm`
hung for more than 20 s on this host, so Curfew never calls it (a test asserts the sources
never name the binary). What you see is launchd plists (`~/Library/LaunchAgents`,
`/Library/LaunchAgents`, `/Library/LaunchDaemons`) + `launchctl` + System Events login items;
Apple `/System` jobs are counted and hidden. For anything registered only through BTM or a
login item whose path System Events does not report (`path not reported`), the Startup view
shows `Background Items list unavailable — open System Settings → General → Login Items` and
a button that opens that pane (`x-apple.systempreferences:com.apple.LoginItems-Settings.extension`).

## Privacy and secrets

- Startup `EnvironmentVariables` are never read or emitted; secret-looking arg values are
  redacted (`…(N bytes redacted)`), inline `osascript -e` payloads are redacted for display.
- MCP config readers emit names, transports, command paths, redacted args, and URL **hosts**
  only — never env values, `env_vars`, API keys, bearer tokens or URL queries. A malformed
  config yields `error: "malformed"` without raw bytes. The fixture corpus carries synthetic
  `FAKE-*` values and all goldens/JSON/journal/render output grep 0 for them.
- Config backups are whole-file copies: they can contain secrets, are written 0600 inside
  0700 directories, and are never printed or serialized into a document or the journal.
- No network, no root, no telemetry.

## Host-conditional counts and time-shift

Counts are measurements, not constants. Startup (this Mac, 2026-12-23): 34 user agents (32
plists + 2 strays), 7 `/Library/LaunchAgents`, 11 `/Library/LaunchDaemons`, 8 login items,
19 unregistered loaded labels, 912 Apple hidden. MCP: the deterministic fixture golden pins
the approved gate set (15 running: DSH 10 / Hermes 3 / launchd-app 2, 3 shared; config
entries Hermes 6 / Codex 3 / OpenCode 1 / Claude 0); the live re-measure later the same day
reported 18 running (DSH 10 / Hermes 5 / launchd-app 2 / wwjd 1), 5 shared, and 15 config
entries (Hermes 6 / Codex 3 / OpenCode 1 / Claude 1 / omp 1 / ZCode 3), because harnesses had
spawned more children and configs existed. The fixture counts are the contract for the tests;
the live run reports reality and explains the drift.

## Model fit

Startup/MCP v1 is **rules-only**. No Jev, GLiDE, GLiNER, embedding or LLM call is made for
inventory, verdicts, statuses, filters, harness attribution, uninstall, restore or safety
guards, and there is no runtime network path. The plan's `wwjd` review atomised the work into
12 atoms and measured 6/6 + 6/6 agreement between model heads and the code rules — and still
0.51 ("confirm") on a guard-approved, reversible MCP uninstall, which is the evidence that a
model head must never gate or authorize an action. The optional on-demand AI-alternatives
advisor belongs to the Memory feature (`docs/plans/2026-12-23-memory-relief.md`,
`docs/features/memory-restart-advisor.md`); it is advisory only and is never called by
Startup/MCP inventory, verdicts or actions.

## Evidence and verification

Recorded with real output in `docs/plans/2026-12-23-startup-mcp-visibility.md` (Evidence N0–N4,
N5a) and the KI ledger `docs/known-issues.md`.

- **Tests:** `blood check` → `ok: check`; `blood test` → **190 passed, 0 failed** at `dafdbcd`
  (Startup/MCP contributed startup, startup_exec, mcp, mcp_exec, startup_mcp_view, palette and
  action_golden tests; N5b added the `(s)`-placeholder source guard over
  `packages/curfew.app`). Every mutation path is exercised with an injected runner
  (`SimStartupTools`, `SimMcpTools`) in a TempDir — no real launchctl, System Events, config
  write or signal, and `sfltool` is never invoked (asserted by a source test).
- **Goldens:** `fixtures/startup_contract.golden` (41 fixture items), `fixtures/mcp_contract.golden`
  (15 running / DSH 10 / Hermes 3 / launchd-app 2; 0 secrets), and five action-doc goldens
  `fixtures/{startup,mcp}_action_*.golden` (disable preview, refusal, MCP uninstall preview,
  MCP refusal, MCP restore preview) with scratch paths, qid, date and FNV hashes normalized.
- **Live read-only runs:** `curfew startup --json --store <TempDir>` (34/7/11/8 + 912 Apple
  hidden; legacy Curfew not running; `restart-head-once` Orphaned; store left empty) and
  `curfew mcp --json --store <TempDir>` (18 running / 15 entries; 0 secret greps; config
  mtimes unchanged). Live **dry-run previews** for `startup disable|quarantine|enable|
  login-remove|restore` and `mcp uninstall --from hermes|--all|--stop` / `mcp restore` were run
  and refused/mapped to the expected exit codes (0/2/4); no real startup item, login item,
  config or process was changed.
- **UI captures** (vision-read, outside the repo under
  `~/.hermes/profiles/builder/cache/scratch/n4/`): 9 views × night/paper × 1280×880/1024×768
  = 36 view captures, plus 11 modal captures (Startup disable night/paper 1280, Startup
  refused night 1280+1024, MCP uninstall night/paper 1280+1024, MCP refused night 1280+1024).
  The N5a pass re-read the affected cells: MCP modal footer visible with margin and a scroll
  hint at both sizes, Startup refused header reading
  `agent user · ai.hermes.gateway · pid 87719 · 20 MB` with the refused note in full, Disk
  rule/subtitle single-line, treemap tile reading `2.8 GB · Needs review`.
- **Key commits:** `87c3077` (moved `restart-head-once` measurement correction), `061c576`
  + `d4475dd` (N1 startup actions + CLI), `792dc0d` (N2 MCP collector/adapters/golden),
  `7e9b627` + `6c0f8cf` (N3 MCP uninstall/restore + tests), `a95c16b` / `0ef5342` / `f386e33`
  (N4 data layer, views, polish), `f14f021` (N4 Evidence + KI-85..88), `5ef9e3c` + `bec3801`
  (N5a modal fit, plural copy, Disk widths), `b1dbb22` (N5a action-doc goldens), plus the
  N5a docs commits.

## Scope and non-goals

**In scope:** read-only Startup and MCP inventory; rule verdicts/statuses with evidence;
user-LaunchAgent disable/enable/quarantine/restore; login-item removal; MCP config-entry
uninstall with backup/restore, optional SIGTERM stop of the selected harness's pids, optional
user-local install-dir quarantine; CLI inventory + dry-run previews + `--json` + exit codes;
the two views and their modals; captured, vision-read evidence.

**Non-goals / out of scope:** root or `/Library` mutation; Apple system jobs; BTM enumeration
(`sfltool` never invoked); restarting a harness, gateway or app; editing DSH/unknown/project
MCP configs (read-only with manual instructions); deleting anything (quarantine only);
network probing of remote MCP URLs; LLM/model calls; the Memory view, restart app/service and
AI-alternatives advisor (separate feature, `docs/features/memory-restart-advisor.md`).

## Links

- Plan + Evidence: `docs/plans/2026-12-23-startup-mcp-visibility.md`
- Memory plan + Evidence: `docs/plans/2026-12-23-memory-relief.md`
- Memory/restart/advisor feature page: `docs/features/memory-restart-advisor.md`
- Rules/behavior spec: `FUNCTIONAL-SPECIFICATIONS.md` §4.6, §4.7, §5, §8
- Technical reference: `TECHNICAL-DOCUMENTATION.md` §4.1, §4.2, §5.1, §5.2, §7, §8.2
- Design: `DESIGN.md` §5 (Startup, MCP), §6, §10, §11
- Known issues: `docs/known-issues.md` (KI-68..KI-92)
- Other feature page: `docs/features/agent-residue.md`
- Quick start: `README.md`

## Known limits (pointers to the KI ledger)

KI-68 mockup sample facts are stale (host truth recorded); KI-69 live orphan
`com.workbuddy.converter`; KI-70 `so.stencil.tern.remote` has no gui-domain print (`Runs`
null); KI-71 empty Keystone placeholders are Orphaned; KI-72 cross-volume quarantine copy
loses the mode; KI-73 no journal-intent replay; KI-74 quarantine metadata files not 0600;
KI-75 `startup_redact_arg` over-redacts `--author`; KI-76 positional config-target matching
can miss wrapper-spawned servers; KI-77 unreachable `refused:not-orphaned` branch; KI-78
`Commands` mixes commands and descriptions (rendered as numbered steps); KI-79 MCP restore
not resumable if the marker write fails; KI-80 textual JSON/TOML adapters; KI-81 canonical
`$HOME` config paths only; KI-82 no crash replay for a half-applied multi-config uninstall;
KI-83 first qualifying install-dir version wins; KI-84 no `--no-stop`; KI-85/86/87/88 fixed
in N5a (KI-85 and KI-87 amended in N5b: remaining app `(s)` placeholders removed and
source-guarded; the modal footer is pinned but at 1024 the scroll fold can slice the next
line); KI-89 narrow treemap tiles drop the size; KI-90 modal scroll resets on re-plan;
KI-91 `--help` prints the whole usage block on stderr; KI-92 action goldens normalize backup
`Bytes`; KI-93 modal scroll fold can slice the next line at 1024 (footer pinned); KI-94 `(s)`
placeholders remain in `curfew.exec`/`curfew.model` note strings and CLI summaries.
