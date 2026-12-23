# Curfew

Curfew is a macOS (arm64, macOS 14+) observatory and limited cleaner for what coding-agent
sessions leave behind: orphan/leftover processes, listening ports and launchd jobs, disk
residue (caches, build artifacts, worktrees, session stores), installed apps with their
last-used date and residue, **startup items (launch agents, daemons, login items)**, **MCP
servers together with which harnesses use them**, and a rolling witness ledger of agent
session activity.

It has a native window app (`Curfew.app`, **9 views**: Overview, Processes, Ports, Disk,
Sessions, Startup, MCP, Apps, Sweep) and a CLI (`curfew`) with JSON output and stable exit
codes. Every verdict, eligibility, attribution, source and warning comes from code rules;
nothing is guessed, nothing is sent over the network, no model is called, and no action runs
without an explicit preview and confirmation. `~/.hermes/**` runtime and cache are protected
and never counted or swept. Curfew never runs as root.

Queued, **not built**: the Memory view (10th nav item, inserted 3rd), restart app/service and
the on-demand AI-alternatives advisor — all owned by
`docs/plans/2026-12-23-memory-relief.md`.

See `TECHNICAL-DOCUMENTATION.md` for the design, `docs/features/agent-residue.md` and
`docs/features/startup-mcp.md` for the feature pages,
`docs/plans/2026-12-22-curfew-rewrite.md` and
`docs/plans/2026-12-23-startup-mcp-visibility.md` for the plans and recorded evidence, and
`docs/known-issues.md` for open defects and limitations.

## Requirements

- macOS arm64, macOS 14 or later.
- **Blood 0.0.19** (`~/.blood/bin/blood`; verified `blood 0.0.19 (#54f5e63e, store vintage
  #c0ae8ad1)`). No other compiler, no third-party C; system tools (`/bin/ps`,
  `/usr/sbin/lsof`, `/bin/launchctl`, `/usr/bin/plutil`, `/usr/bin/mdls`, `/usr/bin/git`,
  `/usr/bin/du`) are used by absolute path.
- No root, no network at build or run time. Store packages (`ui`, `ui.app`, `ui.tokens`,
  `verify`) are pinned in `package.lock`.

## Build, test, run

```sh
BLOOD="$HOME/.blood/bin/blood"

# check + tests (189 tests at b1dbb22)
"$BLOOD" check
"$BLOOD" test
"$BLOOD" test -k property --seeds 0:64   # seeded property tests (path safety, totals, plan/journ)
"$BLOOD" test -k lifecycle                # pkg/verify sweep lifecycle model

# CLI binary
"$BLOOD" build curfew.main -o build/curfew
./build/curfew scan
./build/curfew scan --json > build/scan.json
./build/curfew --help

# app binary (window)
"$BLOOD" build curfew.app.main -o build/curfew-ui
```

Package, sign and install the app (ad-hoc signed, no root, no notarization):

```sh
sh scripts/package-app.sh --install     # builds build/Curfew.app and installs ~/Applications/Curfew.app
open -n ~/Applications/Curfew.app
```

`scripts/package-app.sh` builds the app entry, assembles the bundle (binary, `Curfew.icns`,
`Info.plist`), runs `codesign --force --deep --sign -` and verifies it, then copies to
`~/Applications/Curfew.app`. It **refuses** (exit 73) to replace the legacy v1 menubar app
(`dev.curfew.menubar`) or any non-`dev.curfew.app` bundle without `--force`; an existing v2
bundle is moved aside to `build/Curfew-prev.app` instead of deleted. The earlier v1 app on
this machine was backed up (moved, not deleted) to
`~/Applications/Curfew-legacy-0.2.1.app` and the v2 bundle occupies
`~/Applications/Curfew.app` (KI-1). Options: `--out DIR`, `--no-build`, `--force`.
`scripts/make-icon.py` regenerates `scripts/Curfew.icns`.

## CLI quick reference

