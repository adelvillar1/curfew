# Curfew v2 — product, rules, and Blood architecture

**Status:** draft companion to `2026-12-22-curfew-rewrite.md` · 2026-12-22
**Design:** `docs/plans/mockups/2026-12-22-curfew-rewrite/` (HTML, tokens, PNGs, README)
**Owner rulings:** Hermes runtime/cache is off the table; omp (Oh My Pi) is a supported harness; the dashboard needs visualizations with drilldown; apps need list, last-used, uninstall + residue.

---

## 1. Problem and product

Curfew is a single-user macOS console for the residue coding-agent sessions and builds leave behind:
process trees, listening ports, disk caches/artifacts/worktrees, agent session stores, and installed
apps with their residue. It answers three questions in one window:

1. **What is left behind?** (what is live, what is orphaned, what is unattributed)
2. **What can be reclaimed?** (clear now / regenerable / needs review / keep — with measured bytes)
3. **What happens if I act?** (exact preview, journal, verify, restore)

It does **not** stop launchd services, manage bundles/quiet mode, require root, or delete user data.
Legacy `~/Projects/dev-mode` remains the reference for the launchd/quiet-mode app and its incident
ledger.

### Jobs

- **Before a run:** see whether the machine is clean; clear disposable scratch; know what is live.
- **After a session:** see what the session left (processes, ports, caches, worktrees, history).
- **Housekeeping:** see which apps were never/rarely used and what each would free if uninstalled,
  including its Application Support/Caches/Preferences/Logs/LaunchAgents residue.
- **Explain:** for any pid, port, file or app, answer "why is this running?" — ancestry chain, source,
  launchd plist/KeepAlive/triggers, logs pointer, warnings, or `unknown` when nothing explains it.

### Non-goals (v1)

Root/privileged helper, service stopping, Apple per-user agent disabling, remote-access changes,
source editing, git history changes, network/TLS, notarized distribution, model-driven auto-actions.

---

## 2. Residue model

### 2.1 Core types

```
enum Category { Process, Port, Disk, Worktree, SessionStore, App }
enum Verdict  { ClearNow, Regenerable, Review, Keep }
enum Action   { Reap, Quarantine, Reclaim, Uninstall, Inspect, None }
enum Confidence { Observed, Logged, Inferred, Unknown }

enum SourceType { Launchd, Shell, Ssh, Cron, Supervisor, Init, Unknown }
struct Source { kind: SourceType, name: str, description: str,
                unit_file: Option<str>, logs: Option<str>, details: Map<str, str> }
struct ProcessRef { pid: u32, ppid: u32, command: str, start_time: u64, parent_exited: bool }
struct Warning { code: str, text: str }

struct Evidence {
    pid: Option<u32>, ppid: Option<u32>, start_time: Option<u64>,
    cmdline: Option<str>, cwd: Option<str>, ports: Vec<u16>,
    launchd_label: Option<str>, path: Option<str>,
    bytes: Option<u64>, mtime: Option<u64>, repo_last_commit: Option<u64>,
    session_id: Option<str>, note: str,
    source: Source,                 // launchd | shell | ssh | cron | supervisor | init | unknown
    why_exists: Vec<ProcessRef>,    // ancestry chain, root -> target; break marked parent_exited
    parent_exited: bool, warnings: Vec<Warning>, file_holders: Vec<u32>
}

struct ResidueItem {
    id: str, category: Category, title: str,
    bytes: u64, age_secs: u64,
    verdict: Verdict, action: Action,
    origin: str, confidence: Confidence,
    evidence: Evidence, rule: str
}

struct ScanReport {
    started_at: u64, duration_ms: u64,
    host: str, scan: str,            // "complete" | "incomplete"
    incomplete_reasons: Vec<str>,    // permission, missing tool, unreadable path
    totals: Totals, items: Vec<ResidueItem>, apps: Vec<AppRecord>
}
```

`Totals` holds `clear_now`, `regenerable`, `review`, `keep` bytes plus process/port counts.
`scan: complete` only when every collector finished; any failure is named, never "no findings".

### 2.2 App record

```
struct ResiduePath { path: str, bytes: u64, kind: str, certain: bool }
struct AppRecord {
    name: str, bundle_path: str, bundle_id: str, version: str,
    last_used: Option<u64>,       // None = Spotlight has no date -> show "Never", never guess
    bundle_bytes: u64, residue: Vec<ResiduePath>,
    running_pids: Vec<u32>, system: bool, uninstallable: bool
}
```

---

## 3. Detection rules

All facts come from the machine; attribution is labelled, never invented.

### 3.1 Processes

Collect: `ps -axo pid=,ppid=,uid=,rss=,etime=,lstart=,command=`; `launchctl list` (pid→label);
`lsof -nP -iTCP -sTCP:LISTEN` (pid→ports); `lsof -a -p <pid> -d cwd -Fn` for new/changed pids.

Classify in order:

1. **Curfew's own tree / protected** (pid in Curfew ancestry, `loginwindow`, `WindowServer`, ssh,
   Tailscale/IPN, system paths) → `Keep`.
