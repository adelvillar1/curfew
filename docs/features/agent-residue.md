# Feature: Agent-residue observatory

## Problem

Coding-agent sessions (Hermes, Codex, Claude, OpenCode, ZCode, omp, DSH) leave residue
behind that no single tool shows in one place: process trees that survive the session,
listening ports whose owner is unclear, launchd jobs and socket-activated services,
hundreds of gigabytes of regenerable caches and build artifacts, dirty git worktrees,
session stores, and installed apps with no recollection of when they were last used. On
the owner's Mac at the start of the rewrite (2026-12-22): 739 processes, 37 listening
ports, 101.6 GB of scanned residue (69 MB clear now, 84.0 GB regenerable, 17.0 GB needs
review), and live agent trees totalling roughly 1 GB.

The legacy Swift app (`~/Projects/dev-mode`) only recognised a single orphan pattern and
three build directories for one repo. Curfew v2 is a Blood rewrite whose job is to answer
three questions in one window and one CLI:

1. What is safe to clear, what is regenerable, what needs review, what is live?
2. Which session owns this process/port/path/app, and why does it exist?
3. What exactly will a sweep or uninstall move, and can I undo it?

## Users and use cases

Primary user: the Mac owner running AI coding agents locally (single uid 501, no root).

- **A** — Overview screen shows in one glance what is Clear now, Regenerable, Needs
  review, and live (state-as-title hero + four-metric strip + Residue atlas treemap).
- **B** — See which session owns a process, which children survive it, and which ports are
  supervised vs unowned (Processes/Ports views + session trees).
- **C** — Preview and reclaim disposable residue without losing user data or breaking a
  live service, and restore what was quarantined (Disk → Sweep → Restore flows, journal).
- **D** — Point at a session, path, PID, port or app and read the evidence behind the
  verdict; drill from any visualisation into its filtered view.
- **E** — See installed apps, when each was last used (or `Never`), the residue each left,
  and preview an uninstall that moves bundle + residue to quarantine.
- **F** — Ask "why is this running?" for a pid, port, file or app and get the ancestry
  chain, source, launchd plist/KeepAlive/triggers, logs pointer and warnings — or
  `unknown`, never a guess (CLI `curfew why`, and the Process/Port inspectors).
- **G** — See ports held by launchd for a socket-activated job, and which processes hold a
  given file open (`curfew why --file`).

## Screens and views

`packages/curfew.app` is a native `pkg/ui` window (`Curfew — residue`, 1280×880 default,
minimum 1024×720) with two themes (night graphite/cobalt, paper) from the approved
mockup tokens, and seven views:

| View | Content |
| --- | --- |
| Overview | State-as-title hero, 4-metric strip (Clear now / Regenerable / Needs review / Orphan processes), Residue atlas treemap with bucket detail, Session trees (up to 3–4 columns, `All →`), Start-here list with temp aggregate |
| Processes | Filter chips (All / Session-owned / Launchd / Apps / Orphans), grouped table, session drill; inspector: Why-It-Exists chain, Source kind/name/details, launchd label, Logs, Warnings, File holders, Action or why-no-action, orphan note |
| Ports | Filter chips, table with port/address/owner, inspector with socket-job note, owner chain, warnings |
| Disk | Treemap + drilldown per bucket, `← All residue`, list with verdict/rule/checkbox, temp aggregate row, action bar, inspector with rule, rebuild cost, protected set, largest-share verdict |
| Sessions | Harness rows (Hermes / Codex / Claude / OpenCode / ZCode / omp / DSH), `Inspect tree` → filtered Processes; witness status header, Witness events / Ancestry ledger (`Observed` rows), `History` enabled from the ledger |
| Apps | App, Last used (or `Never`), Bundle, Residue, Total, State; residue breakdown; `Uninstall…` preview → confirm moves bundle + certain residue to quarantine; running apps show `Quit first`; Protected / System / Package-manager states |
| Sweep | Preview summary and groups (Reclaim = delete, Quarantine = move, Reap = signal) from ticked rows, Confirm & apply, per-entry result, journal log, Restore list/preview/confirm |

