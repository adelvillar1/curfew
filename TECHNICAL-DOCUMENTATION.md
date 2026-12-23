# Curfew v2 — Technical Documentation

Curfew v2 is a macOS user-level "agent residue" observatory and limited cleaner written in
[Blood](https://github.com/anomalyco/blood) 0.0.19. It scans processes, listening ports,
launchd jobs, disk residue, project worktrees, agent session stores, a rolling witness
ledger and installed apps; shows verdicts whose rules live entirely in code; and can
sweep (reap / reclaim / quarantine / uninstall) or restore what was quarantined, under an
append-only journal.

Nothing in this document is projected behaviour: every statement is read from the tree at
`5b98265` or from the Evidence recorded in `docs/plans/2026-12-22-curfew-rewrite.md`. Where
a number is host-dependent (timings, permission-denied counts) it is labelled as measured
on the owner's Mac.

Related documents: `docs/plans/2026-12-22-curfew-rewrite-spec.md` (product/rules/data
model/architecture/UI spec), `docs/plans/2026-12-22-curfew-rewrite-model-fit.md`
(model-fit, rules-are-authority decision), `docs/plans/2026-12-22-curfew-rewrite.md`
(plan + Evidence), `docs/features/agent-residue.md` (feature page),
`DESIGN.md` (visual/UX system), `FUNCTIONAL-SPECIFICATIONS.md` (behavior),
`docs/known-issues.md` (KI ledger), `README.md` (quick start).

## 1. Toolchain and workspace

- Compiler: **Blood 0.0.19** (`~/.blood/bin/blood`, `blood 0.0.19 (#54f5e63e, store vintage
  #c0ae8ad1)`).
- Root: `workspace.blood` with members `packages/curfew.model`, `packages/curfew.scan`,
  `packages/curfew.exec`, `packages/curfew.witness`, `packages/curfew.cli`,
  `packages/curfew.app`, `tests`. Each package carries its own `package.blood`; there is no
  root `package.blood` in a Blood workspace (recorded as a deviation in M1 Evidence). The
  CLI entry is `curfew.main` (`packages/curfew.cli/package.blood`); the app entry is
  `curfew.app.main` (`packages/curfew.app/package.blood`); tests are `curfew.tests`
  (`tests/package.blood`).
- Dependency graph (from each `package.blood`):

| Package | Deps | FFI symbols |
| --- | --- | --- |
| `curfew.model` | none (pure: no I/O, no network) | — |
| `curfew.witness` | none | — |
| `curfew.scan` | `curfew.model`, `curfew.witness` | `getattrlistbulk` |
| `curfew.exec` | `curfew.model` | — |
| `curfew.cli` | `curfew.model`, `curfew.scan`, `curfew.exec`, `curfew.witness` | `getattrlistbulk` |
| `curfew.app` | `curfew.model`, `curfew.scan`, `curfew.exec`, `curfew.witness`, `ui`, `ui.app`, `ui.tokens` (✓ Blood) | `getattrlistbulk`, `chdir` |
| `tests` (`curfew.tests`) | `curfew.model`, `curfew.cli`, `curfew.scan`, `curfew.exec`, `curfew.witness`, `verify` (✓ Blood `pkg/verify`) | `getcwd` |

- **No third-party C.** The only C ABI surfaces are macOS libc symbols declared through
  Blood FFI: `getattrlistbulk(2)` (bulk directory walker, `packages/curfew.scan/bulk.blood`)
  and `chdir(2)` (app cwd guard, `packages/curfew.app/main.blood`), plus `getcwd` declared
  only in `tests/package.blood`. A C-shim experiment (`shim.c` for libc `open`/`close`) was
  run in M2c and reverted. `ui`/`ui.app`/`ui.tokens` and `verify` come from the Blood offline
  store, pinned in `package.lock` (no network at build or run time).
- **Absolute system binaries.** Every external tool is invoked by absolute path (from
  `packages/curfew.scan`, `packages/curfew.witness`): `/bin/ps`, `/usr/sbin/lsof`,
  `/bin/launchctl`, `/usr/bin/plutil`, `/usr/bin/mdls`, `/usr/bin/git`, `/usr/bin/du`,
  `/usr/bin/id`, `/usr/sbin/sysctl`. The packaging script uses `/bin/cp`, `/bin/mv`,
  `/bin/rm`, `/usr/bin/sed`, `/usr/bin/plutil`, `/usr/bin/codesign`, `/usr/bin/shasum`,
  `/usr/libexec/PlistBuddy`.
- **No root, no network, no model runtime.** The CLI and app never call the network or a
  model; grep of `packages/` and `tests/` for `Jev|jev|http|std.sys.Net|std.net` had no
  matches at M1 and no network path was added since (C12). The optional Jev shadow head from
  the spec is off/absent — rules are the only authority.

## 2. Repository layout

```
workspace.blood          workspace members
package.lock             locked Blood store packages (ui, ui.app, ui.tokens, verify, ...)
packages/
  curfew.model/          pure types + rules (no I/O)
    types.blood          Category, Verdict, Action, Confidence, SourceType, UninstallEligibility,
                         Source, ProcessRef, Warning, Evidence, ResidueItem, AppRecord, Totals,
                         Filters, ScanReport
    facts.blood          fixture facts: ScanMeta, ProcFact, SocketJobFact, PortFact, DiskFact,
                         SymlinkFact, WorktreeFact, SessionFact, ResidueFact, AppFact, Corpus
    source.blood         walk_chain, resolve_source, warnings_for, warning constants, ScanContext
    process.blood        protected set, decide_process, process_item, reap_guard, orphan rules
    port.blood           socket-job resolution, ambiguity, dead job, unowned, owner_keep
    disk.blood           protected set, path safety, symlink resolution, verdict precedence,
                         rebuild cost, disk/worktree/session items
    apps.blood           eligibility, residue certainty, last-used label
    appslist.blood       `curfew apps` rows/doc (AppListRow, AppsDoc, app_state_label)
    totals.blood         compute_totals, reconcile
    report.blood         build_report, report_json
    why.blood            why target resolution, reports, tree/short rows, why_exit_code,
                         why_holder_rows (Holders), case-insensitive app matching (KI-36)
    all.blood            all filters, rows, summary groups, forest, exit code, AllDoc* documents
    sanitize.blood       shared output sanitizer (sanitize_text/sanitize_max)
    text.blood           path/text helpers
  curfew.scan/           read-only collectors + why/witness bridge
    exec.blood           absolute-path tool runner, run_tools_batch, clock helpers, num parsers
    parse.blood          pure parsers (ps, lsof, launchctl list/print, sysctl boottime, mdls,
                         git worktree/status/log, du, plist JSON metadata)
    launchd.blood        domain membership, plist index, plist metadata, socket_claims, dead_job_for
    bulk.blood           getattrlistbulk FFI walker, hardlink dedupe, WalkMsg wire
    pool.blood           task split + worker assignment + process pool (reserved, off by default)
    disk.blood           measure_roots (bulk/pool/du fallback), rescan cache reuse, hung-cache skip
    cache.blood          scan-cache.json load/save/lookup (TTL 120 s)
    collect.blood        facts-root collection, launchd/ps/lsof/worktrees/sessions/artifacts
    apps.blood           installed-app discovery + residue map
    join.blood           fact joins (bytes, holders, session attribution)
    witness.blood        witness ledger -> corpus bridge, harness signatures
    why.blood            collect_why/collect_light (no disk walk), live_file_holders,
                         collect_why_store/collect_all_store (--store witness dir)
    scan.blood           collect()/collect_store() orchestration, phase overlap, notes/timings,
                         incomplete reasons, store override (KI-47)
  curfew.exec/           plan -> journal -> act -> verify -> outcome, restore
    plan.blood           PlanEntry/Plan, default selection, explicit --id/--app planning
    journal.blood        journal.jsonl store paths, load/append/unresolved/balanced
    fsops.blood          live symlink resolution, safe_target/refusal, copy/move/no-follow delete
    quarantine.blood     quarantine dir + manifest, finish, restore
    reap.blood           identity capture, enrich_reap, terminate (SIGTERM -> SIGKILL)
    apply.blood          apply_plan, recovery, restore_by_id, uninstall_refusal
    driver.blood         enrich_plan, summarize, human descriptions
    storeview.blood      quarantine listing for the Restore UI
    util.blood
  curfew.witness/        rolling ancestry sampler + ledger (pure ledger logic)
    types.blood          WProc/WSample/WRoot/WSeen/WLedger/WEvent/WStatus, caps/retention
    parse.blood          sample parsers / state parsers for sampler
    ledger.blood         pure ledger state machine (step, events, status, trim)
    sampler.blood        one read-only tick, JSONL append, ledger write, prune, run_loop
  curfew.cli/            CLI + JSON contract
    main.blood           arg parsing, verb dispatch, scan/sweep/restore/why/all/witness, __walk
    why.blood            why text/JSON renderers (sanitized)
    all.blood            all text renderers (sanitized)
    apps.blood           `curfew apps` table renderer (fmt_bytes, render_apps)
    fixtures.blood       --fixtures loader
  curfew.app/            native pkg/ui app (7 views, detail inspectors, previews)
    tokens.blood, prep.blood, widgets.blood, state.blood, draw.blood, views.blood, views2.blood,
    main.blood
scripts/
  package-app.sh         build + assemble + ad-hoc sign + --install
  Info.plist             bundle template (dev.curfew.app, 2.0.0, 14.0)
  Curfew.icns            generated 10-image icon set (51,151 B)
  make-icon.py           reproducible icon generator
tests/                   13 *_tests.blood files, 101 tests total
fixtures/                corpora + goldens (scan, why, all, hostile)
docs/                    plans/, features/, known-issues.md
spike/                   M0 probes (reference only, own workspace)
```

## 3. Rules (`curfew.model`, pure)

All verdicts, eligibility, attribution, source and warnings are computed by code rules.
Confidence labels (`Observed` / `Logged` / `Inferred` / `Unknown`) record how a fact was
obtained; they never upgrade a guess.

### 3.1 Source taxonomy and Why-It-Exists

`source.blood` (`walk_chain`, `resolve_source`, `warnings_for`) builds an ancestry chain and
resolves one of seven kinds: `Launchd`, `Shell`, `Ssh`, `Cron`, `Supervisor`, `Init`,
`Unknown`.

- `walk_chain` walks parent pointers from the target toward the root with a parent
  start-time invariant: a parent whose `start` is after the child's is a recycled PID and
  the chain is cut. Cycles/self-parent/missing parents are bounded.
- `resolve_source`: launchd label / plist metadata; shell (interactive shell name); ssh
  (with `remote_ip`); cron; supervisor (`pm2`, manager); `init` only when the process was
  actually adopted by init after the original parent exited or `ppid == 1` with confirmed
  launchd non-membership; otherwise `Unknown` (never guessed). `ProcFact.launchd_checked`
  gates the `ppid == 1 → Init` branch (KI-3 fix: unconfirmed launchd membership stays
  `Unknown`).
- Chain markers rendered by `why`: `? (original parent exited)`, `? adopted (original
  parent exited)`, `? parent unreadable (exists, not gone)`.
- Source details carried for launchd jobs: label, plist path, domain, `keep_alive`,
  `trigger` (RunAtLoad / StartInterval / StartCalendarInterval / WatchPaths /
  QueueDirectories / Sockets), program, logs (`StandardOutPath` / `StandardErrorPath`);
  for ssh `remote_ip`; for shell tty/shell/session; for supervisor manager.

### 3.2 Warnings

`warnings_for` emits review reasons only (never a verdict, never an action). Codes include
`root`, `no_supervisor`, `high_rss`, `high_cpu`, `long_uptime`, `temp_cwd`, `temp_exe`,
`deleted_binary`, `dyld_injection`, `public_bind`, `name_mismatch`, `parent_exited`, plus
the launchd/port/agent-relevant codes in `source.blood`. All 13 are exercised by
`tests/rules_tests.blood`.

### 3.3 Processes and orphan candidates

`decide_process` classification order (documented in `process.blood`): protected →
launchd service → app-owned → session-owned → orphan candidate → keep.
`reap_guard` is the C2 gate: a process is offered for reap only if its parent is gone, it is
not in launchd, it is the caller's uid, it is not protected, and it has evidence (witness
`Observed` or the rule's candidate rationale). Daemon-like helpers (`__omp_worker_daemon`
etc.) stay `Review`, never `ClearNow`. Protected processes include Curfew's own tree and
ancestors, terminal/shell ancestors, `sudo`, `tmux`, `loginwindow`, `WindowServer`, remote
access and system paths.