```
curfew scan [--json] [--fixtures DIR] [--fresh] [--store DIR]
curfew why [name] [--pid N]... [--port N]... [--file PATH]... [--app NAME]... [--exact]
           [--short|--tree|--warnings] [--json] [--fixtures DIR] [--store DIR]
curfew apps [--json] [--fixtures DIR] [--fresh] [--store DIR]
curfew startup [--json] [--user|--system|--login|--review|--running] [--fixtures DIR] [--store DIR]
curfew startup disable|enable|quarantine <label> [--dry-run|--yes] [--json] [--store DIR]
curfew startup login-remove <name> [--dry-run|--yes] [--json] [--store DIR]
curfew startup restore <journal-id|qid> [--dry-run|--yes] [--json] [--store DIR]
curfew mcp [--json] [--running|--review|--idle] [--fixtures DIR] [--store DIR]
curfew mcp uninstall <server> [--from harness]... [--all] [--stop] [--quarantine-install]
                            [--dry-run|--yes] [--json] [--store DIR]
curfew mcp restore <qid|mcp:uninstall:<qid>> [--dry-run|--yes] [--json] [--store DIR]
curfew all [--listening] [--source launchd|shell|ssh|cron|supervisor|init|unknown]...
           [--since 1h|30m|2d|EPOCH] [--parent PID]... [--warnings]
           [--summary] [--short|--tree] [--json] [--fixtures DIR] [--store DIR]
curfew sweep [--dry-run|--yes] [--json] [--fixtures DIR] [--id ID]... [--app NAME]... [--store DIR]
curfew restore <id> [--json] [--store DIR]
curfew witness [--interval SECS] [--once] [--json] [--store DIR]
```

- `scan` — read-only scan (processes, ports, launchd, disk, worktrees, sessions, apps,
  witness). `--fresh` forces a full disk walk (otherwise a root unchanged in its own mtime
  inside a 120 s TTL is reused from `~/Library/Application Support/Curfew/scan-cache.json`,
  KI-13). Exit 0 complete, 1 incomplete, 4 usage, 5 fixture corpus unreadable.
- `why` — "why does this exist?": ancestry chain, source, launchd metadata, warnings, file
  holders. `--file PATH` lists **every** holder (`Holders`: pid, process, command, source,
  verdict) and is never ambiguous — the report describes the first holder and the exit code
  is that holder's normal rules (0/1/3/6). `--app NAME` matches case-insensitively and skips
  `.appex` extension helpers unless the target names one. Exit precedence 5 > 4 > 2 > 3 > 1 > 6 > 0 (KI-40).
- `apps` — installed apps: name, bundle id, version, last-used label (null → `Never`), bundle
  /residue/total bytes, state and running/protected flags; `--json` =
  `{Apps, Count, Total, BundleBytes, ResidueBytes, Errors, Notes}`. Runs the same scan as
  `curfew scan` (bytes come from the disk walk). Exit 0 complete, 1 incomplete, 4 usage.
- `startup` — read-only startup inventory: user LaunchAgents, `/Library/LaunchAgents`,
  `/Library/LaunchDaemons`, System Events login items, unregistered loaded labels; Apple
  `/System` jobs counted and hidden. Filters `--user|--system|--login|--review|--running`.
  `--json` = `StartupDoc` (`fixtures/startup_contract.golden`). Exit 0 clean, 1 review items
  or collector errors, 2 no matches, 4 usage/unknown filter, 5 fixture dir missing.
- `startup disable|enable|quarantine <label>` / `login-remove <name>` / `restore <id>` —
  **dry-run by default**: prints the exact plan (commands, warnings, notes, reversibility) and
  writes nothing; `--yes` applies under the journal (intent → act → verify → outcome). User
  agents only; Apple/Hermes/Curfew self/ancestor, `/Library` (`Admin required`), unregistered
  labels and symlink escapes refuse before any command runs. Exit 0 dry-run/ok, 1 failed,
  2 not-found, 3 Apple-event/permission denied, 4 refusal/conflict/invalid, 5 journal
  unreadable, 6 unregistered (inspect only).
- `mcp` — read-only MCP server inventory with harness attribution (configured + observed
  parent), config entries per harness, review queue, install source; `--json` = `McpDoc`
  (`fixtures/mcp_contract.golden`). Filters `--running|--review|--idle`. `Configured idle` is
  never called unused. Exit 0 clean, 1 review items or collector errors, 2 no matches,
  4 usage/unknown filter, 5 fixture dir missing.
- `mcp uninstall <server> [--from harness]... [--all] [--stop] [--quarantine-install]` —
  **dry-run by default**; the preview names the selected config entries, backup paths (0600
  in a 0700 quarantine dir), the pids that will get SIGTERM (identity re-checked, no SIGKILL,
  no harness restart), the shared-harness warning and the install-dir opt-in. `--yes` applies:
  whole-file config backup → guarded entry removal (Hermes YAML, Codex TOML, OpenCode/Claude/
  omp/ZCode JSON) → re-parse + validate → SIGTERM → ≤5 s wait → journal outcome. A shared
  server with no selector refuses `refused:select-harness` (exit 4). `mcp restore <qid>`
  verifies each config hash before writing and is a no-op the second time. Exit 0
  preview/applied/verified/already-restored, 1 partial/failed, 2 not-found, 3 permission,
  4 other refusal/conflict, 5 journal/quarantine IO.
- `all` — filter/group all processes by source, warnings, age, parent, listening; `--summary`,
  `--tree`, `--short`, `--json`. Exit precedence 5 > 4 > 2 > 3 > 1 > 6 > 0.
