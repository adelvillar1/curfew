# Curfew

Curfew is a macOS (arm64, macOS 14+) observatory and limited cleaner for what coding-agent
sessions leave behind: orphan/leftover processes, listening ports and launchd jobs, disk
residue (caches, build artifacts, worktrees, session stores), installed apps with their
last-used date and residue, and a rolling witness ledger of agent session activity.

It has a native window app (`Curfew.app`, seven views) and a CLI (`curfew`) with JSON
output and stable exit codes. Every verdict, eligibility, attribution, source and warning
comes from code rules; nothing is guessed, nothing is sent over the network, and no action
runs without an explicit preview and confirmation. `~/.hermes/**` is protected and never
counted or swept. Curfew never runs as root.

See `TECHNICAL-DOCUMENTATION.md` for the design, `docs/features/agent-residue.md` for the
feature page, `docs/plans/2026-12-22-curfew-rewrite.md` for the plan and recorded
evidence, and `docs/known-issues.md` for open defects and limitations.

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

# check + tests (101 tests at 5b98265)
"$BLOOD" check
"$BLOOD" test
"$BLOOD" test -k property --seeds 0:64   # seeded property tests (path safety, totals, plan/journ)
"$BLOOD" test -k lifecycle                # pkg/verify sweep lifecycle model

# CLI binary
"$BLOOD" build curfew.main -o build/curfew
./build/curfew scan
./build/curfew scan --json > build/scan.json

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
  (paths/pids only, never file contents).
- `~/Library/Application Support/Curfew/v2/quarantine/<date>/<qid>/` — moved payload +
  `manifest.json` (+ `restored` marker after restore).
- `~/Library/Application Support/Curfew/v2/witness/` — `YYYYMMDD.jsonl` samples and
  `ledger.json` (7-day rolling retention, 8 MiB/day cap).
- `~/Library/Application Support/Curfew/scan-cache.json` — rescan cache written after a
  complete scan.

## Repository layout

```
workspace.blood, package.lock
packages/curfew.model    pure rules: source taxonomy, why-chain, process/port/disk/app
                         verdicts, warnings, totals, why/all documents, sanitizer
packages/curfew.scan     read-only collectors: ps/lsof/launchctl/plutil/mdls/git/du, bulk
                         getattrlistbulk walker, rescan cache, apps, sessions, worktrees,
                         witness bridge, light why/all collector
packages/curfew.exec     plan, journal, fsops, reap, quarantine, apply/restore, driver
packages/curfew.witness  rolling ancestry sampler + ledger (pure ledger)
packages/curfew.cli      CLI verbs, JSON contract, sanitized renderers
packages/curfew.app      pkg/ui window, 7 views, inspectors, QA overrides
tests/                   101 tests (rules, disk, apps, collector, exec, property, lifecycle,
                         why, all, sanitize, witness, golden)
fixtures/                corpora + golden JSON contracts
scripts/                 package-app.sh, Info.plist, Curfew.icns, make-icon.py
docs/                    plans/ (plan, spec, model-fit, mockups), features/, known-issues.md
spike/                   M0 probes (reference only)
```

## Docs

- `DESIGN.md` — cool graphite/cobalt design system, night/paper tokens, layout, views, states, a11y.
- `FUNCTIONAL-SPECIFICATIONS.md` — install/first run, scan/verdict rules, view behavior, sweep/restore/witness, CLI, states, limits.
- `TECHNICAL-DOCUMENTATION.md` — toolchain, packages, collectors, rules, journal/execution,
  witness, CLI/JSON contract, exit codes, UI/packaging, tests and boundaries.
- `docs/features/agent-residue.md` — problem, use cases, views, rules, evidence, scope.
- `docs/plans/2026-12-22-curfew-rewrite-spec.md` — product/architecture/UI specification.
- `docs/plans/2026-12-22-curfew-rewrite.md` — plan with per-milestone Evidence.
- `docs/known-issues.md` — KI ledger (KI-1..KI-56).
- `docs/plans/mockups/2026-12-22-curfew-rewrite/` — approved mockup/tokens/PNGs.

## QA / test-store caveat

The app honours capture/QA environment overrides: `CURFEW_THEME=paper`,
`CURFEW_VIEW=processes|ports|disk|sessions|apps|sweep`, `CURFEW_DRILL=<bucket>`,
`CURFEW_SIZE=<W>x<H>`, plus `CURFEW_FIXTURES` (fixture corpus) and `CURFEW_STORE` (store
root). The `CURFEW_QA_*` scripted flags (`SELECT`, `PREVIEW`, `APPLY`, `UNINSTALL`,
`UNINSTALL_CONFIRM`, `RESTORE`, `RESTORE_CONFIRM`, `LIVE_REAP`) are honored **only when both
`CURFEW_FIXTURES` and `CURFEW_STORE` are set** (KI-31); they drive the same messages as
clicks. Without those variables the app reads the real Mac and the real store — it does
not preselect or apply anything by itself. No real-machine `sweep --yes`/uninstall/restore
has been run; all mutation evidence is fixtures or a TempDir `--store` (KI-25). The fixture
corpus is static after apply (file truth is in the TempDir). There are no headless UI tests
(KI-18).

## License

No license file exists in this repository at `5b98265`; do not assume MIT or any other
terms. The project is unreleased/personal unless a license is added. Curfew reimplements
concepts from witr (Apache-2.0, no code copied), as recorded in the spec §11.