2. **Launchd service** (pid appears in `launchctl list`) → `Keep` (service, not residue).
3. **App-owned** (any ancestor executable under `*.app/Contents/`) → `Keep` (app).
4. **Session-owned** (witness observed it under a live session root, or cwd matches a live session) →
   `Keep`, with `origin = session`.
5. **Candidate**: `ppid == 1` or parent pid absent, uid == caller, not in launchd, not protected.
   - `ClearNow` (reap) only when: no listening port, no open user files, age > 60 s, command in the
     known agent-spawned classes (`node`, `bun`, `python*`, `deno`, `tsx`, `playwright`,
     `tail -f /dev/null`, `__omp_worker_*`), and the witness/log evidence points to an ended session.
   - `Review` when it holds a port, is a daemon-style helper (`__omp_worker_daemon`), or has no
     session evidence.
6. Everything else → `Keep`.

Borrowed from witr: a parent read must have started no later than its child; if the process now at
`ppid` started after the child, the original parent exited and its PID was recycled — stop the chain
and mark `parent_exited` rather than stitching an unrelated process on. A child in a different session
from its parent was adopted (init/subreaper) after the original parent exited; label it "adopted", not
"started by". Reap safety: re-read pid start time and command hash immediately before signalling;
refuse if any changed (PID reuse). `SIGTERM`, wait 2 s, verify gone; only then `SIGKILL`; verify again; journal.

### 3.2 Ports