Actions are never automatic. The update loop only sets request flags; the app fulfils
them through `curfew.exec` after an explicit preview + confirm. The rail also shows
host, last scan ms, unreadable-path note, and witness status (`not started` / `armed · N
samples`).

## Rules and verdicts

All rules live in `packages/curfew.model` (pure, no I/O); no model decides anything.

- **Verdicts**: `ClearNow`, `Regenerable`, `Review`, `Keep`. Every item carries its rule
  id, evidence, confidence (`Observed`/`Logged`/`Inferred`/`Unknown`) and, for disk
  items, rebuild/restore cost.
- **Processes**: protected (Curfew's own tree/ancestors, terminal/shell ancestors, sudo,
  tmux, loginwindow, WindowServer, remote access, system paths) → launchd service →
  app-owned → session-owned → orphan candidate → keep. Orphan candidates need evidence
  (parent gone, not in launchd, caller uid, not protected; witness `Observed` chain when
  available); daemon-like helpers (`__omp_worker_daemon`) stay `Review`.
- **Ports**: owner process → Keep; PID-1 listener with exactly one claiming launchd job →
  socket job; two or more claims → stays `launchd` (ambiguous); loaded-not-running job →
  dead job; no owner → unowned.
- **Disk precedence**: protected → write-intent live-held (held paths carved Keep, grouped by parent subtree when >16 into ≤16 rows; read-only advisory) → temp-scratch >48 h no owner (`ClearNow`
  beats `Regenerable`; boundary at 48 h stays `Keep`) → regenerable → disposable → build
  stale/warm → worktree dirty/clean → session history/live/Hermes (0 bytes, never counted
  or swept) → unlabeled cache → keep. Protected set: `~/.hermes/**`, Curfew store, `/System`,
  `/usr`, app bundles, `.git`, current session cwd (real directory under `$HOME` only),
  `~/.ssh`, write-held subtrees, symlink escapes.
- **Apps**: `Normal` only when not running, not `/System/`, not a package manager, not
  protected; null Spotlight date renders `Never`; only bundle-id (`certain`) residue is
  moved; name-only residue is noted and left in place.
- **Warnings** are review reasons only, never verdicts or actions.
- **Sweep**: default plan = guard-approved orphan `Reap` + selectable `ClearNow`/
  `Regenerable` `Reclaim`; Review items and apps need explicit selection (`--id`, `--app`,
  or ticked rows in the UI). Dry-run is default and writes nothing. Apply journals
  `intent` → acts → verifies → journals `outcome`; a failed action leaves its intent open
  and is recovered in reverse order on the next run. Reap re-checks identity (pid + start
  time + command hash + uid) immediately before SIGTERM → SIGKILL. Quarantine moves to
  `.../Curfew/v2/quarantine/<date>/<qid>/` with a manifest; restore returns every path, a
  second restore is a no-op, an occupied destination is a conflict (never overwritten).

## Evidence and verification

Everything below is recorded with real output in `docs/plans/2026-12-22-curfew-rewrite.md`
(Evidence sections M0–M5b2a) and the KI ledger `docs/known-issues.md`.

- **Tests**: `blood check` → `ok: check`; `blood test` → 101 passed, 0 failed at `5b98265`.
  Property tests with 64 seeds (path safety, temp precedence, totals, reap safety, plan
  determinism, journal replay idempotency); `pkg/verify` lifecycle model `Proof.Proved`
  (95 states); five witness tests including a real spawn root → child → kill e2e; golden
  JSON contracts for `scan`, `why`, `all`.
- **Real scans**: cold 9.62–9.81 s quiet (9.5–10.7 s under load), rescan 0.7–1.2 s;
  process/port counts match `ps`/`lsof` sets; bytes exact against `du -sk` on the sampled
  roots; TCC-denied leaves named in `Errors` (totals lower bounds).