### 3.4 Ports

`port_item` resolves listening ports: owner process → `port.owner_keep`; PID 1 listener with
exactly one launchd job claiming the port (`SockServiceName`) → `port.socket_job`; two or
more claims → `port.socket_job_ambiguous` (stays `launchd`); launchd job loaded but not
running → `port.dead_job`; no owner → `port.unowned`; owner missing → `port.missing_owner`.

### 3.5 Disk precedence and path safety

`disk_item` precedence: protected set → write-intent live-held → temp-scratch precedence (temp root,
older than 48 h, no owner ⇒ `ClearNow` beats `Regenerable`; exactly 48 h stays Keep) →
regenerable → disposable → build stale/warm → worktree dirty/clean → session
history/live/Hermes(0 bytes) → unlabeled cache → keep. Rules emitted:
`disk.temp_precedence`, `disk.regenerable`, `disk.disposable`, `disk.unlabeled_cache`,
`disk.build_stale`, `disk.build_warm`, `disk.worktree_dirty`, `disk.worktree_clean`,
`disk.session_history`, `disk.live_owner`, `disk.temp_recent`, `disk.keep`,
`disk.protected:<reason>` (`hermes-protected`, `curfew-store`, `system`, `usr`,
`app-bundle`, `git`, `current-session-cwd`, `ssh`, `live-held`).