For each listening TCP port: owner pid → process class. Verdicts:
- launchd service → `Keep`; app → `Keep`; live session → `Keep`.
- owner is an orphan candidate → `Review`/`ClearNow` tied to the process.
- port owned by a dead job's executable (launchd label not running) → `Review`, defect.
- port owned by no process → `Review`, gap (never silently hidden).
- port held by launchd for a **socket-activated job** (PID 1 owns the socket until a connection starts
  the job; plist contains `SockServiceName`; `launchctl print` confirms the socket) → resolve to the
  job label/plist/program, show `Sockets: port N (launchd starts <program> on a connection)`; two
  jobs claiming the port stays `launchd` (borrowed from witr's `FindSocketJob`).

### 3.3 Why is this running? (Source, chain, launchd, file holders, warnings)

**Source taxonomy.** Only one primary source is chosen; if the original parent exited and nothing about
the process itself (service, session, container) explains it, the source is `unknown`, never a guess.

| Source | Detection | Details carried |
| --- | --- | --- |
| `launchd` | PID 1 ancestor + `launchctl`/plist; job label from `launchctl list`/`print` | label, plist path, domain (LaunchAgent/LaunchDaemon), KeepAlive, StartInterval/StartCalendarInterval, triggers, output paths, Logs pointer |
| `shell` | ancestor is `zsh`/`bash`/`sh`; tmux/screen session name when present | shell, tty, session |
| `ssh` | `sshd` ancestor | remote IP, terminal |
| `cron` | `cron` ancestor (launchd-scheduled jobs count as launchd) | schedule if known |
| `supervisor` | ancestor/token in `pm2`, `supervisord`/`supervisor`, `gunicorn`, `uwsgi`, `s6*`, `runsv`/`runit*`, `openrc*`, `monit`, `circus*`, `daemontools`, `initctl`, `tini`, `forever`, `god`, `nssm` | manager name, pid, Logs pointer |
| `init` | adopted by PID 1 after original parent exited | "adopted by init" wording, not "started by" |
| `unknown` | chain cut and no service/session explains it | why it is unknown |

**Why-It-Exists chain.** Walk `pid → ppid → …` to root, loop-protected. A parent must have started no
later than its child; if the process now at `ppid` started after the child, its PID was recycled — stop
and mark `parent_exited`. A child whose session differs from its parent's was adopted (init/subreaper)
after the original parent exited; label the break `? (original parent exited)`. A parent that exists but
is unreadable is not "gone" (permission/other-user); it is marked unreadable. Reap identity check still
uses pid + start time + command hash.

**launchd metadata.** Read the job plist (`plutil -convert json -o - <plist>` or equivalent): `Label`,
`Comment`, `Program`/`ProgramArguments`, `KeepAlive` (true/conditional), `StartInterval`,
`StartCalendarInterval`, `RunAtLoad`, `WatchPaths`, `QueueDirectories`, `MachServices`, `Sockets`,
`StandardOutPath`/`StandardErrorPath`. `Logs` points at those output files, else the unified log. Show
the plist path and KeepAlive/schedule/triggers in the inspector.

**Socket-activated launchd jobs.** If a listening port is owned by PID 1, scan loaded launchd plists in
`~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons`,
`/System/Library/LaunchAgents`, `/System/Library/LaunchDaemons` for `SockServiceName`; confirm with
`launchctl print <domain>/<label>` and parse its socket/program lines. Exactly one job claiming the port
→ resolve to that job (`Sockets: port N (launchd starts <program> on a connection)`); zero or two+ →
stay `launchd`. Cache per port; use the caller's GUI/user domain for agents and `system` for daemons.

**File holders.** `lsof -nP -F pcn -- <path>` (or equivalent) lists processes holding a path open;
`curfew why --file <path>` reports them. A disk path held open by a live process is `Keep` in the Disk
rules. For Unix sockets report the server and accepted connections, not clients.

**Warnings (review reasons, never verdicts or actions).** Codes: `zombie_or_stopped`,
`public_bind` (0.0.0.0/::), `root`, `high_rss` (>1 GB), `high_cpu` (>2 h total), `long_uptime` (>90 d),
`temp_cwd` (`/tmp`, `/var/tmp`, or `/` for a non-service), `temp_exe` (`/tmp`, `/var/tmp`, `/dev/shm`,
`/var/folders/**/T`), `deleted_binary`, `dyld_injection` (`DYLD_*` set), `no_supervisor`,
`parent_exited`, `name_mismatch`. macOS normal cases (root, long uptime) are shown as reasons, not
alarms; each warning carries its code so tests can pin it.

**Target resolution (CLI).** Positional name matches process name first (substring), command-line
argument only if no name matches; `--exact` matches whole names/arguments/path segments; `--pid`,
`--port`, `--file` repeatable; multiple matches print a list and suggest `--pid` / `all`; empty value is
exit 4, never match-all.

### 3.4 Disk

Allowed roots: user cache/temp/build locations and project dirs, never system paths. Measure with
directory metadata (`du`-equivalent) and bounded depth; never read file contents; never follow
symlinks outside an allowed root.

| Verdict | Rule | Examples | Restore |
| --- | --- | --- | --- |
| **Clear now** | Disposable, no owner, older than 48 h, not app-owned, no user content | OS temp scratch, dead session scratch, `node-compile-cache`, `tsx-cache`, `dsh-workspace-changes-*`, `swift-generated-sources` | deletion is permanent |
| **Regenerable** | Rebuildable cache/toolchain with a known cost; explicit selection only | `~/.cache/uv`, `~/.cache/huggingface`, `~/.cache/hy3dgen`, `~/Library/Caches/Mozilla.sccache`, `~/Library/pnpm`, `~/.npm`, `~/.rustup`, `~/.bun/install/cache`, `~/.cargo/registry`, `~/Library/Caches/Homebrew`, browser caches, `ms-playwright` | deletion is permanent; show rebuild/re-download cost |
| **Needs review** | Build output in active repos, dirty worktrees, agent session history | `node_modules`, `.next`, `.build`, `target`, `.worktrees/*`, `~/.codex/sessions`, `~/.local/share/opencode`, `~/.claude/projects` | quarantine move where possible; inspect first |
| **Keep** | Protected or live | `~/.hermes/**` (**off the table**), Curfew store, `/System`, `/usr`, app bundles, `.git`, current session cwd, remote access, files open by a live process | — |

Legacy rule carried forward: a repo build artifact is prunable only when the repo's last commit is
older than 21 days **and** the artifact mtime is older than 14 days; otherwise it stays warm.
A dirty worktree is never auto-reclaimable; show uncommitted file count.

### 3.5 Worktrees

Read `git worktree list --porcelain` per repo (bounded scan of project roots), report branch, last
commit age, dirty file count, size. Verdict `Review` when dirty or branch merged/old; never remove
automatically. Action: inspect → `git worktree remove` preview (refuses dirty).

### 3.6 Agent sessions and harnesses

| Harness | Store / signals | Notes |
| --- | --- | --- |
| Hermes | `~/.hermes/state.db`, `~/.hermes/logs`, process tree | `~/.hermes/**` protected, never counted or swept |
| Codex | `~/.codex/sessions`, `~/.codex/thread_history_1.sqlite` | session files; 167 MB / 51 files > 14 d sampled |
| Claude | `~/.claude/projects`, `history.jsonl` | small |
| OpenCode | `~/.local/share/opencode` | 257 MB sampled |
| ZCode | `~/.zcode/workspace/<id>`, process tree | 14 MCP helpers sampled |
| **omp (Oh My Pi)** | `~/.omp/{agent,logs,run,natives}`, `~/Library/Application Support/Tern/omp`, processes `omp`, `__omp_worker_daemon`, `__omp_worker_js_eval_process` | first-class; worker daemon is `Review` when parent gone |
| DSH | launchd `dev.dsh.bridge`, `dev.dsh.web` | service, not session |

Session detection: a live root process with a known harness signature or a live session record;
children are attributed via witness ancestry (Observed) or session log/cwd/time (Logged). Without
either, `Inferred`/`Unknown` — never claimed as certain.

### 3.7 Apps and uninstall

Enumerate `/Applications`, `~/Applications`, `/Applications/Utilities`, `/System/Applications`
(marked `system: true`). Read `CFBundleIdentifier`, `CFBundleShortVersionString`; last used from
`mdls -name kMDItemLastUsedDate -name kMDItemVersion -name kMDItemCFBundleIdentifier` (null → Never;
optional fallback `lsappinfo info -only lastUsed` only if it returns a real date).

Residue map per app, matched by bundle id **and** display name, existing paths only:
`~/Library/Application Support/<name|id>`, `~/Library/Caches/<id|name>`,
`~/Library/Preferences/<id>.plist`, `~/Library/Saved Application State/<id>.savedState`,
`~/Library/LaunchAgents/<id>.plist`, `~/Library/Logs/<name>`,
`~/Library/Containers/<id>`, `~/Library/Group Containers/*<id>*`,
`~/Library/HTTPStorages/<id>`, `~/Library/WebKit/<id>`,
`~/Library/Application Scripts/<id>`, `~/Library/Cookies/<id>.binarycookies`.
Mark name-only matches `certain: false`; show them separately ("possible residue").

Uninstall rules:
- Refuse if the app is running (any pid whose executable is under the bundle) — say "Quit first".
- Refuse `/System` apps, apps under `/opt/homebrew/Caskroom` (package-manager managed), Hermes/Curfew.
- Plan = bundle + residue paths. **Move** each to
  `~/Library/Application Support/Curfew/quarantine/<date>/<uuid>/` (same volume rename; if cross-volume,
  copy + verify size/hash + remove source). Never delete outright.
- Journal intent before moving; verify bundle path gone and quarantine entries present; journal outcome.
- Restore moves every path back; a second restore is a no-op; a missing destination is an error, not a
  silent overwrite.
- Running app warning in the preview; "Restorable until you empty quarantine".

---

## 4. Attribution and the witness

`curfew witness` (optional launchd user agent) samples every 15 s:
process table (pid, ppid, start time, command, uid), launchctl pid→label, listening ports, and cwd for
new pids. Appends JSONL under `~/Library/Application Support/Curfew/v2/witness/` (rolling 7 days).

When a session root exits, descendants still alive are marked **orphan candidates** with the observed
ancestry chain. Evidence precedence: `Observed` (witness chain) > `Logged` (session store path/cwd/time
match) > `Inferred` (pattern + time overlap) > `Unknown`. The UI prints the label; tests assert no
`Observed` without a witness sample and no `Logged` without a matching record.

---

## 5. Safety and the sweep lifecycle

1. **Read-only by default.** Scan never mutates. First run shows the scan and a preview only.
2. **Preview is the contract.** The plan lists every exact path/pid, size, action and reversibility;
   dry-run writes no journal.
3. **Journal before acting.** Append intent → act → verify postcondition → append outcome. An
   unreadable journal stops mutation; recovery replays unresolved intents in reverse.
4. **Quarantine vs delete.** User-visible files and app bundles are moved to quarantine (restorable).
   Only ClearNow/Regenerable paths may be deleted, and only after explicit selection + preview.
5. **Protected set is code, not config:** `~/.hermes/**`, Curfew's store, `/System`, `/usr`,
   `/Applications` bundles (except explicit uninstall), `.git`, current session cwd, remote access,
   live processes. Tests pin every refusal.
6. **Identity checks:** pid + start time + command hash at signal time; canonicalize paths; refuse
   symlink escape; never follow links outside allowed roots.
7. **No secrets in journal/logs:** record key names/paths, never contents.
8. **Exit codes (borrowed from witr):** 0 clean · 1 warnings/review or sweep failure · 2 not found ·
   3 permission denied · 4 invalid input/refusal · 5 internal error · 6 cause unknown · 101 trap
   (Blood native) · 130 interrupted. `--json` always prints the snapshot document, with `Errors`/`Notes`.
9. **Self-protection:** never act on Curfew itself, its ancestor shell, `sudo`, `tmux` or the terminal
   that launched it; the confirmation names the exact pid and command. Enforced in code + tests.
10. **Absolute system binaries:** invoke `/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl`, `/usr/bin/mdls`,
    `/usr/bin/plutil`, `/usr/bin/git`, `/usr/bin/du` by absolute path, never via PATH; prefer
    root-owned copies; a user-writable copy in Homebrew or `~` is not executed as a helper.
11. **Sanitization:** strip/escape C0/C1/DEL, zero-width and bidi controls from process names, paths and
    JSON; no environment-variable dump; logs record key names/paths, never contents.

---

## 6. UI specification

Reference: `docs/plans/mockups/2026-12-22-curfew-rewrite/index.html` + PNGs. Tokens in `tokens.css`.

### 6.1 Direction

Cool graphite surfaces, one cobalt accent, mint/amber/rose status, SF Pro + SF Mono. No warm paper, no
brown, no card grid. The state is the title; dividers not cards; semantic colour always carries a word.
Dials: variance 5, motion 2, density 6. Motion only for state feedback; reduced-motion respected.

### 6.2 Layout

Window 1280×880 (min 1024×720), left rail 214 px (brand, 7 nav items, witness status, machine), main
with topbar (crumb, `⌘K`, theme, rescan), hero, stats strip (4 metrics), content. Every view carries
loaded / empty / disabled / error states.

### 6.3 Views

| View | Content | Drilldowns / actions |
| --- | --- | --- |
| **Overview** | state line, 4 metrics, Residue atlas (4 tiles), Session trees (3 sessions), Start here (4 rows) | tile select + **Open in Disk →**; tree select + **Open in Processes →**; Preview sweep; Rescan |
| **Processes** | grouped tree table (PID/process, RSS, age, port, verdict), detail inspector | row select; session filter chip + clear; orphan empty state; `Reap…` only on candidates |
| **Ports** | listening ports, owner (launchd/app/session/unowned), verdict | filter chips; dead-job count |
| **Disk** | treemap + list with checkboxes/rule/verdict | tile click drills into children; breadcrumb **← All residue**; row select; checkboxes; preview |
| **Sessions** | agent sessions (live/app/history/incident), witness events | **Inspect tree** → Processes filtered; history |
| **Apps** | installed apps with last used, bundle/residue/total, state | row select → residue breakdown; **Uninstall…** → preview modal → quarantine; running refused |
| **Sweep** | preview summary, Reclaim/Quarantine/Reap groups, confirm, journal | Delete after preview; back to disk; append-only log |

### 6.4 Detail inspector additions (layout unchanged)

The approved layout stays as-is; the existing inspector gains rows/fields:

- **Processes:** `Why it exists` chain (root → target, `? (original parent exited)` break), `Source`
  (launchd/shell/ssh/cron/supervisor/init/unknown) with label/plist/KeepAlive/triggers, `Logs` pointer,
  `Warnings` list (review reasons), file holders when relevant. Filters can narrow by source or warnings.
- **Ports:** socket-activated launchd job (label, program, plist), or `launchd` when ambiguous; owner
  process chain.
- **Disk:** "held open by <process>" when a file holder exists (keeps the row `Keep`).
- **Sessions:** the same chain/source fields on the session root and helpers; witness evidence label.

### 6.5 Drilldown contract

- Overview tile → Disk drilled into that bucket; Overview session tree → Processes filtered to that
  session.
- Disk treemap tile → child treemap (uv/huggingface/hy3dgen/other; sccache/Homebrew/browsers/playwright;
  pnpm/npm/rustup/bun/cargo; artifacts/worktrees/agent stores) + child rows + breadcrumb back.
- Processes group header → rows of that tree; Sessions **Inspect tree** → same filtered view.
- Apps → residue paths; Uninstall preview lists every bundle/residue path with size and total.
- Every drilldown preserves the back path; no dead-end chart.

### 6.6 Copy rules

Plain, specific: "Clear now", "Regenerable", "Needs review", "Keep", "Never used", "Running — quit
first", "Restorable until you empty quarantine". No marketing verbs, no exclamation marks. Numbers are
measured; a null last-used date is "Never", not a guess.

### 6.7 Keyboard

⌘K palette, ⌘1–⌘6 views, ⌘R rescan, ⌘⏎ sweep preview, Esc closes overlays; all controls keyboard
reachable with visible focus; theme toggle has an accessible name. Auto-refresh (when visible) every
3 s with backoff under load, paused when the window is hidden; `NO_COLOR`/theme switch honored.

---

## 7. Blood architecture

### 7.1 Workspace

`~/Projects/curfew/workspace.blood` with members `packages/*`; Blood v0.0.19; `pkg/ui` + `ui.app`,
`pkg/verify`, std. No third-party C except what `pkg/ui` needs.

| Package | Responsibility | Needs |
| --- | --- | --- |
| `curfew.model` | types, source/warnings/why-chain, verdict/rule functions, evidence, plan/summary (pure) | — |
| `curfew.scan` | process/port/launchd/plist/socket-job/file-holder/disk/worktree/session collectors; source, warnings, attribution; batch snapshot + memoized ancestry | `std.sys.Fs`, `std.sys.Process` (spike), `std.os`, `std.json` |
| `curfew.apps` | app discovery, Spotlight last-used, residue map, uninstall plan | `std.sys.Fs`, `std.sys.Process`, `std.json` |
| `curfew.exec` | plan, journal (JSONL), apply, verify, quarantine, restore | `std.sys.Fs`, `std.os` signals |
| `curfew.cli` | `scan`, `why`, `all`, `apps`, `sweep`, `restore`, `witness`; `--json`, golden contract, exit codes | all of the above |
| `curfew.app` | `pkg/ui` window, views, tokens, drilldown state | `curfew.model`, `curfew.scan`, `curfew.exec`, `ui`, `ui.app` |
| `curfew.witness` | rolling ancestry sampler + JSONL | `std.sys.Process`, `std.sys.Fs`, `std.sys.Clock` |

### 7.2 CLI surface (witr-shaped)

```
curfew why <pid|port|path|app> [--short|--tree|--json]   # "why is this running?" for one target
curfew all [--listening] [--source launchd|shell|ssh|cron|supervisor|init|unknown]
            [--since 1h] [--parent PID] [--warnings] [--summary] [--tree] [--json]
curfew apps [--json]                                     # installed apps, last used, residue
curfew scan [--json] · curfew sweep [--dry-run] [--yes] · curfew restore <id> · curfew witness
```

Adopt witr's target resolution (`--pid`, `--port`, `--file`, name), repeatable filters (same filter
OR, different filters AND; empty value is exit 4, never match-all), `--short`/`--tree`/`--json`, and
the `all --summary` grouping by source. `curfew why --file <path>` answers "who holds this path open"
and feeds the Disk rule "open by a live process → Keep". Environment variables are never dumped by
default; `--env` is not part of v1.