- `sweep` — dry-run by default (prints the plan, writes nothing). `--yes` applies with
  journal-before-act: reap guard-approved orphans (identity re-checked at signal time),
  reclaim Clear-now/Regenerable items, quarantine explicit `--id` Review items, uninstall
  explicit `--app` (bundle + certain residue → quarantine). Exit 0 ok, 1 failed/incomplete,
  4 refusal/invalid, 5 journal unreadable.
- `restore <id>` — returns every path of a quarantine entry; second restore is a no-op;
  occupied destination is a conflict. Exit 2 not found, 4 conflict/refused, 5 unreadable
  journal.
- `witness` — read-only rolling ancestry sampler, one sample per tick (default 15 s),
  JSONL under `~/Library/Application Support/Curfew/v2/witness/`. `--once` one tick;
  `--json` requires `--once`.

`--fixtures DIR` runs against a fixture corpus for tests/goldens. `--store DIR` overrides the
store root (journal/quarantine/witness) for tests/QA (KI-27); on `scan`/`why`/`all`/`apps` it
also points the witness ledger at `<DIR>/witness` (what `curfew witness --store DIR` writes)
and the rescan cache at `<DIR>/scan-cache.json`, so a QA TempDir never touches the real store
(KI-47). `--env` is intentionally not
supported. `why`/`all`/`witness` reject mutation flags; `scan`/`sweep` reject query flags
(exit 4).

## $HOME store

- `~/Library/Application Support/Curfew/v2/journal.jsonl` — append-only intent/outcome log
  (paths/pids only, never file contents). Startup and MCP actions journal here too
  (`startup:<verb>:<target>`, `mcp:uninstall:<qid>`, `mcp:restore:<qid>`).
- `~/Library/Application Support/Curfew/v2/quarantine/<date>/<qid>/` — moved payload +
  `manifest.json` (+ `restored` marker after restore).
- `~/Library/Application Support/Curfew/v2/mcp-quarantine/<date>/<qid>/` — MCP config backups
  (whole files, 0600, in 0700 dirs) + optional moved install dir + `mcp.json` + `restored`
  marker. Deliberately separate from the sweep `quarantine/` tree so `curfew restore <qid>`
  cannot touch an MCP entry.
- `~/Library/Application Support/Curfew/v2/witness/` — `YYYYMMDD.jsonl` samples and
  `ledger.json` (7-day rolling retention, 8 MiB/day cap).
- `~/Library/Application Support/Curfew/scan-cache.json` — rescan cache written after a
  complete scan.

## Repository layout

```
workspace.blood, package.lock
packages/curfew.model    pure rules: source taxonomy, why-chain, process/port/disk/app
                         verdicts, warnings, totals, why/all documents, sanitizer,
                         startup (verdict precedence, fields), mcp (status precedence,
                         attribution), palette (9-item nav)
packages/curfew.scan     read-only collectors: ps/lsof/launchctl/plutil/mdls/git/du, bulk
                         getattrlistbulk walker, rescan cache, apps, sessions, worktrees,
                         witness bridge, light why/all collector, startup (plists/launchctl/
                         login items), mcp (processes/ancestry/config readers), mcp_edit
                         (YAML/TOML/JSON entry adapters)
packages/curfew.exec     plan, journal, fsops, reap, quarantine, apply/restore, driver,
                         startup_actions (disable/enable/quarantine/login-remove/restore),
                         mcp_actions (uninstall/restore, config quarantine, SIGTERM stop)
packages/curfew.witness  rolling ancestry sampler + ledger (pure ledger)
packages/curfew.cli      CLI verbs, JSON contract, sanitized renderers
packages/curfew.app      pkg/ui window, 9 views, inspectors, Startup/MCP modals, QA overrides
tests/                   22 *.blood files, 189 tests (rules, disk, apps, collector, exec,
                         mcp, mcp_exec, startup, startup_exec, startup_mcp_view, palette,
                         action_golden, property, lifecycle, why, all, sanitize, witness,
                         golden) + cli_failure_e2e.py
fixtures/                corpora + golden JSON contracts (scan, why, all, apps, startup,
                         mcp, action docs)
scripts/                 package-app.sh, Info.plist, Curfew.icns, make-icon.py
docs/                    plans/ (plan, spec, model-fit, startup-mcp, memory-relief, mockups),
                         features/, known-issues.md
spike/                   M0 probes (reference only)
```

## Safety model (summary)

- **Preview is the contract.** Every action (sweep, app uninstall, restore, startup
  disable/enable/quarantine/login-remove/restore, MCP uninstall/restore) prints the exact plan
  first and acts only on that plan after explicit confirmation; the CLI is dry-run by default
  (`--yes` applies) and the app opens a modal whose confirm button applies only the previewed
  doc. A changed selection invalidates the preview.