Live-held (KI-9, burn-down C) is **write-intent, subtree-scoped**: one lsof pass runs
`-nP -F pcfan` and parses the `a` access mode per name (`w`/`u`, or a missing/unknown mode
fail-safe, is a write holder; `r` and blank mapped/cwd/txt are read-only advisory only and
never change a verdict, selection or totals). The collector carves existing write-held
paths out of the root as `Keep / disk.protected:live-held` rows (`<id>:held:<n>`, bytes
measured by the walker, holder pids and path in the note) and subtracts those bytes from
the root; the root item stays `Regenerable`/`ClearNow`, carries `evidence.held_paths`, and
safe-delete (`remove_tree_keeping`) removes siblings while preserving every held path.
Quarantine/uninstall planning refuses an item with `held_paths`; apply re-checks. When a
root has more than 16 held paths they are grouped by nearest existing parent directory
under the root (climbing one level at a time until the groups fit ≤16 rows, coalescing
ancestors) and each group is carved as a Keep row (`carve_paths`, KI-66); the root stays
Regenerable and carries the group paths as `held_paths` so safe-delete preserves every
held file. Whole-root fallback remains only when the groups cannot coalesce to ≤16
strictly under the root (>16 distinct top-level groups), a held path equals the root, or
write intent has no existing path. Real 3-run spread after KI-66: 94 `live-held` rows,
1.2079–1.2080 GB (93 carve/group rows + 1 zero-byte whole-root socket); `~/Library/Caches/
Firefox` (previously 1.216 GB whole-root) is now a `Regenerable` root of 48,955,392 B with
2 grouped Keep rows 1,093,881,856 + 71,860,224 B (cache2/entries and remote-settings).
Read-only holders are named in the evidence note (`held open read by pid … (advisory, not
write intent)`).

Protected refusals: `~/.hermes/**` (owner ruling: never counted or swept), the Curfew store
(`~/Library/Application Support/Curfew`), `/System`, `/usr`, app bundles, `.git`, current
session cwd (only when it is a real directory under `$HOME` — `protects_cwd`, KI-15),
`~/.ssh`, and write-held subtrees/rows. Path safety (`path_is_safe`, `is_selectable`) refuses relative
paths, `..`, protected paths, and symlink escapes (resolved through `SymlinkFact`). Every
`Regenerable`/`Review` disk row carries its rule and a rebuild/restore cost
(`rebuild_cost`). `totals.reconcile` proves the four byte buckets and counts match the items.

### 3.6 Apps

`app_eligibility`: `Normal` only when not running, not `/System/`, not under a
package-manager root (`/opt/homebrew/Caskroom`, Homebrew), not protected (Hermes, Hermes
Agent, Curfew, Curfew-v2-spike). `Running` apps are refused ("Running — quit first").
`last_used_label(null)` renders `Never` — a null Spotlight date is never guessed.
Residue is split into bundle-id (`certain: true`) and display-name-only (`certain: false`)
matches. Only certain residue is moved by uninstall.

### 3.7 Why and All rule modules

`curfew.model/why.blood` resolves targets (name, `--pid`, `--port`, `--file` holders,
`--app`), builds reports/trees/short rows/warnings rows, and defines `why_exit_code`.
`curfew.model/all.blood` filters processes (`--listening`, `--source`, `--since`,
`--parent` = descendants directly or through others, `--warnings`), builds rows, summary
groups, the tree forest, exit code and the four `AllDoc*` JSON documents. `descends_from`
is loop-protected and stops at a recycled parent.

`curfew.model/appslist.blood` builds the `curfew apps` view (`apps_doc`, `AppListRow`,
`AppsDoc`) from `build_report`'s `AppRecord`s — no new rules: `app_state_label` mirrors the
Apps view copy (`Running`, `Protected`, `System · protected`, `Package manager`,
`Never used`, `Installed`), `TotalBytes` is bundle + all residue bytes, and rows are ordered
by total desc then name (KI-54; the duplicated label map is KI-64).

## 4. Collectors (`curfew.scan`, read-only)

Every collector invokes the system tools above by absolute path and parses their output in
pure functions (`parse.blood`).

- **Processes**: one `/bin/ps -axo pid=,ppid=,uid=,rss=,etime=,time=,stat=,tty=,sess=,lstart=,command=`
  snapshot; ancestry memoized over that snapshot (not O(n²) parent reads). `lsof -nP -F pcn`
  enriches cwd, user open files and holders; ports come from
  `/usr/sbin/lsof -nP -F pcPn -iTCP -sTCP:LISTEN` (dual-stack rows collapse to unique ports,
  public bind preferred).
- **launchd**: membership across both domains (`launchctl list` + `launchctl print system`),
  plist index by label across `~/Library/LaunchAgents`, `/Library/LaunchAgents`,
  `/Library/LaunchDaemons`, `/System/Library/LaunchAgents`, `/System/Library/LaunchDaemons`;
  metadata filled once per running label within a 220-`plutil` budget; socket claims only
  for PID-1 listeners; `<dict/>` placeholder plists classify `no_label` (KI-2).