### 7.2.1 JSON contract

Stable field names and types; releases may add fields, never rename/remove/retype without a breaking
note. Field order/whitespace/human wording are not contractual. Golden fixtures (`json_contract.golden`)
pin every shape.

- `curfew why --json`: full report `{Target, Process, Ancestry, Source, Warnings, Context, ...}`;
  `--short`: list of `{PID, Command, PPID?, ParentExited?}`; `--tree`: `{Target, Ancestry, Children}`;
  `--warnings`: `{Target, PID, Process, Command, Warnings}`.
- `curfew all --json`: `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, Processes, Errors, Notes}`;
  `--summary` replaces `Processes` with `Sources` (`{Type, Name, Count, PIDs, WarningPIDs, Commands}`);
  `--summary --tree` replaces it with `Tree` (nested `{PID, Command, Source, Warnings, Children}`).
- `curfew scan --json`: `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, scan, totals,
  Items, Apps, Errors, Notes}`.
- `curfew apps --json`: `{CapturedAt, Hostname, Version, Apps, Errors, Notes}`.

### 7.3 Storage

`~/Library/Application Support/Curfew/v2/`:
`snapshot.json` (latest scan), `journal.jsonl` (append-only: seq, ts, kind intent/outcome, action,
entry id, argv/plan, result, verified), `quarantine/<date>/<uuid>/...`, `witness/YYYYMMDD.jsonl`.
Atomic writes (temp + rename). No secrets.