- **Sweep/uninstall e2e**: Python scripts against the built binary in a TempDir store
  (`~/.hermes/profiles/builder/cache/scratch/m4a/e2e.py`, `m4b/qa.py`) cover dry-run (no
  journal), apply (intent/outcome pairs), kill-mid-run recovery, restore, already-restored
  no-op, conflict, unreadable journal (exit 5), refused running-app uninstall, quarantine
  manifest, and a QA-spawned orphan reap with identity re-check. The real
  `~/Library/Application Support/Curfew/v2` store was confirmed absent after these runs —
  **no real-machine sweep/uninstall was executed** (KI-25, KI-27).
- **UI captures** (vision-read; stored outside the repo under
  `~/.hermes/profiles/builder/cache/scratch/`): `m3b-night-overview*.png`,
  `m3b-paper-overview.png`, `m3b-night-1024.png`, `m3b-night-{processes,ports,disk,
  disk-drill2,sessions2,apps,sweep}.png`, `m4b-*.png` (sweep preview/applied/empty,
  uninstall preview/result/refused, restore list/confirm/result/conflict, reap
  preview/applied), `m5b1-{sessions,overview,sessions-notstarted}.png`,
  `m5b2a/pkg-launch-overview.png` (installed `~/Applications/Curfew.app` launch, uid 501).
- **Packaging**: `scripts/package-app.sh --install` built, signed and installed
  `~/Applications/Curfew.app` (`dev.curfew.app`, 2.0.0); legacy v1 preserved at
  `~/Applications/Curfew-legacy-0.2.1.app`; `open -n` launch verified.
- **Key commits**: `43f6854` (M3 shell + views), M3b (KI-14 skip, KI-15 fix, captures),
  `9886c80`/`86ce5d5`/`e6a48a0`/`8a6ca40`/`4d8c324` (M4a exec core, tests, model),
  `5f97275`/`97dc5d7`/`06a245f` (M4b app wiring), `608c44a`/`566c4c8` (`why`),
  `eeef0c1`/`eb24a8d`/`3c41a02` (`all` + sanitizer + perf fix),
  `7905f96`/`0eb2198` (witness + UI + tests), `10c141b` (packaging, legacy backup),
  `5b98265` (KI-50 `run_tools_batch` fix).

## Scope and non-goals

**In scope**: user-level read-only discovery of processes, ports, launchd jobs, disk
residue, worktrees, session stores, installed apps and witness observations; rule-based
verdicts and warnings; `why`/`all`/`scan`/`apps`-style visibility through the app and CLI;
preview-first `sweep`/`restore` under a journal; native app packaging; JSON contracts and
exit codes.

**Non-goals / out of scope**: root or privileged helpers; stopping quiet mode; launchd
agent installation; deleting user data or editing source/git history; uninstalling system
or Homebrew-managed apps, or running apps; remote-access changes; network/TLS/model
calls; model-driven or automatic actions; notarization/distribution; cross-platform
support; menubar item. Known limitations and open issues are tracked as KI entries in
`docs/known-issues.md` — notably the cold-scan time on the owner's host (KI-6/KI-12),
shallow rescan cache (KI-13), whole-root live-held fallback for >16 uncoalescable groups / held==root / unscoped only (KI-9 resolved, KI-66 resolved), thin session attribution
without witness (KI-11), QA-only env overrides (KI-31) and `scan --store` absence (KI-47).

## Links

- Plan + Evidence: `docs/plans/2026-12-22-curfew-rewrite.md`
- Spec (product, rules, data model, UI, witr adopt/adapt/skip, model-fit): `docs/plans/2026-12-22-curfew-rewrite-spec.md`
- Model-fit review: `docs/plans/2026-12-22-curfew-rewrite-model-fit.md`
- Approved mockup: `docs/plans/mockups/2026-12-22-curfew-rewrite/`
- Known issues: `docs/known-issues.md`
- Technical reference: `TECHNICAL-DOCUMENTATION.md`
- Quick start: `README.md`