- **Bulk walker (`bulk.blood`)**: Blood FFI `getattrlistbulk(2)` with the verified
  `attrlist`/record layout (`RETURNED_ATTRS|NAME|DEVID|OBJTYPE|OBJID|FILEID|ERROR` plus file
  `LINKCOUNT|ALLOCSIZE|DATALENGTH`), 256 KiB buffer, 400-level depth cap, 12 concurrent
  `du -sk` fallback only for failed roots. Bytes are computed from `ALLOCSIZE`; hard links
  are deduped by `fileid` only when `linkcount > 1` (map holds multi-link inodes only).
  Unreadable leaves are named (`unreadable path: <dir>`, ≤24 per root, TCC denials — KI-7);
  totals are named lower bounds in Notes. Paths that repeat across root sets are aliased and
  walked once. `pool.blood`/`curfew __walk` implement a process-pool walker that is tested
  but **off by default** (`USE_POOL = false`; measured slower, KI-12).
- **Hung Apple media cache skip (KI-14)**: `is_hung_cache` matches
  `~/Library/Caches/com.apple.Music` and `.../com.apple.TV` (and anything under them).
  `measure_roots` and `disk_roots` never open them: each is recorded as
  `unreadable path: <p> (hung on open; skipped — totals lower bound)` plus a Note
  `hung media cache skipped (never opened): <path>`, with a 0-byte not-ok measurement.
  Near-misses (`com.apple.TVPlus`, `Mozilla.sccache`, `~/.cache/uv`) stay walkable. The host
  wedge itself is external and may still exist.
- **Rescan cache (KI-13)**: `cache.blood` writes `~/Library/Application Support/Curfew/scan-cache.json`
  (`CACHE_VERSION = 1`, host-bound, `RESCAN_TTL_S = 120`, written atomically after a
  complete scan, ignored on version/host/clock mismatch, `--fixtures`, or incomplete scan).
  An entry is reused when path and the **root directory's own mtime** match; cached walk
  errors and hardlink dup counts are re-emitted so a warm rescan reports the same errors and
  notes as the cold scan. `--fresh` forces a full walk. Shallow by design (a deep change in
  a stable root is not noticed until TTL expiry or `--fresh`).
- **Phase overlap (`scan.blood`)**: `collect()` walks the facts roots (caches/temp/artifacts)
  in one `all { }` arm while the other arm runs launchd/ps/lsof/sessions/worktrees/apps and
  then walks the roots those collectors discovered; a discovered root whose path the facts
  walk already covers is aliased; `merge_measures` combines the results. A forked arm may
  not reach non-shareable extern services (found in M2g; `self_exe` uses
  `std.sys.Process.self_path()`).
- **Parallel tool batches (`run_tools_batch` / `std.sys.run_capture_batch` — KI-50)**: `plutil`
  metadata, app `Info.plist`, `mdls` date batches, `git worktree/log/status` and artifact
  `git` calls run as concurrent capture batches through `packages/curfew.scan/exec.blood`.
  `std.sys.run_argvs` returns empty stdout in Blood 0.0.19, which caused a real regression
  (mdls dates and plutil metadata silently empty) fixed in `5b98265` by routing through
  `std.sys.run_capture_batch` (`run_tools_batch`). `run_tool` remains the single-tool helper.
- **Worktrees**: `git -C <repo> worktree list --porcelain`, `log -1 --format=%ct`, `status
  --porcelain` count, bounded (40 repos / 60 projects).
- **Sessions / harnesses**: Hermes (off-table, protected, never counted), Codex, Claude,
  OpenCode, ZCode, omp (`~/.omp` + `~/Library/Application Support/Tern/omp`), DSH; harness
  roots and logged entry counts. Harness signatures live in `curfew.scan/witness.blood`;
  `harness_of` tests command contains `/.hermes/` first (KI-46 QA trap: QA roots must live
  outside `~/.hermes`).
- **Apps (`apps.blood`)**: `/Applications`, `~/Applications`, `/Applications/Utilities`,
  `/System/Applications`; `plutil` bundle metadata; batched `mdls -name kMDItemLastUsedDate`
  with per-batch length checks — a shortfall (mdls aborts on a missing path) marks trailing
  paths unassigned, re-queries them per path, and emits named notes/errors (KI-57; every app
  verified against per-path mdls); null → `last_used: null`; residue map by bundle id
  (`certain`) and display name (name-only) with existence checks; bundle/residue bytes through
  the same walker pool; running pids; system/package-manager/protected classification.
- **Witness bridge (`curfew.scan/witness.blood`)**: loads `<store>/witness/ledger.json` and
  applies `Observed` evidence (root exited + surviving child) to the corpus; a process with
  no witness/log evidence stays `Inferred`/`Unknown`; the omp worker daemon stays Review.
  `curfew scan` reads the witness ledger from `~/Library/Application Support/Curfew/v2/witness`
  via `$HOME`, or from `<DIR>/witness` with `--store DIR` (`witness_dir_for_scan(home, store)`
  / `load_witness_in(dir)`; KI-47 resolved). The rescan cache follows the same override:
  `cache_dir(home, store)` returns the `--store DIR` itself (cache at `<DIR>/scan-cache.json`);
  with no `--store` it stays `~/Library/Application Support/Curfew`. A scan with `--store`
  pushes a Note `store override: witness ledger <dir>, rescan cache <path> (--store DIR, KI-47)`.
- **Light collector for `why`/`all` (`why.blood`)**: `collect_why`/`collect_light` runs ps,
  lsof, launchctl list/print, port facts and app records with **no disk walk** but still runs
  session/worktree/app discovery (KI-38). `collect_why_store(store)` / `collect_all_store(store)`
  pass the same `--store` witness dir into `collect_facts`. `live_file_holders(path)` queries
  `/usr/sbin/lsof -nP -F pcn -- <path>`.

Incomplete scans: any collector error yields `scan: "incomplete"`, `Errors` and a Notes
line `incomplete reason: <collector>: ...`; the CLI exit code becomes 1.

## 5. Execution core (`curfew.exec`)