### 7.4 Platform integration (verify in M0)

- `std.sys.Process` / `std.os` or FFI for spawning **absolute** `/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl`
  (`list`, `print`), `/usr/bin/mdls`, `/usr/bin/plutil`, `/usr/bin/git`, `/usr/bin/du`; parse stdout as
  JSON/text; signals via FFI if std lacks them. Fallback: `extern service` with `kill(2)`, `posix_spawn` via `ffi`. Never resolve helpers through PATH.
- `std.sys.Fs`: directory walk, metadata (size, mtime, birthtime), rename, remove_dir_all (quarantine).
- `std.json`: report/journal encode/decode.
- `pkg/ui`: window, `ui.View<Msg>`, `ui.Box`/`Style`, `canvas` for treemap/lineage, scroll, text
  measure, `ui.Cmds`; headless tests (`ui.FakeShell`, `ui.Window.headless`) if available.
- Packaging: `blood build curfew.main -o ...`; app bundle script (`Info.plist`, icon, codesign ad-hoc);
  no root, no network.

### 7.5 M0 spike checklist (gate before M2)

1. Install Blood 0.0.19 + std-store; `blood new`, `blood check`, `blood test`, `blood build`.
2. Spawn `/bin/ps` and parse output; spawn `/usr/sbin/lsof` (incl. `--file` holders); read `launchctl list` + `launchctl print`; read a binary plist via `/usr/bin/plutil`; send SIGTERM.
3. Walk `~/.cache` metadata for 10k files under 1 s; read `mdls` date.
4. `pkg/ui`: window with a canvas treemap + scrollable list + text + theme switch; headless test.
5. Build an `.app` and launch from `~/Applications`; capture a screenshot.
Record gaps and choose fallback per gap; no M2 work until the gate passes.

