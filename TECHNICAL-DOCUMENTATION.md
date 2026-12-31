# Curfew v2 — Technical Documentation

Curfew v2 is a macOS user-level "agent residue" observatory and limited cleaner written in
[Blood](https://github.com/anomalyco/blood) 0.0.28. It scans processes and their memory,
listening ports, launchd jobs, disk residue, project worktrees, agent session stores, a
rolling witness ledger and installed apps; shows verdicts and memory flags whose rules live
entirely in code; can sweep (reap / reclaim / quarantine / uninstall) or restore what was
quarantined under an append-only journal; can gracefully restart a running app or a user
launchd service after a preview; and can, on explicit request only, ask the owner's
configured model for advisory "better-citizen" alternative apps from a redacted payload.

Nothing in this document is projected behaviour: every statement is read from the tree at
`565b4e0` (Curfew 2.0.0 + N5a + memory relief M5a) or from the Evidence recorded in
`docs/plans/2026-12-22-curfew-rewrite.md` (M0–M5b2a),
`docs/plans/2026-12-23-startup-mcp-visibility.md` (N0–N4, N5a) and
`docs/plans/2026-12-23-memory-relief.md` (M0–M4) / the M5 section of that plan. Where a
number is host-dependent (timings, permission-denied counts, startup/MCP/memory item counts)
it is labelled as measured on the owner's Mac.

Related documents: `docs/plans/2026-12-22-curfew-rewrite-spec.md` (product/rules/data
model/architecture/UI spec), `docs/plans/2026-12-22-curfew-rewrite-model-fit.md`
(model-fit, rules-are-authority decision), `docs/plans/2026-12-22-curfew-rewrite.md`
(plan + Evidence), `docs/plans/2026-12-23-startup-mcp-visibility.md` (Startup/MCP plan +
Evidence), `docs/plans/2026-12-23-memory-relief.md` (Memory/restart/advisor plan +
Evidence), `docs/features/agent-residue.md`, `docs/features/startup-mcp.md` and
`docs/features/memory-restart-advisor.md` (feature pages), `DESIGN.md` (visual/UX system),
`FUNCTIONAL-SPECIFICATIONS.md` (behavior), `docs/known-issues.md` (KI ledger),
`README.md` (quick start).

## 1. Toolchain and workspace

- Compiler: **Blood 0.0.28** (`~/.blood/bin/blood`, `blood 0.0.28 (#43475fb3, store vintage
  #b6a0044a)`).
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
| `curfew.memory` | `curfew.model` (pure: memory facts, thresholds, flags, doc, view derivations) | — |
| `curfew.settings` | `curfew.model` (pure: schema/precedence/protection rules/keyring incl. fake; real keyring runs `/usr/bin/security` with the secret on stdin) | — |
| `curfew.updates` | `curfew.model` (pure update model + bounded python3 metadata/download client + mount/verify/stage/swap) | — |
| `curfew.advise` | `curfew.model`, `curfew.memory`, `curfew.settings` (advisor payload/parse/cache/view; the provider client spawns a bounded `/usr/bin/python3` child) | — |
| `curfew.witness` | `curfew.model`, `curfew.memory` | — |
| `curfew.scan` | `curfew.model`, `curfew.memory`, `curfew.witness` | `getattrlistbulk` |
| `curfew.exec` | `curfew.model`, `curfew.scan`, `curfew.memory` | — |
| `curfew.cli` | `curfew.model`, `curfew.memory`, `curfew.settings`, `curfew.updates`, `curfew.advise`, `curfew.scan`, `curfew.exec`, `curfew.witness` | `getattrlistbulk` |
| `curfew.app` | `curfew.model`, `curfew.memory`, `curfew.settings`, `curfew.updates`, `curfew.advise`, `curfew.scan`, `curfew.exec`, `curfew.witness`, `ui`, `ui.app`, `ui.tokens` (✓ Blood) | `getattrlistbulk`, `chdir` |
| `tests` (`curfew.tests`) | `curfew.model`, `curfew.memory`, `curfew.settings`, `curfew.updates`, `curfew.advise`, `curfew.cli`, `curfew.scan`, `curfew.exec`, `curfew.witness`, `verify` (✓ Blood `pkg/verify`) | `getcwd` |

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
- **No root, no model runtime, two explicit network paths (2.0.1).** The only networking is
  (1) the advisor request (`curfew.advise` bounded `/usr/bin/python3 -I` stdlib-urllib child)
  and (2) the GitHub-only update check/download (`curfew.updates` bounded `/usr/bin/python3
  -I` child; fixed URLs for `adelvillar1/curfew`; no token; no Gitea code path). Both run only
  on an explicit user action (or the opt-in daily update check). No telemetry; the Jev
  shadow head is off/absent — rules are the only authority.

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
    text.blood           path/text helpers, tile_label_lines (whole-word treemap labels),
                         plural/numer (counted words: `process` -> `processes`, never `processs`)
    startup.blood        StartupDoc/StartupItem/StartupFact/StartupBTM, startup_state/trigger/
                         target_ok/redact_arg, verdict precedence + rules, startup_doc,
                         startup_view_indices, parse_startup_filter, startup_exit_code
    mcp.blood            McpDoc/McpServerEntry/McpHarnessUse/McpCapture, config entry model,
                         canonical grouping, match, attribution, status precedence, mcp_doc,
                         mcp_view_indices, parse_mcp_filter, mcp_exit_code, mcp_redact_arg
    palette.blood        11-item nav order + ⌘K entries (Memory, Startup, MCP, Settings included)
  curfew.memory/         pure memory facts + rules (no I/O, no process, no network, no model)
    memory.blood         thresholds as constants (pressure red/amber/green, app candidate/watch,
                         growing, proc high/watch, service high), mem_pressure, mem_free_pct,
                         mem_growing, mem_app_flags/mem_proc_flags/mem_service_flags, bundle-root
                         /proc→app mapping, per-app aggregation, memory_doc, memory_exit_code
    parse.blood          pure parsers for the system/ps/launchctl fixture text
    view.blood           pure Memory view derivations (pressure words, metrics, atlas segments,
                         state chips, flags text, restart-path metadata, history phase, trend,
                         layout order: mem_view_advice_beside_inspector / mem_view_layout_order)
  curfew.advise/         on-demand AI alternatives advisor (pure logic + bounded client)
    advisor.blood        payload, user content, chat body, strict reply parse (1–4, caps,
                         control chars, installed/system tagging), cache key/eval, QA fixture
                         docs, view strings, exit code, app lookup
    client.blood         dotenv key parse, cfg from env, bounded `/usr/bin/python3` HTTP child,
                         advise_run (cache → one attempt → parse → cache write; errors never
                         write), fixture doc loader
    host.blood           local `uname -m`-style arch, macOS major version, installed-app scan
                         (names + bundle ids + system flag only; no path, no version, no date)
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
    startup.blood        collect_startup/collect_startup_fixture: plutil + launchctl list/
                         print-disabled/print + System Events login items, bounded batches
                         (PRINT_CAP 140), script-target resolution, Apple-hidden filter;
                         sfltool never invoked
    mcp.blood            collect_mcp/collect_mcp_inputs/collect_mcp_fixture: one ps +
                         launchctl list snapshot, MCP process match, ancestry, launchd owner;
                         collect_mcp_fixture_home + mcp_configs_live_with_exists for QA
    mcp_edit.blood       format adapters (read-only parse helpers): Hermes YAML, Codex TOML,
                         OpenCode/Claude/omp/ZCode JSON entry removal + validation; DSH has
                         no adapter
    memory.blood         memory collector: one /bin/ps RSS snapshot + hw.memsize/hw.pagesize +
                         vm.swapusage + `memory_pressure -Q` (vm_stat proxy fallback) + vm_stat
                         + launchctl list; pure parsers, assemble_memory, live `collect_memory`
                         and deterministic `collect_memory_fixture`; bounded absolute tools
    mem_history.blood    read_memory_history_dir (witness day files, 24 h window, `kind` filter)
                         + read_memory_history_selection (QA fixture whitelist, no traversal)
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
    restart.blood          RestartActionDoc, restart_plan/restart_apply (app + user service),
                           guard matrix (self/ancestor/system/Apple/Hermes/app-managed/domain),
                           graceful quit → poll 8 s → reopen → poll 10 s, launchctl kickstart
                           -k → poll 8 s, journal intent/outcome under restart:* ids, no
                           SIGKILL anywhere, restart_action_exit_code, restart_app_ui_block /
                           restart_service_ui_block (UI guard), RestartTools/LiveRestartTools
                           + restart_fixture_snap (QA fixture snapshot, no tool)
    startup_actions.blood  StartupActionDoc, startup_plan/startup_apply, startup_restore_plan/
                           apply, startup_preview_from_item (pure N4 fixture preview), guard
                           matrix, launchctl/osascript runners (StartupTools), journal
                           actions Disable/Enable/Quarantine/LoginRemove/Restore with entry
                           ids startup:<verb>:<target> and startup:restore:<qid>, exit mapping
    mcp_actions.blood      McpActionDoc, mcp_uninstall_plan/apply, mcp_restore_plan/apply,
                           config quarantine (0600 files / 0700 dirs), install-dir boundary,
                           PID identity + SIGTERM runner (McpTools), journal actions
                           McpUninstall/McpRestore, exit mapping
  curfew.witness/        rolling ancestry sampler + ledger (pure ledger logic)
    types.blood          WProc/WSample/WRoot/WSeen/WLedger/WEvent/WStatus, caps/retention
    parse.blood          sample parsers / state parsers for sampler
    ledger.blood         pure ledger state machine (step, events, status, trim)
    mem.blood            bounded witness memory sampler: sysctl/memory_pressure/vm_stat (only
                         when memory_pressure fails)/ps via `mem_run_tool`/`mem_run_batch`
                         (2–3 s bounds), `mem_ps_parse`, `mem_capture_from_text`, one
                         `kind:"memory"` record (top 12 apps / top 12 procs, `capture_ms`)
    sampler.blood        one read-only tick, JSONL append (ancestry line, then the memory
                         record in the same day file under the same cap/prune), ledger
                         write, prune, run_loop
  curfew.cli/            CLI + JSON contract
    main.blood           arg parsing, verb dispatch, scan/sweep/restore/why/all/witness,
                         startup/mcp dispatch, memory/restart/advise dispatch, __walk,
                         --help/-h (usage, exit 0)
    why.blood            why text/JSON renderers (sanitized)
    all.blood            all text renderers (sanitized)
    apps.blood           `curfew apps` table renderer (fmt_bytes, render_apps)
    memory.blood         `curfew memory` table renderer (render_memory: pressure/swap/vm/apps/
                         processes/services/history/totals/errors/notes)
    restart.blood        `curfew restart app|service` renderer (render_restart_action: plan,
                         commands, reversible: no, warnings/notes, old/new pids, journal)
    advise.blood         `curfew advise <app>` renderer (render_advise, advise_sent_line;
                         advisory label, provenance, sent facts, never a key/URL/install)
    startup.blood        startup inventory renderer (render_startup) + startup action doc
                         renderer (render_startup_action)
    mcp.blood            mcp inventory renderer (render_mcp) — read-only, no actions
    mcp_actions.blood    mcp uninstall/restore doc renderer (render_mcp_action, numbered plan
                         steps, no shell block)
    fixtures.blood       --fixtures loader
  curfew.settings/       settings schema v1, precedence/protection rules, atomic 0600 file,
                         keyring (Keychain via /usr/bin/security on stdin; fake for QA/tests)
  curfew.updates/        GitHub-only release model + bounded metadata/download child +
                         verify/mount/stage/swap/backup/rollback + update log
  curfew.app/            native pkg/ui app (11 views, detail inspectors, previews, Settings)
    tokens.blood         Pal/pal(paper) night+paper, numer()/plural() (delegate to
                         curfew.model), fmt_* helpers
    prep.blood           digest, buckets, copy helpers, witness_rail_sub
    widgets.blood        chips, buttons, checkbox, treemap/tile_at (whole-word tile labels
                         via curfew.model.tile_label_lines, 2-line wrap on tall tiles,
                         short-tile verdict fold, complete verdict word),
                         dot, btn, hairline, canvas tree
    state.blood          State, update, Startup/MCP modal state + plan requests, restart modal
                         state (open_restart_ask, do_restart_plan/apply), Memory selection
                         (selected_mem_app/proc), advice state, QA flags
    draw.blood           shell/rail (11 nav incl. Settings, Memory 3rd)/topbar/banners/palette
                         {11 entries + text filter}/uninstall/restore/disk-inspect overlays
    views_settings.blood Settings view (seven cards incl. 2.0.2 Witness, masked key, update card) + update modal; draw.blood rail conditional update notice (2.0.3); updates_ui.blood OpenUpdateNotice/update_notice_visible;
                         settings.blood/updates_ui.blood state helpers
    views.blood          Overview, Processes, Ports
    views2.blood         Disk, Sessions, Apps, Sweep
    views3.blood         Startup, MCP views + inspectors, info_box, startup_state_cell
    views4.blood         Memory view: pressure state, 4 metric cards, selected-app inspector
                         (two-column facts|processes at narrow widths) + the AI alternatives
                         card (`advice_card`, beside the inspector at wide / under it at
                         narrow) right after the metrics, then memory atlas, history panel,
                         top apps, top processes with Restart column
    modals.blood         Startup action modal + MCP uninstall modal + restart preview/refusal/
                         outcome modal (plan, protected state with Close only, scrolling body
                         with pinned footer, row-estimate scroll hint)
    load.blood           QA fixture loaders (fixtures/startup, fixtures/mcp, QA MCP home,
                         fixtures/memory + history case, restart fixture snapshot, advice
                         fixture/QA doc), Startup/MCP plan requests and apply calls,
                         load_memory, do_restart_plan/apply, advice requests
    main.blood
scripts/
  package-app.sh         build + assemble + ad-hoc sign + --install
  make-dmg.sh            build/package app, stage with /Applications symlink, UDZO DMG + sha256, verify mount
  Info.plist             bundle template (dev.curfew.app, 2.0.0, 14.0)
  Curfew.icns            generated 10-image icon set (crescent + dot mark; 87,324 B)
  make-icon.py           reproducible icon generator (same geometry as paint_logo)
tests/                   36 files: 32 *_tests.blood modules + helpers.blood, package.blood,
                         advice_cli_e2e.py, cli_failure_e2e.py, settings_cli_e2e.py,
                         updates_cli_e2e.py; 298 tests total (… rules, disk, apps, collector,
                         exec, mcp, mcp_exec, startup, startup_exec, startup_mcp_view, memory,
                         memory_view, restart, advice, palette, tile_label, settings,
                         settings_ui, updates, updates_client, updates_install, action_golden,
                         property, lifecycle, why, all, sanitize, witness, golden, ui_wiring)
fixtures/                corpora + goldens (scan, why, all, apps, startup, mcp, memory,
                         memory_history, advice, restart app/service/refused, action docs) +
                         fixtures/updates (release JSON, fake dmg/sha, localhost stub)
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

### 4.1 Startup collector (`curfew.scan/startup.blood`, N0)

- **One bounded pass** (`capture: 248 ms` measured on the owner's Mac, N0 Evidence):
  `/bin/launchctl list` + `print-disabled` (+ `print gui/<uid>/<label>` for up to
  `PRINT_CAP` 140 labels), one batched `/usr/bin/plutil -convert json` for every plist,
  `/bin/ps`, `/usr/sbin/lsof -iTCP -sTCP:LISTEN`, `/usr/bin/osascript` for System Events
  login items. Every subprocess is `std.sys.timeout`-bounded; any failure becomes a collector
  error or a per-item note, never a panic.
- **Roots:** `~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons`
  (`StartupRoots` lets tests point `/Library`/`/System` at a TempDir; production uses the
  real paths). Labels in `launchctl list` with no local plist become `unregistered`;
  `com.apple.*` / `application.com.apple.*` labels with no local plist are counted as
  Apple-hidden and never shown.
- **Program-target resolution** (`startup_target_ok`): resolves `ProgramArguments[0]` plus
  the script target behind `/bin/bash`, `zsh -lc`, `/usr/bin/osascript -l JavaScript -e …`,
  `node`, `python3`; inline `-e`/`-c` payloads are display-redacted (`…(N bytes redacted)`).
- **`sfltool` is never invoked.** No source file names the binary except the BTM note text
  (`BTM.Available=false`, `BTM.SettingsURL=x-apple.systempreferences:com.apple.LoginItems-Settings.extension`);
  the test `startup safety: no sfltool command in startup sources` asserts the collector and
  action sources never spell it. Live counts on the owner's Mac (2026-12-23): 34 user
  agents (32 plists + 2 strays), 7 `/Library/LaunchAgents`, 11 `/Library/LaunchDaemons`,
  8 login items, 19 unregistered, 912 Apple hidden.
- **Redaction:** `startup_redact_arg` masks values of secret-looking args; `EnvironmentVariables`
  are never read or emitted (KI-75 notes it is over-eager on `--author`).

### 4.2 MCP collector + config adapters (`curfew.scan/mcp.blood`, `mcp_edit.blood`, N2/N3)

- **Process side:** one `/bin/ps` + `/bin/launchctl list` snapshot (`capture: 30 ms` measured,
  N2 Evidence); `mcp_match_process` matches MCP argv/executable (subcommand `mcp`,
  `mcp_server.py`, `*mcp*.mjs`, `daemon-cli.mjs mcp`, `--od-mcp-managed`, or an exact config
  command/args) and rejects noise tokens (shell wrappers, Curfew's own `mcp` verb, browser
  `webmcp`, crashpad annotations, `tail …/mcp.log`). Parent ancestry is walked from the ps
  snapshot to attribute observed harnesses and launchd/app owners.
- **Config readers (read-only):** Hermes `~/.hermes/config.yaml` (`mcp_servers`), Codex
  `~/.codex/config.toml` (`[mcp_servers.*]`), OpenCode `~/.config/opencode/opencode.json`
  (`mcp`), Claude `~/.claude.json`/`~/.claude/settings.json`/project `.mcp.json`, omp
  `~/.omp/agent/mcp.json`, ZCode `~/.zcode/cli/config.json`; DSH has no parseable MCP
  config (`~/.dsh/profiles/*/package.json` plugin manifests + `cordis.yml`) and stays
  read-only/manual. Files are read with a 2 MiB bounded read (`read_regular_bounded`).
- **Redaction:** emitted fields are name, transport, command path, `mcp_redact_arg`-redacted
  args, URL **host only**, enabled. `env`/`env_vars`/API keys/`bearer_token_env_var`/URL
  queries never leave the adapter; a malformed JSON file yields `error: "malformed"` with no
  raw bytes. The fixture corpus carries synthetic `FAKE-*` secrets and the golden contains
  zero of them; `/tmp/n2-verify-live.json` grepped 0 for each secret token.
- **Edit adapters (`mcp_edit.blood`, N3):** `mcp_edit_remove(harness, text, name)` removes only
  the named entry (Hermes YAML entry + its `env:` block; Codex TOML `[mcp_servers.<name>]`
  plus nested `[mcp_servers.<name>.env]`; JSON members in Claude/omp/ZCode/OpenCode) and
  `mcp_edit_validate` re-parses the result and proves the entry is gone while unrelated keys,
  comments and indentation survive. Fail-closed: inline-flow YAML, multi-line TOML strings,
  `\uXXXX`-escaped JSON keys and DSH all return `ok:false` / `refused:edit-unsupported`
  (KI-80). The adapters contain no write/rename/remove calls — the exec layer does the write.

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

### 5.1 Startup actions (`curfew.exec/startup_actions.blood`, N1)

- **Doc:** `StartupActionDoc` (see §7.1) built by `startup_plan` (live: reads the plist through
  `StartupTools`, populates kind/scope/state/runs/last exit) or `startup_preview_from_item`
  (N4 pure fixture preview: same guards and command builder, no plist read, no tool, no
  journal). `startup_apply` = guards → journal intent → act → verify → journal outcome;
  `startup_restore_plan/apply` handles quarantine restore by qid or `startup:restore:<qid>`.
- **Runners:** `StartupTools` is a provided interface (`/bin/launchctl`, `/usr/bin/osascript`,
  `/bin/ps` reads) so tests inject `SimStartupTools` (TempDir only; no real launchctl or
  System Events call is possible in the suite). `StartupRoots` points `/Library`/`/System` at
  a TempDir.
- **Journal:** intents/outcomes with `action` ∈ `Disable|Enable|Quarantine|LoginRemove|Restore`,
  entry ids `startup:<verb>:<target>` and `startup:restore:<qid>`; the plan JSON is embedded in
  the record (`journal.blood`). Unreadable journal → `journal-unreadable`, nothing mutated.
  No crash-intent replay (KI-73).
- **Quarantine:** `<store>/quarantine/<date>/<qid>/payload/0_<basename>` + `manifest.json` +
  `startup.json` (restore decision: optional bootstrap, old facts); bytes and POSIX mode
  preserved on the same volume (KI-72); metadata files are not 0600 (KI-74). `remove_tree_no_follow`
  is never used on a plist.
- **Guards/refusals:** uid 0, self/ancestor, Apple, Hermes, `/Library` admin, unregistered,
  not found, symlink/`..` path escape, plist parse error, label mismatch, invalid label,
  invalid login name, wrong kind, Apple-event denied (list or delete), `--dry-run --yes`,
  `--fixtures` on an action. A failed bootout/bootstrap rolls back the paired command and
  records `verified=false`.

### 5.2 MCP uninstall / restore (`curfew.exec/mcp_actions.blood`, N3)

- **Doc:** `McpActionDoc` (`mcp_uninstall_plan` / `mcp_uninstall_apply`, `mcp_restore_plan` /
  `mcp_restore_apply`). Selection: `--from <harness>` (repeatable) / `--all` over the harnesses
  that reference the server (config ∪ observed), `--stop` for the Orphaned case; a shared
  server with no selector refuses `refused:select-harness`.
- **Run order (uninstall):** guards → journal intent → whole-file config backup (0600) into
  `<store>/mcp-quarantine/<date>/<qid>/configs/<idx>_<basename>` (0700 dirs) → `mcp.json` meta
  → optional install-dir move (`install/<name>`) → per-config edit via `mcp_edit_remove` +
  `mcp_edit_validate` + atomic replace (rollback of already-edited configs on failure) →
  per-pid `/bin/ps -ww -o command= -p <pid>` identity check then `/bin/kill -TERM <pid>` →
  poll up to 10 × 500 ms → journal outcome (`uninstalled`, `partial:still-running`,
  `partial:pid-identity`, `partial:kill-failed`, `failed:config-edit`). No `-KILL`/`-9` and no
  `Process.kill` exists in the layer (asserted by a source-grep test); no harness restart.
- **Quarantine layout** (deliberately separate from the sweep `quarantine/` tree):
  `<store>/mcp-quarantine/<date>/<qid>/{configs/0_<basename>, install/<name>, mcp.json, restored}`.
  `curfew restore <qid>` (sweep) therefore cannot pick up an MCP entry. Journal actions are
  `McpUninstall` / `McpRestore`, entry ids `mcp:uninstall:<qid>` / `mcp:restore:<qid>`
  (restore accepts the bare or prefixed id). An orphan `--stop` writes no quarantine and no
  qid; restore then reports `failed:missing-quarantine` (exit 5).
- **Install-dir boundary:** only `~/.local/share/<tool>/<version>` where `<version>` contains a
  digit and only `[A-Za-z0-9._-]`, is a real directory (lstat Dir, `resolve_live` identical),
  and the command path continues below it; everything else is a warning-level skip; only
  symlinked/`..` candidates refuse `refused:path-escape`, and only with
  `--quarantine-install`.
- **Restore:** `mcp_restore_prepare` verifies every live config's hash equals the recorded
  post-uninstall hash **before** writing anything (`refused:config-changed`, atomic), restores
  bytes + original mode, moves the install dir back, writes `restored` + `RestoredAt`; a second
  restore is `already-restored`. Marker write failure after a successful restore is not
  resumable (KI-79).
- **Backups can contain secrets** (whole-file copies, mode 0600, 0700 dir) and are never
  printed or serialized into the doc/journal; a test greps doc JSON, plan JSON, journal text,
  `mcp.json` and rendered text for the synthetic secrets (0 matches).

### 5.3 Restart app / service (`curfew.exec/restart.blood`, M3)

- **Doc:** `RestartActionDoc` (see §7.1) from `restart_plan` (dry-run; guards + the live
  snapshot, no command, no journal write) or `restart_apply` (guards → journal `intent` →
  act → verify → journal `outcome`). `Kind` is `app` or `service`; `QID` is always `""` and
  `Reversible`/`ReversibleBy` always false — a restart is not restorable and has no restore
  entry.
- **Targets:** `restart app <bundle-id | name | bundle path>` resolves to exactly one running
  app (name ambiguity → `refused:multiple-matches`, never a guess); `restart service <label>`
  resolves to a running job in `gui/<uid>/<label>`. A metadata-less bundle (KI-99) refuses
  `refused:no-bundle-id`; a standalone process has no target kind at all.
- **App act + verify:** `/usr/bin/osascript -e 'tell application id "<bundle>" to quit'` →
  poll every 250 ms up to **8 s** (`RST_QUIT_WAIT_SECS`) for every old PID to leave the table
  → `/usr/bin/open -a "<bundle path>"` → poll up to **10 s** (`RST_OPEN_WAIT_SECS`) for a PID
  under the bundle that is not in the old set → best-effort RSS sample 3 s after reopen
  (`RST_RSS_SAMPLE_MS`). Any old PID still alive → `refused:still-running`, app left running;
  Apple Events/TCC denial → `refused:apple-event-denied`; quit/open failures →
  `failed:quit(exit N)` / `failed:open(exit N)`; no new PID → `failed:no-new-pid` (never
  claimed as restarted). **There is no `SIGKILL`, `force-kill` or `Process.kill` in this
  layer** (asserted by a source-safety test).
- **Service act + verify:** `/bin/launchctl kickstart -k gui/<uid>/<label>` → poll up to
  **8 s** (`RST_KICK_WAIT_SECS`) for a new PID (or the job loaded with no running PID →
  `restarted:service-idle`, recorded loaded-not-running); a no-op → `refused:still-running`;
  denial → `refused:permission-denied`; other failure → `failed:kickstart(exit N)`. No
  `sudo`, no `/Library/LaunchDaemons`, no `bootstrap`/`bootout`.
- **Guards (before any command):** `refused:root-not-allowed` (caller uid 0 or a target pid
  owned by root), `refused:invalid-target`, `refused:invalid-bundle-id`,
  `refused:no-bundle-id`, `refused:valid-label`/`refused:invalid-label`,
  `refused:snapshot-unavailable`, `refused:not-found`, `refused:multiple-matches`,
  `refused:bundle-missing` (live only), `refused:protected-curfew-self` (Curfew,
  `dev.curfew.app`, this process/bundle), `refused:protected-ancestor` (any target pid in
  Curfew's ancestor chain), `refused:protected-system` (`/System/Applications`,
  `/System/Library`), `refused:protected-apple` (`com.apple.*` and Finder, Dock,
  WindowServer, SystemUIServer, Control Center, Notification Center, loginwindow),
  `refused:protected-hermes` (service labels `ai.hermes.*` / `com.nousresearch.hermes*`),
  `refused:app-managed` (`application.*` labels, or a launchd pid inside an app bundle),
  `refused:not-running`, `refused:identity-mismatch`, `refused:not-user-domain`. Hermes Agent
  as an *app* is allowed only when it is **not** an ancestor, with the explicit warning that
  quitting ends the Hermes conversations/gateway renderer and that `ai.hermes.gateway` is
  never restarted; under an agent-launched Curfew it is an ancestor →
  `refused:protected-ancestor`.
- **Journal:** `entry_id = restart:app:<bundle>` / `restart:service:<label>`, `action =
  Restart`, `seq` intent then `seq+1` outcome, `verified` on the outcome, the final doc
  embedded in the outcome plan. A guard refusal writes no journal line and runs no command; a
  dry-run writes nothing at all. Unreadable journal → `journal-unreadable` (exit 5).
- **UI guard vs exec guard:** the Memory view asks `restart_app_ui_block` /
  `restart_service_ui_block` first; a blocked row renders a disabled button and
  `No restart — <Word> (restart guard)`, and the preview modal opens in its protected state
  (`Protected — <reason>`, only `Close`, no Confirm). Exec-level refusals that the UI guard
  cannot reach are CLI/test-proven only (KI-114).
- **Runners / fixtures:** `RestartTools` is a provided interface (`run` bounded 5 s,
  `snap`, `sleep_ms`); tests inject `SimRestartTools` (a file-backed ps/launchctl/apps
  simulator — no real `osascript`, `open` or `launchctl` is reachable from the suite).
  `restart_fixture_snap` builds the preview from `<dir>/ps.txt` + `launchctl_list.txt` +
  `apps.txt` for QA captures (preview only; `do_restart_apply` is unreachable in fixture
  mode). Live `restart_plan` spawns one `/usr/bin/plutil` per candidate bundle (cap 32 —
  KI-116).
- **Real-machine status:** no real user app or service has been restarted. Evidence is the
  injected simulator suite, **one TempDir dummy Cocoa app** built with `xcrun swiftc` (the
  plan's `osacompile` applet did not stay resident on this host — KI-113) that opens, quits on
  the Apple Event and reopens, and read-only live dry-runs.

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

**Memory record (M1, `curfew.witness/mem.blood`).** Every tick appends one additional
`kind:"memory"` line right after the ancestry sample, into the same `YYYYMMDD.jsonl` under the
same 8 MiB cap and 7-day prune (`append_line`), and reports it in `SampleOut`
(`mem_appended/mem_capped/mem_ms/mem_err`) and in the `--json` doc. Record shape:
`{kind, ts, free_pct, swap_used, swap_total, apps:[{bundle, name, rss, procs, oldest}],
procs:[{pid, rss}], capture_ms}`; only the **top 12 apps and top 12 processes by RSS**
(`MEM_RECORD_TOP`) are kept, no path/command/env is stored, and the shared aggregation comes
from `curfew.memory` (`mem_record`, `aggregate_apps`) so the record and the live snapshot use
the same rules. Tools: `/usr/sbin/sysctl -n hw.memsize|hw.pagesize|vm.swapusage`,
`/usr/bin/memory_pressure -Q` (with `/usr/bin/vm_stat` only when it fails), and one
`/bin/ps -axo pid=,ppid=,uid=,rss=,etime=,time=,stat=,tty=,sess=,command= -ww`; bounded 2–3 s
(`mem_run_tool` / `mem_run_batch`), no launchctl, no network, no model, no root. Measured live
tick: `MemMs` 49–50 ms, 11,690 B record. A failed capture appends an empty record with no
error field (KI-104); the collectors duplicate the M0 wiring because `curfew.scan` already
depends on `curfew.witness` (KI-102).

`curfew witness [--interval SECS] [--once] [--json] [--store DIR]`: default interval 15 s
(validated 1..86400); `--once` samples one tick and exits 0 (ok) / 1 (sample failed) / 4
(invalid, including `--json` without `--once`); the loop runs until terminated.
`--json` prints `{ts, ok, error, appended, capped, file, bytes, samples, tracked, roots,
orphans, pruned_files, mem_appended, mem_capped, mem_ms, mem_err, ledger, status}`.

## 7. CLI and JSON contract (`curfew.cli`, entry `curfew.main`)

Usage (`packages/curfew.cli/main.blood`):

```
curfew scan [--json] [--fixtures DIR] [--fresh] [--store DIR]
curfew why [name] [--pid N]... [--port N]... [--file PATH]... [--app NAME]... [--exact]
           [--short|--tree|--warnings] [--json] [--fixtures DIR] [--store DIR]
curfew apps [--json] [--fixtures DIR] [--fresh] [--store DIR]
curfew memory [--json] [--top N] [--fixtures DIR] [--store DIR]
curfew restart app <bundle|name|path> [--dry-run|--yes] [--json] [--store DIR]
curfew restart service <label> [--dry-run|--yes] [--json] [--store DIR]
curfew advise <app> [--json] [--refresh] [--store DIR]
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
at `<DIR>/scan-cache.json`. `startup`/`mcp` take `--store DIR` for their journal/quarantine
root, and their actions take `--dry-run` (default) or `--yes`. `--help`/`-h` prints the
same usage block on stderr and exits 0 (any verb; no per-verb help text — KI-91).

Startup/MCP verbs (N0–N3, listed by `curfew --help`):

```text
curfew startup [--json] [--user|--system|--login|--review|--running] [--fixtures DIR] [--store DIR]
curfew startup disable|enable|quarantine <label> [--dry-run|--yes] [--json] [--store DIR]
curfew startup login-remove <name> [--dry-run|--yes] [--json] [--store DIR]
curfew startup restore <journal-id|qid> [--dry-run|--yes] [--json] [--store DIR]
curfew mcp [--json] [--running|--review|--idle] [--fixtures DIR] [--store DIR]
curfew mcp uninstall <server> [--from harness]... [--all] [--stop] [--quarantine-install]
                            [--dry-run|--yes] [--json] [--store DIR]
curfew mcp restore <qid|mcp:uninstall:<qid>> [--dry-run|--yes] [--json] [--store DIR]
```

`--all`/`--from`/`--stop`/`--quarantine-install` are rejected on any other verb (exit 4);
`--fixtures` is rejected on an action (exit 4); `--idle` is MCP-only and `--user/--system/
--login` are startup-only (`startup --idle` → 4).

Memory verbs (M0/M1/M3/M4):

```text
curfew memory [--json] [--top N] [--fixtures DIR] [--store DIR]
curfew restart app <bundle|name|path> [--dry-run|--yes] [--json] [--store DIR]
curfew restart service <label> [--dry-run|--yes] [--json] [--store DIR]
curfew advise <app> [--json] [--refresh] [--store DIR]
```

`--top` (memory only, `1..200`, default 10), `--refresh` (advise only) and the inventory/
selection flags are rejected on the other two verbs (exit 4); `--fixtures` is rejected on
`restart` and `advise`; `restart` defaults to dry-run (`--dry-run --yes` → 4); `advise` takes
exactly one positional target and is the only networked verb.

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
- `startup --json` → `StartupDoc` `{CapturedAt, Hostname, Version, Home, Counts, Summary,
  Filters, Items, BTM, Errors, Notes}`; `Counts` `{User, UserPlists, UserStray, SystemAgents,
  SystemDaemons, Login, Unregistered, AppleHidden, Total}`; `Summary` is the verdict
  histogram by verdict word; `Items[]` carry `Kind, Scope, PlistPath, Label, Name, Program,
  Args, Trigger, State, Loaded, Running, PID, RSSBytes, Runs, LastExit, Disabled, Owner,
  OwnerApp, BundleIDs, Holding{Processes, RSSBytes, Ports}, Verdict, Rule, Review, Warning,
  Notes, InspectOnly`; `BTM` `{Available, Note, SettingsURL}`. Golden:
  `fixtures/startup_contract.golden` (fixture corpus, 41 items, host-independent).
- `mcp --json` → `McpDoc` `{CapturedAt, Hostname, Version, Home, Counts, Harnesses, Servers,
  Errors, Notes}`; `Counts` `{Running, RunningServers, Servers, Harnesses, ConfigEntries,
  Shared, Review, Idle, AppManaged, InUse, ConfiguredIdle, RemoteIdle, Disabled, Orphaned,
  Broken}`; `Servers[]` carry `Name, Command, Args (redacted), Transport, Status, Rule,
  PIDs, RSSBytes, Ports, InstallSource, InstallDir, InstallBytes, UsedBy[] (harness, source,
  entry, enabled, pids, observed parents), Config refs (harness, path, entry, enabled),
  Warnings, Notes`. Golden: `fixtures/mcp_contract.golden` (fixture corpus; 0 `FAKE` matches).
- `startup <action> --json` → `StartupActionDoc` (see `FUNCTIONAL-SPECIFICATIONS.md` §8.2).
  Goldens: `fixtures/startup_action_disable_preview.golden`,
  `fixtures/startup_action_refused.golden` (pure N1 fixture preview over the N0 fixture
  inventory, fixed store root, no tool, no journal).
- `mcp uninstall|restore --json` → `McpActionDoc`. Goldens:
  `fixtures/mcp_action_uninstall_preview.golden`,
  `fixtures/mcp_action_uninstall_refused.golden`,
  `fixtures/mcp_action_restore_preview.golden`, produced by `tests/action_golden_tests.blood`
  from the N3 simulator (`SimMcpTools`, TempDir home/store) with the scratch base path, qid,
  date and FNV hashes normalized to `<base>`/`<qid>`/`<date>`/`<hash>`; backup `Bytes` is
  normalized to `<bytes>` because a fixture config names the scratch install dir, and the
  tests pin the real relation (`bytes == the config file size`) instead (KI-92). Regenerate
  with `CURFEW_WRITE_GOLDENS=1 blood test tests/action_golden_tests.blood` (never set in a
  normal run).
- `memory --json` → `MemoryDoc` (see `FUNCTIONAL-SPECIFICATIONS.md` §8.2): `CapturedAt,
  Hostname, Version, TotalRam, PageSize, Top, Pressure{State, FreePct, FreeSource,
  SwapUsedPct, Reasons}, Swap{Used, Total, Free}, Vm{Free, Active, Inactive, Wired,
  Compressor, Purgeable}, Apps[16 fields incl. Flags, RestartKind, RestartTarget, Protected],
  Processes[14 fields], Services[Label, Pid, Rss, Flags, RestartKind, RestartTarget,
  Protected], History{Available, Ready, Samples, WindowSecs, SpanSecs, LatestAgeSecs, Note},
  Totals{Processes, Apps, Services, Rss, Flagged}, Errors, Notes`. Goldens:
  `fixtures/memory_contract.golden` (no history, 6,469 B, `sha256 53bbd43e…`) and
  `fixtures/memory_history_contract.golden` (base fixture + `ready_growing.jsonl`, `mem.growing`
  on Aurora, `ad05c1ad…`), both byte-equal to the fixture CLI run modulo the fixture-dir path
  inside the `capture:` note. `Version` is still `2.0.0-memory-m0` (KI-107).
- `advise --json` → `AdviseDoc` `{App, BundleID, GeneratedAt, Model, Cached,
  Alternatives[{Name, Kind, Installed, Why, Tradeoff, Confidence}], Note, Error}`; `Kind` is
  the model's `system|installed|third_party`, `Installed`/system are re-derived locally from
  the installed-app scan, `Alternatives` is `[]` on every `unavailable:*`/`error:*` doc.
  Golden: `fixtures/advice_contract.golden`, produced from the localhost stub's `ok` reply
  (`fixtures/advice/stub_server.py` + `fixtures/advice/responses/*.json`: ok, bad_shape,
  malformed, too_many, empty_name, control_chars, huge, slow, http500, claimed_installed);
  no key, no path.
- `restart app|service --json` → `RestartActionDoc` `{Action, Mode, Target, Kind, App,
  BundleID, Path, Version, Label, Domain, PIDs, Count, Rss, OldestSecs, Commands, Warning,
  Warnings, Notes, Reversible, ReversibleBy, Refused, Refusal, Reason, Ok, Verified, Result,
  OldPIDs, NewPIDs, NewRss, QID, JournalID, Journal, Errors}`. Goldens:
  `fixtures/restart_app_preview.golden` (Aurora, `osascript` quit → `open -a`,
  `Mode: dry-run`, `Reversible: false`), `fixtures/restart_service_preview.golden`
  (`com.example.beacon-agent`, `launchctl kickstart -k gui/501/…`),
  `fixtures/restart_refused.golden` (`ai.hermes.gateway` → `refused:protected-hermes`,
  `Commands: []`, `Journal: /nonexistent/store/journal.jsonl`). Apply outcomes (`Done`,
  `Refused: still-running`, failed quit/open/no-new-pid, `restarted:service-idle`) are pinned
  by `tests/restart_tests.blood` with `SimRestartTools`, not by a golden (KI-117).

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
| `startup` | 0 clean; 1 review items or collector errors; 2 no filter matches; 4 invalid flags / unknown filter; 5 fixture dir missing |
| `startup disable\|enable\|quarantine\|login-remove\|restore` | 0 dry-run / ok; 1 failed; 2 not-found; 3 apple-event-denied or permission-denied; 4 refusal / conflict / invalid (`--dry-run --yes`, `--fixtures` on an action, protected/admin/path-escape/parse/label/kind refusals); 5 journal-unreadable; 6 unregistered (inspect only) |
| `mcp` | 0 clean; 1 review items or collector errors; 2 no filter matches; 4 invalid flags / unknown filter; 5 fixture dir missing |
| `mcp uninstall\|restore` | 0 dry-run / applied / verified / already-restored; 1 partial (`partial:still-running`, `partial:pid-identity`, `partial:kill-failed`) or `failed:*`; 2 `refused:not-found`; 3 `refused:permission-denied`; 4 other refusals/conflicts; 5 journal/quarantine IO (`journal-unreadable`, `failed:quarantine-dir-mode`, `failed:missing-quarantine`) |
| `memory` | 0 green pressure, no `mem.*` flag, no collector error; 1 pressure amber/red or any `mem.*` flag in the full (uncapped) set or a collector error; 2 no processes captured; 4 invalid flags/usage (`--top` out of `1..200`, `--top` on another verb, `--refresh`, `--dry-run/--yes/--fresh`, positionals); 5 fixture dir missing |
| `advise` | 0 answer (fresh or cached); 2 target not a running app (nothing sent); 4 usage / ambiguous target / rejected flags; 5 provider or internal failure (`unavailable:*`, `error:*`) |
| `restart app\|service` | 0 dry-run preview or verified apply; 1 `failed:*` (`quit(exit N)`, `open(exit N)`, `no-new-pid`, `kickstart(exit N)`, `journal-intent-failed`, `journal-outcome-failed`); 2 `refused:not-found`; 3 `refused:apple-event-denied` / `refused:permission-denied`; 4 any other refusal (guards, `refused:still-running`, `refused:multiple-matches`, bad kind, empty target, `--dry-run --yes`, rejected flags); 5 `refused:snapshot-unavailable` / `journal-unreadable` |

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
- `curfew startup --json` (N0 live, `--store` TempDir): `capture: 248 ms` for one bounded
  pass (launchctl list/print-disabled/print batch, plutil batch, ps, lsof, osascript login
  items); `curfew mcp --json` (N2 live): `capture: 30 ms` (one ps + one launchctl list
  snapshot; config files read with a 2 MiB bounded read). Both are one-shot read-only
  collectors — no disk walk, no network, no `sfltool`.
- `curfew memory --json` (M0 live, `--store` TempDir): `capture: 50–53 ms` warm on the
  2nd/3rd run, `208 ms` on the first cold run (`capture:` note inside the doc; wall 0.06–0.07 s
  warm, 0.40 s first). One `/bin/ps` snapshot + `hw.memsize`/`hw.pagesize`/`vm.swapusage` +
  `memory_pressure -Q` (+ `vm_stat` only on failure) + `/bin/launchctl list` + `/usr/bin/plutil`
  on running bundle Info.plist only — bounded, no root, no network, no model call, no disk walk.
  A witness tick's memory record adds `MemMs` 49–50 ms to the 0.110 s tick. Numbers are
  host-conditional (this Mac: 16 GB, 1,048,576 pages of 16 KB, 609–627 processes captured).

## 8. UI (`curfew.app`, `pkg/ui`)

`packages/curfew.app` builds the native window `Curfew — residue` (1280×880 default, min
1024×720, `ui.tokens` dark graphite/cobalt night + paper themes, 3 s tick, ⌘K palette with a
text filter, `⌘1`–`⌘9` = rail items 0–8, `⌘0` = item 9 and `⌘,` = item 10 in the 11-item order
(Overview, Processes, **Memory**, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep,
**Settings**), `⌘⏎` Sweep, `⌘R` rescan, `Esc` close). The palette overlay re-declares `Esc`/`⌘K`/`⌘1`–`⌘0`/`⌘⏎` in its own
scope and each modal declares its own `Esc` (KI-67); Startup/MCP own printable keys for
their local search while no overlay is open. Tick auto-refresh (KI-16 resolved):
the real app receives `Tick` messages every 3 s and pauses while the window is unfocused
(expected; verified with the screen locked); while focused/loaded, 10 ticks (~30 s) set
`want_scan`, which `drive()` fulfils on the next `Runner.next` return, and the interval
doubles up to 40 ticks (~120 s); `Rescan` resets it. A focused probe (same binary with
`WindowInfo` forced to focused) showed scan start/done at tick 10 and interval 20. Views: `Overview`, `Processes`, `Memory`, `Ports`,
`Disk`, `Sessions`, `Startup`, `MCP`, `Apps`, `Sweep`. Detail inspectors show Why-It-Exists chain, Source,
launchd label/domain/keep-alive/trigger, Logs, Warnings, file holders, rule/rebuild cost,
uninstall preview (`Available in M4` replaced by the wired preview → confirm in M4b),
witness events and ledger. The `Sweep`/`Uninstall`/`Reap`/`Restore` flows call
`curfew.exec` only after an explicit preview + Confirm; the Memory restart button calls
`restart_plan`/`restart_apply` only from the preview modal's Confirm; no automatic action
exists. The app
calls `chdir($HOME)` before scanning (belt-and-braces for KI-15). Settings (2.0.1; Witness card added 2.0.2; rail update notice 2.0.3):
`views_settings.blood` renders seven cards (Appearance, Background refresh, AI alternatives,
Updates, Protection, About) + the update modal; masked key field with Show/Hide; labeled
On/Off toggles; fields take printable keys while focused; update source is the read-only
GitHub chip. Store additions: `<store>/settings.json` (0600 atomic), `<store>/updates/<v>/`,
`staged/`, `previous/`, `update-log.jsonl`. Keychain service `dev.curfew.app.advisor`,
account `api-key`. All overlay backdrops paint `p.scrim` (KI-134 root fix).

Env overrides (read from `packages/curfew.app/main.blood`):

- Capture/QA: `CURFEW_THEME=paper`,
  `CURFEW_VIEW=processes|memory|ports|disk|sessions|startup|mcp|apps|sweep`,
  `CURFEW_DRILL=<bucket key>`, `CURFEW_SIZE=<W>x<H>`.
- Fixture dirs (read whenever the dir exists, absent → real collector / built-in fixture doc):
  `CURFEW_STARTUP_FIXTURES`, `CURFEW_MCP_FIXTURES`, `CURFEW_MEMORY_FIXTURES`,
  `CURFEW_MEMORY_HISTORY` (`none` | `[a-z0-9_]+` → `history/<case>.jsonl` of the whitelist |
  empty → `<dir>/witness_samples.jsonl`), `CURFEW_ADVICE_FIXTURES`.
- QA store surface: `CURFEW_STORE` (TempDir store root), `CURFEW_FIXTURES` (fixture corpus).
  `CURFEW_QA_SELECT`, `CURFEW_QA_PREVIEW`, `CURFEW_QA_APPLY`, `CURFEW_QA_UNINSTALL`,
  `CURFEW_QA_UNINSTALL_CONFIRM`, `CURFEW_QA_RESTORE`, `CURFEW_QA_RESTORE_CONFIRM`,
  `CURFEW_QA_LIVE_REAP` drive the same `on()` messages as clicks and are honored **only when
  both `CURFEW_FIXTURES` and `CURFEW_STORE` are set** (KI-31). The same block holds the N4
  Startup/MCP flags (§8.2) and the M2–M4 Memory flags: `CURFEW_QA_MEM_APP` /
  `CURFEW_QA_MEM_PROC` (row index selection), `CURFEW_QA_RESTART` (`app:<bundle id>` or
  `service:<label>` — opens the restart preview modal from the fixture snapshot; preview only,
  apply never runs in QA), `CURFEW_QA_ADVICE` (`fixture|cached|none|error|loading` — the
  advice card rendered in that state without a click). A fixture corpus is static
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
   (`scripts/Curfew.icns`, 87,324 B; crescent + dot matching the in-app rail logo) + `Contents/Info.plist` rendered from `scripts/Info.plist`
   (`CFBundleIdentifier=dev.curfew.app`, `CFBundleShortVersionString=2.0.0`,
   `CFBundleVersion=<git short HEAD>`, `LSMinimumSystemVersion=14.0`, high-res);
3. ad-hoc signs (`codesign --force --deep --sign -`) and strictly verifies; prints binary and
   icon sha256;

`scripts/make-dmg.sh [--out DIR] [--no-build]` wraps `package-app.sh`, stages `Curfew.app` +
an `/Applications` symlink, creates `build/Curfew-2.0.0.dmg` (UDZO, HFS+), attaches it
read-only to verify the bundle id/version/signature, detaches it, and writes
`Curfew-2.0.0.dmg.sha256`. Releases are cut from signed tags (`v2.0.0`) on both
GitHub and Gitea with the DMG attached (`docs/releases/v2.0.0.md`).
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
No root, no network, no notarization. **M5d (2026-12-24):** repackaged and installed the
memory-relief build with `sh scripts/package-app.sh --install` from `2443ed4` — installed
`~/Applications/Curfew.app` reports `dev.curfew.app` / 2.0.0 (`CFBundleVersion` `2443ed4`),
`codesign --verify --deep --strict` exit 0 (ad-hoc), binary sha256 `20c96f6e…78c5`; the
legacy bundle still has its Nov 30 2026 mtime, id `dev.curfew.menubar`, 0.2.1 and sha256
`f7e3d0f7…50ae`; the previous v2 bundle was moved aside to `build/Curfew-prev.app`.

### 8.2 Startup and MCP views, modals and QA (N4 / N5a)

- **Nav/palette (`curfew.model/palette.blood`)**: **11 items** in rail order (Overview,
  Processes, **Memory**, Ports, Disk, Sessions, **Startup**, **MCP**, Apps, Sweep, **Settings**)
  with `⌘1…⌘9`, `⌘0`, `⌘,` and the same 11 `⌘K` entries (`⌘3` Memory, `⌘6` Startup, `⌘7` MCP,
  `⌘,` Settings).
  `tests/palette_tests.blood` pins names and key bindings; `palette_type/backspace/fold/
  match/filter` (the overlay text filter, `052e715`) are unit-tested there too.
- **Startup view (`views3.blood`)**: metrics, 7 filter chips, local search
  (`curfew.model.startup_view_indices`), inventory table (`startup_state_cell`), inspector,
  actions gated by `curfew.app.startup_can_act`, header `Open Login Items settings` button (N5b) + BTM note in the inspector.
- **MCP view (`views3.blood`)**: metrics, 6 filter chips, local search
  (`curfew.model.mcp_view_indices`), server table with source-coded harness chips
  (`cfg`/`obs`/`cfg+obs`), inspector, review/unused panel (Configured idle listed apart and
  labelled *not unused*), `Uninstall MCP…` only for non-app-managed entries.
- **Modals (`modals.blood`)**: the Startup action modal renders `StartupActionDoc`, the MCP
  uninstall modal renders `McpActionDoc`. Previews come from `startup_plan` /
  `startup_preview_from_item` (fixture) and `mcp_uninstall_plan`; the MCP modal re-plans when
  its signature (`mcp_modal_sig_of`) changes. `Commands` is rendered as numbered human plan
  steps, never a shell block (KI-78); `--stop`/no-`--no-stop` wording per KI-84; refusals show
  the code + reason with no enabled action; fixture mode disables confirm. Store paths are
  shortened with `pretty_any` (`<store>` / `~`).
- **N5a modal fit fixes**: both modal bodies are wrapped in `v.scroll(..., max_h:
  modal_body_cap(win_h, 190.0))` so the title row and the footer buttons stay inside the
  window at 1280×880 and 1024×768 (KI-87; at 1024 the fold can slice the next body line — KI-93); the row estimate (`startup_body_rows` /
  `mcp_body_rows`, 20 px line box) drives a hint line when the body is cut off. The Startup
  modal header takes kind/scope/state from the inventory item when the plan doc carries none
  (a refused preview) — never an invented `unloaded` — and a refused note wraps to 3 lines
  (KI-88). Scroll position resets when the preview re-plans (KI-90).
- **QA / capture overrides** (only with `CURFEW_FIXTURES` + `CURFEW_STORE`):
  `CURFEW_STARTUP_FIXTURES`, `CURFEW_MCP_FIXTURES`, `CURFEW_QA_TARGET`,
  `CURFEW_QA_MODAL` (`startup-disable|startup-enable|startup-quarantine|startup-login-remove|mcp-uninstall`),
  `CURFEW_QA_FROM`, `CURFEW_QA_INSTALL_QUARANTINE`, `CURFEW_QA_STOP`, `CURFEW_QA_MCP_HOME`.
  `load.blood` seeds a TempDir QA home from `fixtures/mcp/config` with `/Users/owner`
  rewritten to that home and `exists.txt` paths as empty placeholders
  (`collect_mcp_fixture_home` + `mcp_configs_live_with_exists`), so captures never read the
  host `/Applications` or `$HOME`. Fixture mode never applies (`do_*_apply` is reachable only
  outside fixture mode).
- **Capture matrix**: the N4/N5a set is 9 views × {night, paper} × {1280×880, 1024×768} = 36
  view captures, plus 11 modal captures = **47** files in
  `~/.hermes/profiles/builder/cache/scratch/n4/`; `capture_n4.py` writes `provenance.json`
  (window id/bounds, env, corpus md5) per capture. That set predates the 10-item shell: the
  M2 set (`scratch/m2/`, 40 views + 8 Memory state controls), the M3 set (`scratch/m3/`, 13
  captures incl. the restart modals) and the M4 set (`scratch/m4/`, 13 captures incl. the
  advice card states) and the M4 Settings set (`scratch/m4s/`: 44 views for the 11-view shell
  + 24 Settings/update states + the scrolled-About capture; verdicts in
  `docs/plans/mockups/2026-12-24-settings-and-updates/verdicts-2026-12-24.md`) are recorded in
  `DESIGN.md` §10. The **final M5 recapture**
  (`scratch/m5/`, 10 views × 2 themes × 2 sizes + 26 state/modal controls) was recaptured
  after the M5c polish (whole-word treemap labels, Memory inspector/advice card after the
  metrics) and is recorded in `docs/plans/2026-12-23-memory-relief.md` under
  `Evidence — M5` / `Evidence — M5c`.

### 8.3 Memory view, restart modals, advisor card and QA (M2 / M3 / M4)

- **Memory view (`views4.blood`)**: hero title + pressure state word with the rule reason,
  4 metric cards (physical, summed app memory, swap used, free % + source), then the
  selected-app inspector and the AI alternatives card (wide: inspector beside the card;
  narrow: inspector then card; the inspector lays facts and its processes out in two
  columns when `iw >= 600`), then the memory atlas bar + legend + independence note, the
  Memory history panel (headline + `Available · Ready · Samples · Span · LatestAge ·
  Window` line + note), top apps (display cap 5, state chip + `mem.growing` line, flags
  note, RSS caveat) and top processes (display cap 5) with a `Restart` column
  (`Restart app…` / `Restart service…` / `Inspect only` / the block word). The inspector
  carries path/version, protected notice, trend line, restart-path metadata, wrapped flags,
  `Inspect in Processes`, the restart affordance and the app's top processes. Pure
  derivations live in `curfew.memory/view.blood` (including the layout decision
  `mem_view_advice_beside_inspector` / `mem_view_layout_order`; `tests/memory_view_tests.blood`);
  `views4` itself holds copy/layout only and a source-safety test asserts it calls no exec
  planner/apply/FS/process (source-safety, because the test workspace has no
  `curfew.app`/`ui` dependency — KI-18).
- **Memory data load (`load.blood`, `main.blood`)**: `load_memory` in fixture mode uses
  `collect_memory_fixture` + `read_memory_history_selection` (empty selection →
  `<dir>/witness_samples.jsonl`, `none` → no history, whitelisted `[a-z0-9_]+` →
  `<dir>/history/<case>.jsonl`, anything else → no history, no traversal); in live mode
  `collect_memory` + `read_memory_history_dir(<store>/witness, captured_at)`. An absent
  fixture dir yields an empty `MemoryCapture` with an explicit note (no invented numbers).
  `want_memory_load` is set after each scan and in `drive`.
- **Restart modal (`modals.blood`, `state.blood`, `load.blood`)**: `MsgKind.RestartAskApp /
  RestartAskProc / RestartConfirm`; `open_restart_ask` computes the UI block first
  (`restart_app_ui_block` / `restart_service_ui_block`) and opens the modal either with the
  plan request or in its protected state (`Protected — <reason>`, single `Close`, no Confirm);
  `do_restart_plan` builds the preview from the QA fixture snapshot (`restart_fixture_snap`)
  or with `LiveRestartTools`; `do_restart_apply` is reachable only outside fixture mode.
  The apply → outcome rendering in the modal is not exercised headlessly (KI-117), and the
  exec `refused:…` branch has no fixture capture because the UI guard blocks those targets
  first (KI-114).
- **Advisor card (`views4.blood:advice_card`, `state.blood`, `load.blood`, `curfew.advise`)**:
  the button sends `AdviceAsk` (idle) or `AdviceRegenerate` (after any state) — one explicit
  request or cache read via `curfew.advise.advise_run`; the card renders `idle` /
  `loading` (`Asking the configured model…`, no rows) / `result` / `cached` /
  `unavailable` / `error` (`nothing was fabricated`), the provenance and model lines, the
  `sees only:` / `never:` lines (`ADV_NOTE_SEES` / `ADV_NOTE_NEVER`, asserted by
  `tests/advice_tests.blood`) and `advisory only — no install, no settings change, no
  restart; rules stay authoritative`. There is no install control, no URL and no command in
  the card, and it never replaces or gates the restart button. `CURFEW_QA_ADVICE` renders a
  state without a click; `advise_fixture_doc` reads `<CURFEW_ADVICE_FIXTURES>/<case>.json`
  when present and otherwise returns the built-in deterministic fixture document
  (`advise_qa_doc`: `fixture`/`cached` = Safari System 55% + Orion + LibreWolf, `none` =
  `unavailable:no-api-key`, `error` = `error:bad-shape`, `loading` = request in flight).
  Cache: `<store>/advice/<64-hex>.json` (BLAKE3 of app + bundle + version + 256 MiB RSS
  bucket + 4-process bucket + model), TTL 7 days (`ADV_TTL_SECS`), `--refresh`/`Regenerate`
  bypasses the read and rewrites the entry, errors never write (KI-122).
- **Transport (KI-121)**: the HTTP request runs in a bounded `/usr/bin/python3`
  stdlib-`urllib` child (`ADV_STUB_PY`, 18 s of the 20 s budget); the key is passed only in
  the child's environment and the payload only on its stdin, never printed, journalled or
  cached. `CURFEW_ADVISOR_URL` can point at the localhost stub (`fixtures/advice/
  stub_server.py`); there is no other HTTP client in the tree.
- **Capture provenance**: every M2/M3/M4 capture run used `CURFEW_FIXTURES=<repo>/fixtures`,
  `CURFEW_MEMORY_FIXTURES=<repo>/fixtures/memory`, `CURFEW_MEMORY_HISTORY=none|ready_growing|
  two_samples|below_threshold`, `CURFEW_STORE=<TempDir>`, `CURFEW_QA_MCP_HOME=<TempDir>`,
  `CURFEW_QA_MEM_APP=0`, `CURFEW_QA_ADVICE=fixture|cached|none|error|loading` and printed
  `entries: 0` for the TempDir store plus `real_store_equal: True` (real
  `~/Library/Application Support/Curfew/v2` unchanged). No apply flag, no witness loop, no
  network, no real app restarted.

## 9. Testing and verification

- `~/.blood/bin/blood check` → `ok: check`.
- `~/.blood/bin/blood test` → **298 tests** (`ok listed=0 picked=298 executed=209 passed=298
  failed=0 skipped=0 refused=0 cached=97`, 2026-12-24 after the Settings/updates UI) — growth: 259 at M5n → **263** (M0 settings model) → **283** (M1 settings wiring/advice/CLI) → **289** (M2/M3 update check/download/install tests) → **296** (M4 palette 11, settings_ui); earlier growth: 189 at
  `b1dbb22` → **206** (M0: 15 `memory_tests` + 1 KI-101 regression test) → **215** (M1: +7
  memory, +2 witness) → **221** (M2: +6 `memory_view_tests`) → **230** (M3: +9
  `restart_tests`) → **238** (M4: +8 `advice_tests`) → **242** (M5a: +4 golden tests in
  `action_golden_tests` for `restart_app_preview`, `restart_service_preview`, `restart_refused`
  and `advice_contract`) → **250** (M5c: +7 `tile_label_tests`, +1 layout test in
  `memory_view_tests`) → **252** (M5c review fix: +1 `numer`/`plural` `-es` test and +1
  inspector-copy guard in `memory_view_tests`) → **253** (M5e: +1 app-brand source/copy guard
  in `startup_mcp_view_tests`) → **256** (M5f: +3 `ui_wiring_tests`: named nav destinations,
  PreviewSweep wiring, Inspect overlay) → **258** (M5i: +2 apps tests: activity fallback labels
  and `parse_stat_mtimes`) → **259** (M5j: +1 exec test for uninstall residue roots). Per-file `^test ` counts:
  `memory_tests` 22, `restart_tests` 9, `advice_tests` 8, `memory_view_tests` 9,
  `tile_label_tests` 7, `witness_tests` 9, `palette_tests` 8, `collector_tests` 23, `why_tests` 22, `all_tests` 14,
  `exec_tests` 13, `mcp_exec_tests` 13, `startup_tests` 13, `startup_exec_tests` 13,
  `mcp_tests` 12, `rules_tests` 9, `action_golden_tests` 9, `sanitize_tests` 8,
  `startup_mcp_view_tests` 8, `disk_tests` 7, `apps_tests` 5, `property_tests` 4,
  `exec_property_tests` 3, `golden_tests` 3, `lifecycle_tests` 1. Memory additions by file:
  `memory_tests` (M0 fixture golden/round trip/structure, app+process+service rows, pressure
  green/amber/red boundaries and reasons, `vm_stat` proxy fallback and both-unavailable
  `FreePct: null`, flag thresholds by bytes and percent, `mem_growing` rule, app mapping,
  top caps + totals, exit matrix, source safety; M1 history fixtures, loader, rules, record
  bounds/sanitize, flag/exit, property), `memory_view_tests` (M2 fixture pressure/state line/
  metrics/atlas/app state/restart path/history phases/process rows, ready vs
  below_threshold vs missing_app growing, not-ready cases never Growing, history selection
  whitelist, empty fixture error snapshot, source safety), `restart_tests` (M3
  `SimRestartTools` file-backed simulator, guard matrix apps + services, fixture
  snapshot/meta, dry-run no journal, graceful apply verified, still-running timeout, Apple
  Events denial/quit-fail/open-fail/no-new-pid, service kickstart new-pid/idle/still-running/
  denied/failed/guard-refusal-no-journal, PID-reuse + unreadable journal, source safety),
  `advice_tests` (M4 stub-server only: payload redaction, strict reply parse, installed/system
  tagging, cache hit/miss/refresh, unavailable/error states, exit code, source safety).
  `tests/advice_cli_e2e.py` (28 checks, localhost stub + TempDir `--store`, `HOME` emptied
  for the no-key case) is the CLI e2e script. Startup/MCP additions by file: `startup_tests` (N0 fixture
  golden/counts/verdict precedence/parsers/login items/redaction/filters/exit matrix/no
  sfltool/live read-only `--store`), `startup_exec_tests` (N1 guards, dry-run, apply/rollback,
  quarantine round trip, login-remove, exit matrix, no sfltool), `mcp_tests` (N2 fixture
  golden/counts/adapters/parsers/redaction/grouping/attribution/status precedence/filters/
  exit matrix/no write/no network), `mcp_exec_tests` (N3 adapters, dry-run, apply, shared
  selection, guards, orphan, pid identity/SIGTERM, install boundary, restore, rollback,
  secrets/store isolation, exit matrix/source safety), `startup_mcp_view_tests` + `palette_tests`
  (N4 view filters/search, fixture preview, QA-home capture, 9-item palette at N4, updated to
  10 items in M2), `action_golden_tests` (N5a S7: 5 JSON goldens for startup disable/refused
  and MCP uninstall/refused/restore action docs; M5a: 4 more — `restart_app_preview`,
  `restart_service_preview`, `restart_refused` and `advice_contract` → 9 total).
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
  `all_contract_*.golden`, `fixtures/apps_contract.golden`, `fixtures/startup/` +
  `fixtures/startup_contract.golden` (41 fixture items), `fixtures/mcp/` (config fixtures with
  synthetic `FAKE-*` secrets + `exists.txt`) + `fixtures/mcp_contract.golden`, the five
  action-doc goldens `fixtures/{startup,mcp}_action_*.golden`, `fixtures/memory/` (collector
  text corpus + `history/{ready_growing,below_threshold,missing_app,two_samples,three_short,
  one_sample,old_ignored,duplicate_newest}.jsonl`) + `fixtures/memory_contract.golden` +
  `fixtures/memory_history_contract.golden`, `fixtures/advice/` (`stub_server.py` +
  `responses/*.json`) + `fixtures/advice_contract.golden`, and the restart goldens
  `fixtures/restart_{app_preview,service_preview,refused}.golden`. `tests/golden_tests.blood`
  checks keys, evidence on every item, round-trip stability and the byte-identical golden scan.
- Builds: `blood build curfew.main -o build/curfew` (CLI) and `blood build curfew.app.main
  -o build/curfew-ui` (app). The installed app was repackaged in **M5d (2026-12-24)** from
  `2443ed4`: `sh scripts/package-app.sh --install` → `~/Applications/Curfew.app`
  (`dev.curfew.app`, `CFBundleShortVersionString` 2.0.0, `CFBundleVersion` `2443ed4`,
  `codesign --verify --deep --strict` exit 0; legacy `Curfew-legacy-0.2.1.app` untouched;
  Evidence M5d).
- **Not run on the real machine:** a real (non-fixture) `curfew sweep --yes` / uninstall /
  restore against the live Mac, a real restart of a user app or user service, and a real call
  to the owner's paid advisor provider. All mutation/restart/advisor evidence is fixtures, a
  TempDir store (`--store`), injected simulators, one TempDir dummy Cocoa app (restart) and
  the localhost stub (advisor), with the real `~/Library/Application Support/Curfew/v2`
  confirmed untouched afterward (`KI-25`, `KI-27`, `KI-113`, `KI-121`, M4a/M4b/M3/M4
  Evidence). A real scan may write `~/Library/Application Support/Curfew/scan-cache.json`
  (KI-13).
- Known issues: `docs/known-issues.md` (rows through **KI-125** after memory M5d; the ledger
  keeps every id, including fixed and accepted rows). No real startup item, login item, MCP
  config or MCP process was changed by any test or evidence run: startup/MCP mutation evidence is the
  TempDir simulators (`SimStartupTools`, `SimMcpTools`) plus read-only live **dry-runs**
  (N1/N3 Evidence) and one live read-only inventory run per collector (N0/N2); restart
  evidence is `SimRestartTools`, the one TempDir Swift dummy app and read-only dry-runs (M3
  Evidence). Memory/restart/advisor follow-ons KI-95..KI-122 are Low and accepted (the
  `vm_stat` proxy KI-96, the metadata-less bundle KI-99, the dummy-app tool deviation KI-113,
  the advice fold KI-118/KI-119, the `/usr/bin/python3` transport KI-121, the cache bucket
  KI-122). Open items include the cold-scan host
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
  or package-manager uninstall, no running-app uninstall, no automatic or background network
  path, no model verdicts, no `--env` dump, no process actions beyond reaping a
  guard-approved orphan, and (N5a) disable/enable/quarantine **user** LaunchAgents, remove
  login items via System Events, and uninstall/restore MCP config entries with a SIGTERM of
  the selected harness's pids. (M1–M4) the witness may append a bounded memory record
  (top 12 apps/procs, no path/command/env); `curfew memory` and the Memory view are
  read-only; `curfew restart app|service` and the Memory restart button are graceful only —
  no `SIGKILL`, no force-kill, no root, no `/Library/LaunchDaemons`, no service outside
  `gui/<uid>`, Hermes/Curfew/ancestor/system/Apple/app-managed targets refused, no restore
  entry for a restart (not reversible); `curfew advise` / the alternatives card is the only
  network call, on explicit request, advisory only, and it cannot install, change settings
  or authorize a restart.
- Never touches `~/.hermes/**` (runtime, cache), the Curfew store (except its own
  journal/quarantine/`mcp-quarantine`/cache/witness files), `/System`, `/usr`, `.git`, app
  bundles other than an eligible uninstall, the current session cwd subtree, `~/.ssh`, or
  write-held subtrees (read-only holders are advisory). `/Library` startup jobs and Apple
  system jobs are inspect-only (`Admin required` / `Protected`).
- Startup/MCP boundaries: Background Items (BTM) are not enumerated — `sfltool` is never
  invoked; DSH MCP config is read-only/manual (attribution from the observed parent only);
  no harness or gateway is restarted after a config edit; config edits go through the guarded
  adapters only (inline-flow YAML, multi-line TOML, `\uXXXX` JSON keys and relocated configs
  refuse rather than guess — KI-80/KI-81); install-dir quarantine only for a user-local
  versioned dir and never for project source, `/Applications`, system paths or the Hermes
  runtime; project source (`~/Projects/**`, `~/Developer/**`) is never deleted.
- Model fit: **rules-only for Startup/MCP and Memory** — no Jev, GLiDE, GLiNER, embeddings or
  LLM call in inventory, verdicts, statuses, memory pressure/flags, attribution, guards,
  uninstall, restore, restart or safety checks, and no runtime network in those paths. The
  recorded `wwjd` review (`docs/plans/2026-12-23-startup-mcp-visibility.md`)
  found 6/6 + 6/6 head agreement and still 0.51 on a guard-approved MCP uninstall — model
  output cannot authorize an action. The single documented exception is the explicit,
  on-demand, advisory-only AI-alternatives advisor (`curfew.advise`, `curfew advise`, the
  Memory inspector card): one redacted payload, strict reply schema, local
  installed/system re-tagging, 7-day cache, no install/settings/restart authority, and never
  called by a scan, a witness tick or an action. The shadow Jev heads remain off.
- Out of scope (plan): quiet-mode stopping, menubar item, notarization/distribution,
  model-driven actions, witr's multi-OS/container/root scope.


## Blood 0.0.28 build/root notes (2026-12-30)

- **Root package manifest:** repo-root `package.blood` (`name: curfew`, `entry:
  curfew.app.main`, `ffi: .Some { value: Ffi { symbols: ["getattrlistbulk", "chdir",
  "blood_ui_*"] } }`) with `allow_ffi: true` on the `curfew.app` and `curfew.cli` workspace
  edges; every Dep edge leading to an FFI package (`curfew.scan`/`curfew.exec`) carries
  `allow_ffi: true`, and `tests/package.blood` lists `curfew.app` directly.
- **Two program entries:** `curfew.app.main` in `packages/curfew.app`; `curfew.main` is a thin
  root wrapper in `packages/curfew.app/cli_root.blood` calling `curfew.cli.cli_main()` (the
  former CLI `main`), with `packages/curfew.cli/package.blood` as a library (no `entry`).
- **0.0.28 capability rules:** program-root `needs` list only defaulted `std.sys` services; extern
  services (`AppSys`, `ui.WindowHost`, `fsmeta.Sys`) and `std.tasks.Tasks` are provided in
  the body; helpers that provide host layers declare matching `needs`.
- **Upgrade rewrites:** `package.lock` pins ui/abi/ui.*/verify v0.0.28 (`color`, `gpu`, `motion`);
  `blood rewrite --to 0.0.28 --from 0.0.19` changed `ui.app.Size` → `ui.Size` (2 lines); 12
  `.pid()` sites are `std.sys.Process.pid()` (no `UnixPeer` callers) — no behavior change.
- **UI capture matrix:** 44 cells recaptured on 0.0.28; all differ from 0.0.19 by 2.07–5.47%
  pixels (text rasterization/word-splitting); vision-read PASS; see
  `docs/plans/mockups/2026-12-30-blood-0.0.28/`.

## Plasma library adoption (2.0.6, 2026-12-31)

Curfew consumes six single-homed Plasma libraries as pinned git submodules under
`plasma/` (workspace members `plasma/*` via `.gitmodules`):

| Library | Tag / pin | Curfew consumer |
| --- | --- | --- |
| `store` | `v0.2.0` `e925b91` | `curfew.settings` paths + `write_text_atomic_mode(…, 0o600)` for `settings.json` |
| `keyring` | `v0.1.0` `7fa79bb` | `curfew.settings/keyring.blood` thin wrapper (`KeyringSpec { dev.curfew.app.advisor, api-key }`; fake QA layer unchanged) |
| `macproc` | `v0.1.0` `e070026` | `curfew.witness/parse.blood` generic parsers; Curfew harness/witness policy stays local |
| `fsmeta` | `v0.1.0` `093233a` | `curfew.scan/bulk.blood` `getattrlistbulk` walker; root/app/CLI/tests provide `fsmeta.Sys` (ffi symbol `getattrlistbulk`, `allow_ffi` edges) |
| `net` | `v0.2.1` `684b624` | `curfew.updates/client.blood` + `curfew.advise/client.blood`: POST/GET via `net.BodyRequest`/`net.get`; Authorization/header values and body go to 0600 files (`--header @file`, `--data-binary @file`), never argv; redirect-aware atomic download; `timed_out` distinguishes timeout from offline |
| `appupdate` | `v0.1.0` `0efb120` | `curfew.updates/{updates,install}.blood` generic `AppSpec` engine; Curfew constants, `UpdateCheck` JSON, legacy refusal wording and UI state/modal glue preserved |

- **Workspace/test command:** because `plasma/*` are workspace members, Curfew's own suite is
  `blood test tests` (301 tests); a bare `blood test` also runs Plasma library tests with
  library-relative fixture paths and is not Curfew's gate. Root `blood check` covers the
  whole workspace.
- **Secret rule:** updates/advisor paths never put the API key or auth header in argv, logs,
  settings.json or cache; `net` writes header material to `O_EXCL` 0600 files and removes
  them on every path. The advisor no longer uses a Python child; `/usr/bin/plutil`, `uname`,
  `sw_vers` remain bounded reads.
- **Accepted limits (KI-146):** `appupdate` parses XML Info.plist (Curfew's plist/bundles are
  XML); appupdate oversized-download maps to `download-failed` (precheck asset cap still
  `size-cap`); legacy `net` `Request.headers` remain inline argv for old GET callers (Curfew
  uses the v0.2 secret-file APIs); `fsmeta` is macOS-only.
- **Release:** 2.0.6 build `a50dbbd`; DMG 3,028,958 B sha256
  `01349600490b2898cf2f88be949049e01eb1946dd8411930513d96f347aa6cdf`; 301/301 tests,
  CLI e2e 21/21 + 17/17 + 28/28, fresh-copy verified; 2.0.6 state captures vision PASS.