- **Store layout**: `~/Library/Application Support/Curfew/v2/`
  - `journal.jsonl` — append-only JSONL, fields `seq, ts, kind ("intent"|"outcome"),
    entry_id, action, plan, result, verified` (`journal.blood`). Paths/pids only, never file
    contents or secrets.
  - `quarantine/<date>/<qid>/payload/<idx>_<basename>` + `manifest.json`
    (`id, created, reason, entries[{orig, stored, bytes, kind}]`).
  - `quarantine/<date>/<qid>/restored` marker after a successful restore.
  - Witness lives at `.../v2/witness/{YYYYMMDD.jsonl, ledger.json}` (see §6).
  `--store DIR` overrides the `v2` root for `sweep`/`restore`/`witness` and (since burn-down A)
  also redirects what `scan`/`why`/`all`/`apps` read and write: witness ledger at `<DIR>/witness`,
  rescan cache at `<DIR>/scan-cache.json` (test/QA override, KI-27/KI-47); default is
  `$HOME/Library/Application Support/Curfew/v2`. Note the asymmetry: the default store keeps the
  cache one level above the v2 root (`…/Curfew/scan-cache.json`), a `--store DIR` puts both
  under `DIR`.
- **Plan (`plan.blood`, pure)**: `PlanEntry` carries id, action (`Reap|Quarantine|Reclaim|Uninstall`),
  exact pid/path target, command, bytes, reversible flag, rule, evidence, reap identity
  (`start_raw`, `cmd_hash`, `uid`), qid and move paths. Default selection = guard-approved
  orphan `Reap` candidates + selectable `ClearNow`/`Regenerable` disk items
  (`disk.temp_precedence`, `disk.disposable`, `disk.regenerable`). `--id` adds explicit
  Review items (e.g. `disk.build_stale`, session history) after `path_is_safe`; `--app NAME`
  plans an `Uninstall` from app eligibility (Normal only; bundle in `/Applications` or
  `~/Applications`; certain residue moved, name-only noted only; running/system/
  package-manager/protected/unsafe refused). Deterministic order: action rank then id.
- **Journal and apply (`apply.blood`)**: load journal (unreadable ⇒ stop all mutation with
  exit 5), recover unresolved intents in reverse order, then per entry: append `intent` →
  act → verify postcondition → append `outcome`. Refusals close with `verified=false`; a
  hard failure leaves the intent open for the next run's recovery. Dry-run (default) prints
  the plan and writes nothing.
- **Reap (`reap.blood`)**: `ident_of` reads `ps -p PID -o lstart=,stat=,uid=,command=`;
  `enrich_reap` refuses pid 1, self, ancestors, gone/zombie and foreign uid. At terminate
  time identity is re-checked (lstart + FNV-1a command hash + uid), then SIGTERM, wait up to
  2 s, verify gone, only then SIGKILL and verify gone. A mismatch is a refusal, never a
  signal; an already-gone process is idempotent. Fixture plans skip live identity capture
  (KI-22).
- **Filesystem ops (`fsops.blood`)**: live symlink resolution (readlink walk, 16-hop cap),
  pure `resolved_refusal` (relative, `..`, protected set, allowed roots), `canonical_ctx`
  (resolve home/temp_root/cwd — fixed `/private/var` vs `/var` mismatch, KI-21), `copy_tree`
  recreating links without following, `remove_tree_no_follow` (unlinks symlinks, recursive
  `remove_tree` only on empty dirs), `move_path` (refuse existing destination; same-volume
  rename, else copy + verify bytes/nodes + remove).
- **Quarantine/restore (`quarantine.blood`)**: `quarantine_finish` is resumable/idempotent
  and verifies every stored path exists and every origin is gone. `restore_manifest` does a
  pre-flight check (reserved origins refused, occupied destination is a conflict, missing
  payload fails), moves every path back and writes the `restored` marker. `restore_by_id`
  replays unresolved intents first; a second restore is `already-restored` with no new
  journal lines (idempotent); a conflict/refusal closes its restore intent with
  `verified=false` while a hard failure leaves it open (KI-24).
- **Uninstall refusal at apply time** (`uninstall_refusal`) re-checks bundle rules and the
  running process before moving anything.
- **Lifecycle model (`pkg/verify`)**: `tests/lifecycle_tests.blood` models
  `Idle → Planned → Applying → Applied/Partial → Restored` with invariants (no outcome
  without intent, no delete without intent, no double apply, restore loses nothing,
  recovery-before-restore) and reports `Proof.Proved` (95 states, depth 0). It is an
  abstract counter model, not a filesystem/journal model (KI-28); filesystem semantics are
  covered by unit/property tests (`tests/exec_tests.blood`,
  `tests/exec_property_tests.blood`).

## 6. Witness (`curfew.witness`)

A read-only rolling ancestry sampler. One tick runs a `ps` snapshot, `launchctl list`,
listening ports via absolute `lsof` and cwd for new tracked pids; it identifies session roots
by harness signature (topmost-of-signature), observes descendants, and appends one JSONL
sample to `<store>/witness/YYYYMMDD.jsonl` (`WSample` = `ts`, tracked `procs`, `labels`,
`ports`, `notes`). `ledger.json` holds the derived `WLedger` (version 1): `samples`,
`last_ts`, `capped`, roots (`pid, start, harness, cmd, first_seen, last_seen, samples, alive,
exited_at`) and seen processes (`pid, ppid, start, cmd, cwd, root_pid, root_start, harness,
depth, first_seen, last_seen, samples, present`). Ledger `step` is pure
(`ledger.blood`): roots match by pid + start identity; an unmatched live root is marked
exited; only a previously observed child of an exited root that is still present becomes an
orphan candidate (never fabricated). Events for the Sessions view: `orphan-candidate`,
`root-exited`, `root-live`. Status: `not-started` / `fresh` / `stale`.

Retention and caps (`types.blood`): `RETENTION_SECS = 7 days`, `FRESH_SECS = 45 s`,
`FILE_MAX_BYTES = 8 MiB/day`, `MAX_TRACKED = 96`, `MAX_ROOTS = 64`, `MAX_SEEN = 512`,
`MAX_EVENT_ROWS = 32`, `MAX_PORTS = 128`, `CMD_CAP = 200`. Samples are pruned outside the
7-day window; the daily file cap is unit-tested end to end (`append_line` at 8 MiB is
refused and the file stays bounded, fresh file takes its first line), as are the predicate
and ledger trim. Root attachment (KI-46): a Hermes launchd `osascript -l JavaScript`
gateway helper is folded under the Hermes Agent app root when both are roots (the helper
is attributed to the root, never its own top-level session root; if the app root is absent
the helper stays a root so its subtree is still observed). Bare `omp` CLI processes are
legitimate omp sessions and stay roots; `__omp_worker*` helpers never are. The witness
itself is classified `hermes` when an enclosing Hermes root is live.