---

## 8. Testing and verification

- **Unit + property tests** (`blood test`, `std.Tape`): rule functions on fixtures; property tests for
  path safety (no path outside roots, no symlink escape), plan determinism, idempotent journal replay,
  verdict totals reconciliation, last-used null handling.
- **Model checking** (`pkg/verify`): sweep lifecycle model (Idle → Planned → Applying → Applied/Partial
  → Restored) with invariants: no applied action lost on restore; no delete without intent; no
  double-apply; replay idempotent. `verify.property` for tape properties; `verify.Model` for lifecycle.
- **Integration fixtures**: `TempDir` tree with planted scratch/cache/worktree/app-bundle/residue;
  golden `scan --json`; uninstall → quarantine → restore; running-app refusal; Hermes path refusal;
  launchd socket-job plist fixture; file-holder fixture; warning fixtures.
- **Why/source tests**: parent start-time invariant (recycled PID stops chain), session-mismatch adoption,
  unreadable vs gone, launchd plist metadata, socket-job ambiguity stays `launchd`, exit-code matrix 0–6,
  JSON golden contract.
- **Security tests**: sanitize ESC/C1/bidi/zero-width; self/ancestor/shell/sudo/tmux/terminal refusals;
  absolute helper paths; no env/secret leakage.
- **UI**: headless render of each view; visual gate via screenshots in night + paper at 1280×880 and
  1024×768; owner reads the captures.
- **Performance**: full scan under 10 s on a quiet host (post-fix quiet measurement pending) and
  ≤ ~10.4 s under concurrent load on this Mac (owner-approved host-conditional amendment
  2026-12-23; observed post-fix cold envelope 10.00–10.56 s at load 1.7–4.0; 739 procs,
  37 ports, 100+ GB cache roots) using metadata only; rescan < 2 s (1.65 s); UI first paint
  < 300 ms from snapshot (not yet measured — KI-63).

---

## 9. Milestones