- **Journal before act.** `intent` is appended before anything moves, `outcome` + `verified`
  after; an unreadable journal stops the action (`journal-unreadable`).
- **Nothing is deleted.** Files are moved to a dated quarantine with a manifest and are
  restorable; an occupied restore destination is a conflict, never an overwrite.
- **No root, no auto, no network, no model.** `/Library` jobs and Apple jobs are inspect only;
  `~/.hermes` runtime/cache and the Curfew store are protected; Startup/MCP is rules-only (no
  LLM/embedding/network path exists), so no model output can authorize an action.
- **Secrets never leave.** MCP config readers emit names, command paths, redacted args and URL
  hosts only; backups are 0600 in 0700 dirs and are never printed.

## Docs

- `DESIGN.md` — cool graphite/cobalt design system, night/paper tokens, layout, 9 views
  (incl. Startup and MCP) + modals, states, a11y, capture matrix.
- `FUNCTIONAL-SPECIFICATIONS.md` — install/first run, scan/verdict rules, Startup/MCP rules
  and actions/guards, view behavior, sweep/restore/witness, CLI, states, limits.
- `TECHNICAL-DOCUMENTATION.md` — toolchain, packages, collectors, rules, journal/execution,
  Startup/MCP exec layers, witness, CLI/JSON contract, exit codes, UI/packaging, tests.
- `docs/features/agent-residue.md` — problem, use cases, views, rules, evidence, scope.
- `docs/features/startup-mcp.md` — Startup + MCP guide: what the views show, reading
  verdicts/status, the safe actions and refusals, BTM/login items gap, privacy, limits.
- `docs/plans/2026-12-22-curfew-rewrite-spec.md` — product/architecture/UI specification.
- `docs/plans/2026-12-22-curfew-rewrite.md` — plan with per-milestone Evidence (M0–M5b2a).
- `docs/plans/2026-12-23-startup-mcp-visibility.md` — Startup/MCP plan with Evidence
  (N0–N4, N5a) and the recorded model-fit review.
- `docs/plans/2026-12-23-memory-relief.md` — queued Memory plan (Memory view, restart
  app/service, AI-alternatives advisor; **not built**).
- `docs/known-issues.md` — KI ledger (rows through KI-92; fixed and accepted rows kept).
- `docs/plans/mockups/2026-12-22-curfew-rewrite/` and
  `docs/plans/mockups/2026-12-23-memory-relief/` — approved mockup/tokens/PNGs.

## QA / test-store caveat

The app honours capture/QA environment overrides: `CURFEW_THEME=paper`,
`CURFEW_VIEW=overview|processes|ports|disk|sessions|startup|mcp|apps|sweep`,
`CURFEW_DRILL=<bucket>`, `CURFEW_SIZE=<W>x<H>`, plus `CURFEW_FIXTURES` (fixture corpus +
`fixtures/startup` + `fixtures/mcp`), `CURFEW_STORE` (store root),
`CURFEW_STARTUP_FIXTURES`, `CURFEW_MCP_FIXTURES` and `CURFEW_QA_MCP_HOME` (a seeded TempDir
home so MCP previews never read the host `$HOME`/`/Applications`). The `CURFEW_QA_*`
scripted flags (`SELECT`, `PREVIEW`, `APPLY`, `UNINSTALL`, `UNINSTALL_CONFIRM`, `RESTORE`,
`RESTORE_CONFIRM`, `LIVE_REAP`, `TARGET`, `MODAL` = `startup-disable|startup-enable|
startup-quarantine|startup-login-remove|mcp-uninstall`, `FROM`, `INSTALL_QUARANTINE`,
`STOP`) are honored **only when both `CURFEW_FIXTURES` and `CURFEW_STORE` are set** (KI-31);
they drive the same messages as clicks. Without those variables the app reads the real Mac
and the real store — it does not preselect or apply anything by itself. In fixture mode the
Startup/MCP modals are preview-only: apply is disabled, no `launchctl`, `System Events`,
config write or signal can happen. No real-machine `sweep --yes`, app uninstall, restore,
startup action or MCP uninstall has been run; all mutation evidence is fixtures or a TempDir
`--store` (KI-25, N1/N3 Evidence). The fixture corpus is static after apply (file truth is
in the TempDir). There are no headless UI tests (KI-18): the app is verified by QA-harness
message scripts and vision-read captures (`n4/`, 36 views + 11 modals).

## License

No license file exists in this repository at `b1dbb22`; do not assume MIT or any other
terms. The project is unreleased/personal unless a license is added. Curfew reimplements
concepts from witr (Apache-2.0, no code copied), as recorded in the spec §11.