`curfew witness [--interval SECS] [--once] [--json] [--store DIR]`: default interval 15 s
(validated 1..86400); `--once` samples one tick and exits 0 (ok) / 1 (sample failed) / 4
(invalid, including `--json` without `--once`); the loop runs until terminated.
`--json` prints `{ts, ok, error, appended, capped, file, bytes, samples, tracked, roots,
orphans, pruned_files, ledger, status}`.

## 7. CLI and JSON contract (`curfew.cli`, entry `curfew.main`)

Usage (`packages/curfew.cli/main.blood`):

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
curfew __walk d:<path>|s:<path> ...     (hidden read-only pool worker, exit 1 on bad spec)
```

Flag validation is strict: cross-verb flags, empty values, unknown verbs, `--dry-run --yes`,
`--short --tree` (for `why`), multiple target kinds per `why` call, etc. exit 4 with usage.
`scan` cannot start a file or pid query; `why`/`all`/`apps`/`witness` reject mutation flags.
`--store DIR` is accepted by `witness`/`sweep`/`restore` and by `scan`/`why`/`all`/`apps`
(KI-47): the read verbs take the witness ledger from `<DIR>/witness` and put the rescan cache
at `<DIR>/scan-cache.json`.

### 7.1 JSON shapes (pinned by goldens)

- `scan --json` → `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, scan, totals,
  Items, Apps, Errors, Notes}`; `totals` = `{clear_now, regenerable, review, keep, processes,
  ports, items, apps}`; every item carries verdict, action, rule, confidence, evidence.
  Golden: `fixtures/scan.golden.json`. `Version` is `2.0.0-m2` for real scans and
  `2.0.0-m5a2` for `all`/light scans.
- `why --json` → `{Target, Process, Ancestry, Source, Warnings, Context, Holders}`; `--tree` →
  `{Target, Ancestry, Children}` (nested `{PID, Command, Source, Warnings, Children}`);
  `--short` → list of `{PID, Command, PPID, ParentExited}`; `--warnings` → `{Target, PID,
  Process, Command, Warnings}`. `Context` = `{CWD, Ports, Verdict, Rule, Note, FileHolders,
  Ambiguous, Notes}`. `Holders` = `[{PID, Process, Command, Source, SourceName, Verdict}]` —
  every holder of a `--file` target, `[]` otherwise (additive, KI-35; a shared file is never
  ambiguous and the exit code is the first holder's normal rule). Goldens:
  `fixtures/why_contract_{report,tree,short,warnings}.golden` (report golden regenerated for
  the `Holders` field; `tests/why_tests.blood` pins the shape + round trip).
- `apps --json` → `{Apps, Count, Total, BundleBytes, ResidueBytes, Errors, Notes}`; rows
  `AppListRow` `{Name, BundlePath, BundleID, Version, LastUsed, LastUsedLabel, BundleBytes,
  ResidueBytes, TotalBytes, State, Running, RunningPIDs, Protected, System, PackageManager,
  Uninstallable}`, ordered by `TotalBytes` desc then name (`apps_doc` in
  `curfew.model/appslist.blood`; `Total` = Σ row totals; rows built from `build_report`'s
  `AppRecord`, so no new rules). Golden: `fixtures/apps_contract.golden`. Exit 0 complete /
  1 incomplete / 4 usage; runs the full `collect_store` scan (bytes need the disk walk).
- `all --json` → `{CapturedAt, Hostname, Version, BootedAt, Total, Filters,
  Processes:[...16 fields], Errors, Notes}`; `all --short --json` same doc with
  `{PID, Command, PPID, ParentExited}`; `all --summary --json` replaces `Processes` with
  `Sources:[{Type, Name, Count, PIDs, WarningPIDs, Commands}]`; `all --summary --tree --json`
  and `all --tree --json` emit `Tree:[{PID, Command, Source, Warnings, Children}]`.
  `Filters = {Listening, Source, Since, Parent, Warnings}`. Goldens:
  `fixtures/all_contract_{processes,short,summary,tree}.golden`.
- `witness --once --json` → `WitnessDoc` above.
- `sweep --dry-run --json` / `sweep --yes --json` / `restore --json` emit plan/apply/restore
  documents (`Outcome`, `ApplyResult`, `RestoreResult` with `Id, Result, AlreadyRestored,
  Paths, Errors, Notes`).

### 7.2 Sanitization

`curfew.model/sanitize.blood` is applied at the CLI boundary for `why` and `all` text and
JSON (`sanitize_why_report/_tree/_short_rows/_warnings_row`, `all_rows_safe`, `all_doc_*`):
C0, DEL and invalid UTF-8 become `\xNN`; hidden code points become `\uXXXX` for BMP and
`\UXXXXXXXX` for astral code points (a four-digit escape would collide with a real BMP code
point — fixed with the KI-42 range extension). Covered set (`hidden_cp`): C1 U+0080–009F,
soft hyphen U+00AD, ALM U+061C, MVS U+180E, BOM U+FEFF, zero-width U+200B–200F, bidi
U+202A–202E, LS/PS U+2028/2029, word joiner/invisible operators/isolates/deprecated format
controls U+2060–206F, Arabic/Syriac signs U+0600–0605, U+06DD, U+070F, U+0890–0891, U+08E2,
interlinear U+FFF9–FFFB, variation selectors U+FE00–FE0F and U+E0100–E01EF, tag characters
U+E0000–E007F, Kaithi U+110BD/110CD, Egyptian hieroglyph format controls U+13430–1343F,
shorthand U+1BCA0–1BCA3, musical U+1D173–1D17A. Text is capped at 512 bytes with
`...` at a character boundary (`SANITIZE_MAX_TEXT`); clean text is byte-identical (the four
`why` goldens are unchanged) — an emoji carrying U+FE0F now prints that selector as
`\ufe0f`. Residuals (still an explicit list, byte budget not column width,
raw non-ASCII kept) in KI-42. `scan`, `sweep`, `restore` and `witness` path/pid
outputs are built from validated paths/pids; environment variables are never read into
output (KI-39 resolved for `why`/`all`).

### 7.3 Exit codes

| Verb | Codes |
| --- | --- |
| `scan` | 0 complete; 1 incomplete; 4 usage; 5 cannot read fixture corpus |
| `sweep` | 0 ok; 1 failed action or incomplete scan; 4 refusal / unknown id / invalid; 5 unreadable journal or fixture |
| `restore` | 0 restored / already-restored; 1 failure; 2 not found; 4 invalid / refused / conflict; 5 unreadable journal |
| `witness` | 0 sample ok; 1 sample failed; 4 invalid (incl. `--json` without `--once`) |
| `why` | precedence 5 corpus/internal > 4 invalid/ambiguous > 2 not found > 3 unreadable parent > 1 warnings or Review verdict > 6 cause unknown > 0 (KI-40) |
| `all` | precedence 5 internal > 4 invalid > 2 no matches > 3 permission (unreadable parent) > 1 warnings or partial run > 6 all-unknown with no warnings > 0 (KI-40 update) |
| `__walk` | 0 ok; 1 bad task spec |

Exit 3 (`all`) and the `why` exit 3 path are fixture-proven; on the owner's Mac no live
sample produced a matched process with an unreadable parent.

### 7.4 Measured performance (owner's Mac, M2g/M5a2)

- Cold full `scan` (quiet host): **9.62–9.81 s**; under load 3–4: 9.5–10.7 s; `--fresh`
  9.62 s. Rescan inside TTL: **0.7–1.2 s** (672–673 of 673 roots reused, same errors/items
  as the cold scan).
- `curfew why --pid 1`: **0.50 s** wall (light collector, no disk walk — KI-38).
- `curfew all`: `--short` 0.40 s, `--json` 0.34–0.36 s, `--summary` 0.41–0.42 s (after the
  `all_summary` O(keys²·rows) fix in `3c41a02`, KI-43).
- The host filesystem metadata throughput is the wall; parallelism was exhausted (KI-6,
  KI-12). Cold-scan time is host-dependent (isolated spike 2.08 s for 475k files).

## 8. UI (`curfew.app`, `pkg/ui`)

`packages/curfew.app` builds the native window `Curfew — residue` (1280×880 default, min
1024×720, `ui.tokens` dark graphite/cobalt night + paper themes, 3 s tick, ⌘K palette,
⌘1–⌘6 views, ⌘7/⌘⏎ Sweep, ⌘R rescan, Esc close). Tick auto-refresh (KI-16 resolved):
the real app receives `Tick` messages every 3 s and pauses while the window is unfocused
(expected; verified with the screen locked); while focused/loaded, 10 ticks (~30 s) set
`want_scan`, which `drive()` fulfils on the next `Runner.next` return, and the interval
doubles up to 40 ticks (~120 s); `Rescan` resets it. A focused probe (same binary with
`WindowInfo` forced to focused) showed scan start/done at tick 10 and interval 20. Views: `Overview`, `Processes`, `Ports`,
`Disk`, `Sessions`, `Apps`, `Sweep`. Detail inspectors show Why-It-Exists chain, Source,
launchd label/domain/keep-alive/trigger, Logs, Warnings, file holders, rule/rebuild cost,
uninstall preview (`Available in M4` replaced by the wired preview → confirm in M4b),
witness events and ledger. The `Sweep`/`Uninstall`/`Reap`/`Restore` flows call
`curfew.exec` only after an explicit preview + Confirm; no automatic action exists. The app
calls `chdir($HOME)` before scanning (belt-and-braces for KI-15).

Env overrides (read from `packages/curfew.app/main.blood`):

- Capture/QA: `CURFEW_THEME=paper`, `CURFEW_VIEW=processes|ports|disk|sessions|apps|sweep`,
  `CURFEW_DRILL=<bucket key>`, `CURFEW_SIZE=<W>x<H>`.
- QA store surface: `CURFEW_STORE` (TempDir store root), `CURFEW_FIXTURES` (fixture corpus).
  `CURFEW_QA_SELECT`, `CURFEW_QA_PREVIEW`, `CURFEW_QA_APPLY`, `CURFEW_QA_UNINSTALL`,
  `CURFEW_QA_UNINSTALL_CONFIRM`, `CURFEW_QA_RESTORE`, `CURFEW_QA_RESTORE_CONFIRM`,
  `CURFEW_QA_LIVE_REAP` drive the same `on()` messages as clicks and are honored **only when
  both `CURFEW_FIXTURES` and `CURFEW_STORE` are set** (KI-31). A fixture corpus is static
  after apply (the row is annotated, file truth is in the TempDir). `LIVE_REAP` opts into
  live reap identity for a QA-spawned orphan (KI-33).

No headless UI tests exist (`tests/` has no app/ui dependency — KI-18); the app is verified
by QA-harness message scripts (`~/.../scratch/m4b/qa.py`) and vision-read screenshots in the
plan Evidence. Tick delivery/refresh evidence is recorded in KI-16 (burn-down E1). CLI
color: the terminal CLI writes plain text with no ANSI/ESC bytes (`scan`, `apps`, `why`,
`all`, `sweep` checked), so `NO_COLOR` is satisfied; the GUI is not a terminal. The app
declares no `focus_for` styles, so pkg/ui's Tab traversal/focus ring has no anchors here
(KI-53 open sub-item).

App-state labels have one source of truth: `curfew.model.app_state_label` (the Apps view
and `curfew apps` both use it — KI-64); the Apps table State column is 128 pt wide so the
longest labels (`System · protected`, `Package manager`) stay on one line (KI-20).

Clock labels: `fmt_hm`/`fmt_day` (`tokens.blood`) render **UTC** deliberately — `std.time`
exposes UTC civil time only and no `localtime_r` FFI binding is declared; timestamps are
therefore timezone-stable across hosts/scans. Local-time conversion is recorded in KI-18.
The Disk inspector shows holder pids and held paths from `evidence.note`/`evidence.file_holders`:
a carved root row stays in the Digest with `evidence.held_paths` and a note naming the
write holder and preserved subtree; carved held rows are `Keep / disk.protected:live-held`
and read-only holders are advisory text in the note (KI-9).

### 8.1 Packaging (`scripts/package-app.sh`)

`sh scripts/package-app.sh [--out DIR] [--install] [--force] [--no-build]`:

1. builds `curfew.app.main` to `build/curfew-ui` (skipped with `--no-build`);
2. assembles `<out>/Curfew.app` = `Contents/MacOS/Curfew` + `Contents/Resources/Curfew.icns`
   (`scripts/Curfew.icns`, 51,151 B) + `Contents/Info.plist` rendered from `scripts/Info.plist`
   (`CFBundleIdentifier=dev.curfew.app`, `CFBundleShortVersionString=2.0.0`,
   `CFBundleVersion=<git short HEAD>`, `LSMinimumSystemVersion=14.0`, high-res);
3. ad-hoc signs (`codesign --force --deep --sign -`) and strictly verifies; prints binary and
   icon sha256;
4. with `--install` copies to `~/Applications/Curfew.app`. It **refuses** (exit 73) to
   replace a bundle whose identifier is the legacy `dev.curfew.menubar`, or any identifier
   other than `dev.curfew.app` without `--force`. An existing v2 bundle is moved aside to
   `<out>/Curfew-prev.app` rather than deleted (KI-49), and a `build/Curfew.app` that is not
   `dev.curfew.app` is likewise refused.

Legacy handover (M5b2a, KI-1): the previous v1 menubar app was moved (not deleted) from
`~/Applications/Curfew.app` to `~/Applications/Curfew-legacy-0.2.1.app` (verified intact:
`dev.curfew.menubar`, 0.2.1, `CurfewRepoPath=~/Projects/dev-mode`, valid signature). v2 is
installed at `~/Applications/Curfew.app` (`dev.curfew.app`, 2.0.0, uid 501 launch verified).
The M0 spike bundle `~/Applications/Curfew-v2-spike.app` (`dev.curfew.spike`) is untouched.
No root, no network, no notarization.

## 9. Testing and verification

- `~/.blood/bin/blood check` → `ok: check`.
- `~/.blood/bin/blood test` → **111 tests** (`picked=111 passed=111 failed=0`) after burn-down A
  (`275a7f0`); 101 at `5b98265`. Added since: +2 `why_tests` (KI-35 shared-file holders,
  KI-36 case-insensitive/`.appex` matching), +1 `witness_tests` (KI-47 temp-store witness dir +
  cache paths), +2 `sanitize_tests` (KI-42 new hidden ranges, hostile fixture), +1 `apps_tests`
  (KI-54 list rows/totals/golden). Files: `fixtures/why_shared/corpus.json`,
  `fixtures/why_appex/corpus.json`, `fixtures/apps_contract.golden`.
  Breakdown by file (`^test ` count): `all_tests` 14, `collector_tests` 18, `witness_tests` 5,
  `why_tests` 20, `sanitize_tests` 6, `exec_tests` 9, `exec_property_tests` 3,
  `lifecycle_tests` 1, `rules_tests` 8, `disk_tests` 7, `property_tests` 4, `apps_tests` 3,
  `golden_tests` 3.
- Property tests (`blood test -k property --seeds 0:64`): path safety/symlink escape, temp
  precedence, totals reconciliation, reap safety, exec path safety, plan determinism, journal
  replay idempotency. `blood test -k lifecycle` runs the `pkg/verify` model (`Proof.Proved`,
  95 states). `blood test -k witness` covers parsers, Observed orphan vs no-witness, omp
  Review, retention prune/cap, and a real spawn root → child → kill e2e.
- Fixtures/goldens: `fixtures/corpus.json`, `corpus_incomplete.json`, `scan.golden.json`,
  `fixtures/why/` + `why_contract_*.golden`, `fixtures/all/corpus_hostile.json` +
  `all_contract_*.golden`. `tests/golden_tests.blood` checks keys, evidence on every item,
  round-trip stability and the byte-identical golden scan.
- Builds: `blood build curfew.main -o build/curfew` (CLI) and `blood build curfew.app.main
  -o build/curfew-ui` (app).
- **Not run on the real machine:** a real (non-fixture) `curfew sweep --yes` / uninstall /
  restore against the live Mac. All mutation evidence is fixtures or a TempDir store
  (`--store`), with the real `~/Library/Application Support/Curfew/v2` confirmed absent
  afterward (`KI-25`, `KI-27`, M4a/M4b Evidence). A real scan may write
  `~/Library/Application Support/Curfew/scan-cache.json` (KI-13).
- Known issues: `docs/known-issues.md` (KI-1..KI-56). Open items include the cold-scan host
  timing (KI-6/KI-12), TCC permission-denied leaves lowering totals (KI-7), whole-root
  live-held disk grouping + fallback (KI-9 resolved, KI-66 resolved), shallow rescan cache (KI-13), UI polling/tick
  (KI-16 resolved; KI-53 open for the app focus-ring gap), `why`/`all` CLI edge semantics and subset surface (KI-37/38/41/43), witness
  root-detection noise and size-cap path (KI-46), packaging
  replacement behavior (KI-49/56), doc/rule notes (KI-51..55), app-state label duplicated
  between model and app (KI-64). KI-50 (High, Blood
  `std.sys.run_argvs` empty-stdout regression) is fixed in `5b98265`; KI-1, 3, 5, 10, 15,
  17, 21, 39, 44, 45, 48 and 20's metadata symptom are resolved/updated. Burn-down A resolved
  KI-35 (multi-holder `--file` list), KI-36 (case-insensitive `.appex`-aware `--app`),
  KI-47 (`--store DIR` on `scan`/`why`/`all`/`apps`), KI-54 (`curfew apps`) and widened the
  KI-42 sanitizer ranges.

## 10. Deliberate boundaries

- User-level only: no root, no privileged helper, no launchd daemon install, no system app
  or package-manager uninstall, no running-app uninstall, no network, no model runtime, no
  `--env` dump, no process actions beyond reaping a guard-approved orphan.
- Never touches `~/.hermes/**`, the Curfew store (except its own journal/quarantine/cache/
  witness files), `/System`, `/usr`, `.git`, app bundles other than an eligible uninstall,
  the current session cwd subtree, `~/.ssh`, or write-held subtrees (read-only holders are advisory).
- Out of scope (plan): quiet-mode stopping, menubar item, notarization/distribution,
  model-driven actions, witr's multi-OS/container/root scope.