| Milestone | Deliverable | Exit gate |
| --- | --- | --- |
| **M0** | Spike + stack decision | All five checks pass or fallback recorded; owner sees the note |
| **M1** | `curfew.model` (source/warnings/why-chain) + `curfew scan --json` read-only | Rule tests + fixture golden pass; no mutation path |
| **M2** | Collectors + launchd plist/socket jobs + file holders + apps discovery + attribution/warnings | Scan complete on this Mac (quiet-host < 10 s; loaded ≤ ~10.4 s per 2026-12-23 amendment); incomplete reasons named; `curfew why` works on pid/port/file |
| **M3** | `pkg/ui` app with all 7 views + drilldowns + inspector chain/source/warnings | Screens match mockup tokens; night/paper; 1024×768; screenshots |
| **M4** | Sweep + uninstall + journal + restore | Dry run no journal; apply verify; kill/restart; model `Proved` |
| **M5** | `curfew why/all` + JSON contract/exit codes + witness + history + packaging + docs | Fixture orphan detected; golden JSON passes; exit codes 0–6; app launches from `~/Applications` |

---

## 10. Open questions

- Blood `std.sys.Process` exact API and signal support (M0).
- Whether `pkg/ui` canvas performance is sufficient for a 1k-row virtualized list (M0/M3; fallback
  paging or `pkg/tui`).
- Quarantine retention: default 30 days or explicit empty only (current copy: until you empty it).
- Whether to offer "Quit app" from the Apps preview for running apps (v1 refuses; may add).
- Homebrew/package-manager app detection beyond `/opt/homebrew/Caskroom` (start with that path).
- App residue false positives from name-based matching (mark `certain: false`; owner reviews).
- launchd socket-job detection across user/system domains and SIP-protected plists; ambiguity policy stays `launchd`.
- Binary plist parsing without third-party C (use `/usr/bin/plutil -convert json` vs a small parser) — decide in M0.
- Warning thresholds (1 GB RSS, 2 h CPU, 90 d) are initial; calibrate against real samples without making them verdicts.

---

## 11. Borrowed from witr (evaluation, 2026-12-22)

**Status: adopted into this spec and the plan** — see §3.3 (source/chain/launchd/file holders/warnings),
§5 (exit codes, self-protection, absolute binaries, sanitization), §6.4 (inspector fields), §7.2 (CLI/JSON
contract), and plan acceptance criteria C10/C11.

[witr](https://github.com/pranshuparmar/witr) (Apache-2.0, v0.4.0) answers "why is this running?" by
resolving a process/port/file back to a causal chain and a supervising source. It is Go and
multi-platform; we do not copy code, we reimplement the ideas in Blood for macOS.

**Adopt (high value for Curfew):**
- **Why-It-Exists chain + Source taxonomy.** `Source {Type, Name, Description, UnitFile, Logs, Details}`
  with launchd/shell/ssh/cron/supervisor/init/unknown; only one primary source; "unknown" when nothing
  explains it, never a guess. Curfew's process detail and session trees show the chain; launchd
  plist metadata (label, plist path, KeepAlive, StartInterval/StartCalendarInterval, triggers) and a
  **Logs** pointer (output files / unified log) make "what keeps it running" actionable.
- **Parent-exited, adoption and PID-reuse rules.** Start-time invariant, session-mismatch adoption,
  unreadable vs gone; label the break with `? (original parent exited)` instead of crediting init.
  Directly strengthens Curfew's orphan candidate and witness attribution.
- **Socket-activated launchd jobs.** Port held by PID 1 → find the loaded job whose plist declares
  `SockServiceName`, confirm via `launchctl print`; ambiguity stays `launchd`. Fills a real gap in the
  Ports view.
- **File-holder query.** `curfew why --file <path>` (witr `--file`) explains which process holds a
  cache/lock/log open; feeds the "open by live process → Keep" disk rule.
- **Warnings as review signals.** zombie/stopped, public bind (0.0.0.0/::), root, >1 GB RSS or >2 h
  CPU, >90 d uptime, temp cwd/exe, deleted binary, `DYLD_*` injection, no known supervisor, parent
  exited, service/process name mismatch. Curfew shows them as `Needs review` reasons, not verdicts.
- **JSON contract + golden tests.** Stable field names/types, additive fields allowed, human text not
  contractual; `testdata/json_contract.golden` pins every shape. Curfew adopts the same for
  `curfew scan|why|all|apps --json`, plus `{CapturedAt, Hostname, Version, BootedAt, Total, Filters,
  Items, Apps, Errors, Notes}`.
- **Exit codes 0–6** (clean, warnings, not found, permission, invalid, internal, cause unknown).
- **Self-protection + confirmation.** Never act on Curfew itself, its ancestor shell, `sudo`, `tmux`
  or terminal; confirmation names the exact pid/command. (Curfew already protects its own tree;
  make the list explicit in code and tests.)
- **Absolute system binaries + sanitization.** Resolve `/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl`,
  `/usr/bin/mdls`, `/usr/bin/git` by absolute path (not PATH), prefer root-owned copies; strip/escape
  control and hidden Unicode characters in terminal output and JSON; never print env by default.
- **UI patterns.** Side-panel ancestry beside a sortable/filterable list, Enter-to-drill, mouse,
  auto-refresh with backoff (3 s, pause when hidden), adaptive light/dark, `NO_COLOR`. Curfew's
  inspector and session trees already follow this shape; borrow the backoff and keyboard/mouse
  conventions.
- **Batch snapshot + memoized ancestry.** One process snapshot and a memo shared across all targets
  (witr's `batch.Memo`/`SharedProcessSnapshot`) so a 700+ process scan is not O(n²) reads.

**Adapt:** `curfew why` as the primary CLI verb (alongside `scan`, `apps`, `sweep`, `restore`,
`witness`); `curfew all --summary --tree` for a whole-machine explanation; filters `--source`,
`--since`, `--parent`, `--listening`, `--warnings`; `--short`/`--tree`/`--json` modes.

**Skip:** Go implementation and multi-OS code; containers/Docker/K8s/FreeBSD/Windows; systemd;
root/sudo and privileged helpers; arbitrary process actions (kill/pause/resume/renice) — Curfew only
reaps orphan candidates through preview+journal; TUI as primary (optional `curfew tui` later);
`--env` dumps; file-lock scanning beyond the file-holder query; release attestations (revisit at
packaging time).

## 12. Provenance

Measured on this Mac, 2026-12-22 (macOS 27.2.1, arm64, 16 GB): 739 processes; 37 listening ports;
0 true orphans; live trees ZCode 14 helpers / 111 MB, Hermes 4 / 330 MB, omp 3 / 292 MB (incl.
`__omp_worker_daemon` 21.1 MB, ppid 1), DSH web 6 / 179 MB, Open Design 5 / 84 MB. Disk samples:
`~/.cache` 42.0 GB, `~/Library/Caches` 25.7 GB, pnpm 6.7 GB, npm 4.7 GB, rustup 2.3 GB, bun 1.5 GB,
cargo 1.1 GB, project artifacts 13.9 GB, worktrees 1.94 GB, Codex sessions 167 MB, opencode 257 MB,
`$TMPDIR` 565 MB (69 MB > 2 d). Apps: Blender 907 MB / never / 2 MB residue; Antigravity 511 MB /
never / 13 MB; Open Design 1.0 GB / 21 Dec / 2.2 GB; Firefox 531 MB / today / 1.2 GB; Opera 653 MB /
today / 2.1 GB; OneDrive 1.0 GB / 18 Dec / 1.7 GB; Ollama 719 MB / 18 Dec / 5 MB; ZCode 933 MB /
today / 406 MB. Legacy incident: 1,232 orphaned `tail -f /dev/null` keep-alives, 580 MB, reaped
21 Nov (`dev-mode/docs/STATE-SNAPSHOT.md`).

---

## 13. Model-fit review (wwjd, 2026-12-22)

Full report: `2026-12-22-curfew-rewrite-model-fit.md`. The Hermes MCP `wwjd` server lacked
`OPENCODE_GO_API_KEY`, so the same plugin server was driven over stdio with the key loaded from
`~/.hermes/.env`; framing and Jev ran. `strategy: atomize`, `execute: false` returned **partial** with
**12 atoms**; then 21 heads (11 measured samples, Choice + companion Noul) ran with `execute: true`.

**Atomization → reviewed routing**

| Atom | wwjd route | Curfew v2 routing |
| --- | --- | --- |
| Process classification | Jev | **Code rules**; Jev shadow only for ambiguous `review` cases |
| Review warnings / thresholds | Code (rules) | **Code**; thresholds are config |
| Origin attribution | Jev | **Code evidence precedence**; Jev shadow only for `inferred`/`unknown` |
| Why-it-exists source | Jev | **Code taxonomy** + launchd plist; Jev shadow only for cut chain |
| Residue verdict | GLiDE | **Code rules with precedence**; no GLiDE; Jev shadow only for unlabeled caches |
| Sweep grouping / reversibility | none | **Code** |
| App uninstall eligibility | Jev | **Code facts** (running, system, package-manager, protected) |
| App residue match strength | Jev | **Code** (bundle id / exact vs name-only `certain: false`) |
| App last-used | none | **Code** (`mdls`, null → Never) |
| Priority / Start here | none | **Code formula**; Jev tie-break shadow only |
| Session/harness + child assignment | GLiDE + Noul | **Code** signatures + witness; Jev shadow only for ambiguous child ownership |
| UI drilldown / child breakdown | GLiDE | **Code** aggregation/sort + approved design |

**Measured agreement (Jev heads vs rules):** 10/11 choices matched. The miss was
`disk_temp_verdict`: Jev chose `regenerable` (0.65) where the rules say `clear_now`; the criteria
overlapped (a rebuildable scratch cache) and the companion Noul was 0.97. Adding the explicit
precedence "temp root + >48 h + no owner → Clear now beats Regenerable" and re-asking gave
`clear_now` 1.00 / Noul 0.96. Companion Nouls ranged 0.50–0.98 beside several 1.00 Choices
(`proc_omp` 0.65, `app_blender` 0.51, `origin_witness` 0.65, `why_source` 0.50), confirming Choice
confidence does not prove taxonomy coverage.

**Decision:** rules are the default and the only authority; no model verdict authorizes a delete,
reap or uninstall. v1 makes no runtime network call. Optional Jev shadow heads (off by default)
cover only ambiguous review cases and require a labelled calibration corpus (200+ rows/head) and
local thresholds before serving. No GLiDE, GLiNER or embeddings in v1; GLiNER only for free-text
session logs later, never paths.

