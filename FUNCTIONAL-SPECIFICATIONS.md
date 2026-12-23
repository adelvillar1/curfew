# Curfew v2 — Functional Specifications (as built)

**Artifact:** `~/Projects/curfew` at `b1dbb22` (Curfew 2.0.0 + N5a Startup/MCP polish). This document specifies the behavior of the shipped code, not the original wish-list. Companion docs: `DESIGN.md` (visual/interaction system), `docs/known-issues.md` (open items and evidence), `docs/features/startup-mcp.md` (user-facing guide to the two new views), `docs/plans/2026-12-22-curfew-rewrite.md` and `docs/plans/2026-12-23-startup-mcp-visibility.md` (plans + Evidence).

**Baseline verified for this document (2026-12-23):**

```text
$ ~/.blood/bin/blood --version
blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)

$ ~/.blood/bin/blood test
ok listed=0 picked=189 executed=133 passed=189 failed=0 skipped=0 refused=0 cached=56
```

Plan Evidence records the full command log per milestone (M0–M5b2a; N0–N4, N5a for Startup/MCP). The installed app (`~/Applications/Curfew.app`, `dev.curfew.app`, 2.0.0) and the last real scan were captured on 2026-12-23. Real-machine **sweep/reap/uninstall/restore and any startup/MCP action has not been executed**: those paths are verified against fixture corpora and TempDir stores (KI-25, KI-33, KI-31).

---

## 1. Scope and non-goals

Curfew is a single-user, read-only-by-default macOS console for what coding-agent sessions, builds and their launchd/MCP infrastructure leave behind: processes, listening TCP ports, disk caches/artifacts/worktrees, agent session stores, installed applications with their residue, **startup items (launch agents, daemons, login items)** and **MCP servers with harness usage**. It shows verdicts with measured bytes and evidence, previews every action, journals intent before acting, verifies the postcondition, and can restore what was quarantined.

Out of scope / not done in v2:
- run with root, install a privileged helper, or act on `/Library` third-party jobs (shown `Admin required`, inspect only); it **does** disable/enable/quarantine **user** LaunchAgents (§4.6) and remove login items through System Events;
- change source, git history, MCP harness source/config outside its own guarded adapter paths, or remote-access configuration;
- delete user data, overwrite files on restore, or act on `/System`, `/usr`, app bundles (except an explicit uninstall), `.git`, `~/.ssh`, Tailscale state, `~/.hermes/**` runtime/cache, Curfew's own store, the current session cwd, or live-held paths;
- dump environment variables or make network calls (no runtime network path exists; model-fit shadow heads are off and absent; Startup/MCP is rules-only — no Jev/GLiDE/GLiNER/embeddings/LLM). Scans read measured metadata only; the MCP config readers parse config files in order to name entries, commands and hosts, and never emit env values, `env_vars`, API keys, tokens or URL queries;
- expose an Apple menubar item, a Memory view, or a `curfew tui`. The Memory view, restart app/service and the explicit AI-alternatives advisor are queued in `docs/plans/2026-12-23-memory-relief.md` and are **not built**; `curfew apps` exists since burn-down A (KI-54).

Storage root: `~/Library/Application Support/Curfew/v2/` (`journal.jsonl`, `quarantine/<date>/<qid>/…`, `witness/…`). The rescan cache is a sibling at `~/Library/Application Support/Curfew/scan-cache.json`. Both locations are inside the model's `curfew-store` protected path.

---

## 2. Install, first run, and app lifecycle

### 2.1 Packaging and install

`scripts/package-app.sh [--out DIR] [--install] [--force] [--no-build]`:

1. Builds `curfew.app.main` into `<out>/curfew-ui` with Blood (skipped with `--no-build`).
2. Assembles `<out>/Curfew.app`:
   - `Contents/MacOS/Curfew` (built binary, mode 755),
   - `Contents/Resources/Curfew.icns` (`scripts/Curfew.icns`),
   - `Contents/Info.plist` from `scripts/Info.plist` with `@VERSION@ = 2.0.0` and `@BUILD@ = short git HEAD`; bundle id `dev.curfew.app`, name/display `Curfew`, executable `Curfew`, `LSMinimumSystemVersion 14.0`, `NSHighResolutionCapable true`, category utilities.
3. Ad-hoc codesigns (`codesign --force --deep --sign -`) and strictly verifies (`codesign --verify --deep --strict --verbose=2`).
4. `--install` copies the bundle to `~/Applications/Curfew.app` and re-verifies its signature. It prints the binary and icon SHA-256.

Replacement rules:
- If `<out>/Curfew.app` exists, it is only replaced when its bundle id is `dev.curfew.app`; the old build output is moved to `<out>/Curfew-prev.app`.
- If `~/Applications/Curfew.app` exists:
  - bundle id `dev.curfew.menubar` (the legacy v1 app) → refuse, exit 73, never deleted, even with `--force`;
  - another id that is not `dev.curfew.app` → refuse, exit 73 unless `--force`;
  - `dev.curfew.app` → removed and replaced with the new bundle (KI-49).
- Script exit codes: 64 usage, 66 missing built binary, 69 Blood not found, 70 bundle-id mismatch, 73 refused replacement.

Legacy handling (KI-1, resolved in M5b2a): the v1 0.2.1 menubar app was **moved, not deleted**, from `~/Applications/Curfew.app` to `~/Applications/Curfew-legacy-0.2.1.app` (mtime Nov 30 09:53; bundle id `dev.curfew.menubar`, 0.2.1, `CurfewRepoPath=/Users/alejandrodelvillar/Projects/dev-mode`; executable SHA-256 `f7e3d0f760336748e0e9984a3ad971f5f6df0062ad07474398b7d7642dc050ae`; codesign valid). The M0 spike bundle `~/Applications/Curfew-v2-spike.app` (`dev.curfew.spike`) is untouched. The installed v2 bundle is `~/Applications/Curfew.app` (`dev.curfew.app`, `Curfew`, 2.0.0, binary SHA-256 `715520d8…c0fc` per M5b2a evidence, ad-hoc signed).

### 2.2 Launch and first run

- `open -n ~/Applications/Curfew.app` (or the built `build/Curfew.app`/`build/curfew-ui`) opens a single window `Curfew — residue`, initial 1280×880 (min 1024×720), night theme by default. The process runs as the invoking user (evidence: uid 501, no root). No launchd agent, login item, or helper is installed.
- At startup the app calls `chdir($HOME)` before scanning so a Finder/open launch (cwd `/`) does not make every path look under the current session cwd (KI-15 mitigation; the model also ignores `/`, `/Users`, and `$HOME` as protected cwds).
- The first frame is the **Scanning this Mac** state (nothing is shown until a read completes). `drive()` runs the startup scan between `Runner.next` turns; the read-only scan is `curfew.scan.collect(false)`, i.e. it may use/refresh the rescan cache.
- A completed scan shows the loaded Overview. If a fixture path is unreadable (`CURFEW_FIXTURES`), content shows "Cannot read the scan" + the error.
- First loaded scan on this Mac (M5b2a capture): `Processes 806 · Ports 37 · Disk 108.7 GB · Sessions 4 trees · Apps 108`, `Witness not started`, `Last scan 12:53 · 9164 ms`, "73 unreadable path(s) named in the scan. Totals are lower bounds."; window title `Curfew — residue`, 1280×880. Read-only; quitting leaves the scan cache only.
- Store reads (journal, quarantine list, witness ledger) happen when the app loads the store (initial scan completion and after apply/restore or when entering Sweep). Viewing an empty store never creates `v2/`. A real launch writes `~/Library/Application Support/Curfew/scan-cache.json` on a **complete** scan (evidence: 135,370 B, Dec 23 06:54). The sweep journal/quarantine are created only when an apply/restore actually runs.

### 2.3 App QA / capture overrides

Environment overrides read at launch (`packages/curfew.app/main.blood`):
- `CURFEW_THEME=paper`; `CURFEW_VIEW=processes|ports|disk|sessions|apps|sweep`; `CURFEW_DRILL=<bucket key>`; `CURFEW_SIZE=WxH` (accepted only if `W>=1024` and `H>=720`).
- `CURFEW_FIXTURES=<dir|file.json>` loads the scan from a fixture corpus instead of real collectors; `CURFEW_STORE=<dir>` overrides the store root (journal/quarantine/witness).
- When **both** `CURFEW_FIXTURES` and `CURFEW_STORE` are set, the QA harness becomes active: `CURFEW_QA_SELECT` (comma-separated ids), `CURFEW_QA_PREVIEW`, `CURFEW_QA_APPLY`, `CURFEW_QA_UNINSTALL=<app>`, `CURFEW_QA_UNINSTALL_CONFIRM`, `CURFEW_QA_RESTORE=<qid>`, `CURFEW_QA_RESTORE_CONFIRM`, `CURFEW_QA_LIVE_REAP` drive the **same** `on()` messages as clicks (with live reap identity capture enabled for a real spawned test pid). This is a test-only surface, not a product feature (KI-31). The fixture report is static after apply; file truth lives in the TempDir store (KI-31).

---

## 3. Scan lifecycle

`curfew scan [--json] [--fixtures DIR|FILE.json] [--fresh]`; the app runs `collect(false)`.

### 3.1 Collectors and tool contract

Read-only. Every helper is invoked by absolute path (`/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl`, `/usr/bin/plutil`, `/usr/bin/mdls`, `/usr/bin/git`, `/usr/bin/du`, `/usr/bin/id`, `/usr/sbin/sysctl`) — never through `PATH`. No file contents are read; no root; no network.

- **Processes:** one `/bin/ps -axo pid=,ppid=,uid=,rss=,etime=,time=,stat=,tty=,sess=,command= -ww` snapshot. Ancestry is memoized per scan.
- **Listening ports:** `/usr/sbin/lsof -nP -F pcPn -iTCP -sTCP:LISTEN`; dual-stack rows collapse per port, public bind address preferred.
- **Cwd, open files, file holders:** one `/usr/sbin/lsof -nP -F pcfan` pass (access mode `a` included: write holders = `w`/`u`/missing, read-only/mapped = advisory).
- **launchd:** `/bin/launchctl list` + `/bin/launchctl print system` membership; plist index over `~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons`, `/System/Library/LaunchAgents`, `/System/Library/LaunchDaemons`; `plutil -convert json -o -` batched metadata for running labels (budget 220 `plutil` calls); `SockServiceName` + `launchctl print <domain>/<label>` only for PID-1 listeners.
- **Worktrees:** `git -C <repo> worktree list --porcelain` over a bounded set of project repos (≤40 repos / 60 projects), plus last commit time and `status --porcelain` count.
- **Sessions:** harness store roots and signatures for Hermes, Codex, Claude, OpenCode, ZCode, omp (`~/.omp`, `~/Library/Application Support/Tern/omp`), DSH (`dev.dsh.bridge`, `dev.dsh.web`); attribution may be `Observed` only from the witness ledger, `Logged` from session-store/cwd evidence.
- **Apps:** `/Applications`, `~/Applications`, `/Applications/Utilities`, `/System/Applications`; `plutil` for bundle id/version; batched `mdls` for `kMDItemLastUsedDate` (`(null)` → none/Never, non-UTC rejected); bundle and residue sizes from the same disk measurement pool.
- **Disk measurement:** metadata-only walk with the Blood FFI `getattrlistbulk(2)` walker (`bulk.blood`), hardlink-deduped per root by `fileid` when `linkcount > 1`, 8-way `for_n_bounded` task split, alias detection for roots whose paths repeat, `du -sk` fallback only for roots the bulk walker cannot start. Roots: cache/temp/artifact roots (known before process facts), apps, session stores, worktrees. Bytes match `du -sk` on sampled roots (uv 16,282,252 KB; sccache 10,420,424; pnpm 6,878,064; `~/.zcode` 10,195,264). Symlinked roots are recorded as `SymlinkFact` and never followed.
- **Hung media cache guard (KI-14):** `~/Library/Caches/com.apple.Music` and `com.apple.TV` (and anything under them) are never opened; they are named as unreadable-path Errors with a note and count as 0 bytes.
- **Overlap (M2g):** the facts-root walk runs concurrently with the facts collectors and the walk of collector-discovered roots; aliased roots are measured once.

### 3.2 Rescan cache

- Path `~/Library/Application Support/Curfew/scan-cache.json`; atomic write; TTL 120 s; bound to cache version + hostname; ignored on version/host/clock mismatch, on `--fixtures`, and never written for an incomplete scan. `--fresh` forces a full walk.
- A cached root is reused only when its own **directory mtime** and key match; cached unreadable-path errors and hardlink dup counts are re-emitted so a warm scan reports the same errors/items as the cold scan. Deep changes inside a stable root are not seen until TTL expiry or `--fresh` (KI-13).
- On this Mac: cold full scan **9.62–9.81 s** quiet (9.5–10.7 s under load 3–4; disk walk ~8.8–9.4 s of it); warm rescan **0.7–1.2 s** (672/673 roots reused); the `<10 s` C1 gate is met on a quiet host and is host-dependent (KI-6/KI-12).

### 3.3 Completeness, errors, notes

- `scan` is `"complete"` unless a collector failure occurred (recorded in `meta.incomplete_reasons`) or the corpus metadata carries `scan: "incomplete"` / unreadable paths. Collector-level incomplete reasons visible in code: `processes: /bin/ps failed …`, `ports: /usr/sbin/lsof -iTCP -sTCP:LISTEN failed …`, `file holders: /usr/sbin/lsof -F pcfan failed …`. `curfew scan` exits 1 for an incomplete scan; the app shows the amber "Scan incomplete — totals are lower bounds" banner.
- Per-path permission denials under allowed roots (TCC-protected Cache/Containers/Temp dirs) are **Errors** named in `Errors` (bounded ≤200–300), with a note that disk totals are lower bounds. They do **not** make the scan incomplete and never turn into "no findings". Real scans name 71–79 such paths (KI-7).
- `Notes` carry the collector provenance line, phases/timings, rescan-cache line, hardlink dedupe/fallback/alias lines, and `incomplete reason: <reason>` lines for incomplete scans. `Version` in the report is `2.0.0-m2` (the scan contract version).
- `scan --json` top-level shape: `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, scan, totals, Items, Apps, Errors, Notes}`. `Total` equals `Items.len()`. Every item carries `id, category, title, bytes, age_secs, verdict, action, origin, confidence, evidence, rule` (+ `restore` for disk/worktree/session items). `Filters` defaults to empty/false.
- `totals` = per-verdict byte sums over **all items** (a process item's bytes are its RSS; ports are 0) plus `processes`, `ports`, `items`, `apps` counts. The Overview/Disk byte figures use the UI digest, which sums **disk/worktree/session items only** (see §4.1 and §5). Both reconcile with their own item sets; do not compare CLI `totals.review` directly to the UI "Needs review" figure without noting that CLI includes process RSS.
- Ground-truth checks: process count tracks `/bin/ps` (± churn), port count equals the unique set of `lsof -iTCP -sTCP:LISTEN` ports (37 on this Mac), sampled root bytes equal `du -sk`. Live totals change between runs because of disk churn and write-intent live-held carve rows (KI-9 resolved; read-only holders advisory only); e.g. M2b `clear_now=117,841,920 regenerable=73,097,048,064 review=24,084,344,832 keep=31,308,261,376` vs M3b `clear_now=123,154,432 regenerable=73,097,048,064 review=27,751,673,856 keep=24,405,024,768`.

### 3.4 Fixtures (test override)

`--fixtures DIR` (or a `.json` file) loads a fixture corpus instead of running collectors; the loader resolves a directory to `corpus.json`. Default app fixture path `<DIR>/corpus.json` when not ending in `.json`. Fixture scans are deterministic; `fixtures/scan.golden.json` is pinned byte-identical. Fixture plans skip live reap identity enrichment (KI-22). A malformed/missing fixture is exit 5 (see §8).

---

## 4. Verdicts, rules, and the protected set

### 4.1 Verdict semantics

| Verdict | UI word | Default action | Reclaim behaviour |
| --- | --- | --- | --- |
| `ClearNow` | "Clear now" | Reclaim (disk) / Reap (process) / Inspect (other) | Disk: permanent delete; preselected on Disk/UI. Process: reap only after Sweep preview+confirm. |
| `Regenerable` | "Regenerable" | Reclaim (disk) | Permanent delete; explicit selection only; rebuild/detection cost shown. |
| `Review` | "Needs review" | Inspect (disk build/session history: Quarantine) | Never preselected; explicit selection (`--id` CLI, checkbox UI); quarantine move when actionable. |
| `Keep` | "Keep" | Inspect/None | Never offered; checkboxes disabled; protected or live. |

UI byte figures (Overview metrics, atlas, Disk hero/rail count) aggregate disk + worktree + session-item bytes by verdict (`prep.digest`), excluding process/port items. Bucket verdict in the atlas = dominant verdict by bytes inside that bucket (`review >= regen && review >= clear` → Review; `regen >= clear` → Regenerable; else ClearNow; empty → Keep), with the minority share named in the bucket summary.

### 4.2 Process rules (`curfew.model/process.blood`)

Evaluated in this order:
1. **Protected** → Keep, rule `proc.protected:<reason>`: `protected_reason` set by the model for Curfew's own process/ancestors, protected base names (`launchd`, `loginwindow`, `WindowServer`, `sudo`, `tmux`, `screen`, `Terminal`, `iTerm2`, `sshd`, `tailscaled`, `Tailscale`, `ssh`), PID 1 (`launchd`), and `/System/`, `/usr/sbin/`, `/sbin/` executables.
2. **launchd service** (`launchd_label` present) → Keep `proc.launchd_service` (Logged).
3. **App-owned** (`app_owned` or an ancestor executable under `.app/Contents/`) → Keep `proc.app_owned` (Observed).
4. **Session-owned** → Keep `proc.session_owned`: same session as current scan session (Observed); witness-observed under a live root (Observed); logged session is a live session (Logged).
5. **Candidate** (parent gone = ppid 1, chain `parent_exited`, or parent absent; chain not unreadable; uid == caller uid):
   - `ClearNow` / Reap `proc.orphan_clear` only when: known agent-spawned command class (`node`, `bun`, `deno`, `tsx`, `playwright`, `python`, `python3`, `npm`, `python3.*`, `tail -f /dev/null`, `__omp_worker_*`, or a command containing `tsx`); not the omp daemon helper (`__omp_worker_daemon`); no listening port; no open user files; age > 60 s; and **ended-session evidence** (witness observed with root exited, or logged session in ended sessions).
   - Review `proc.candidate_port` (holds a listening port), `proc.daemon_helper` (omp worker daemon; origin `omp`), `proc.candidate_no_evidence` (no ended-session evidence), or `proc.candidate_review`.
   - Confidence: Observed (witness) > Logged (session record) > Inferred (agent-spawned pattern) > Unknown.
6. Otherwise Keep: `proc.other_uid` when parent gone but uid differs; `proc.keep` otherwise.

`reap_guard` (re-checked at plan and signal time): ClearNow + Reap + `proc.orphan_clear`; no launchd label; uid == caller; parent gone (`parent_exited` or ppid 1/absent); source kind Init or Unknown; no ports; no file holders; pid present.

**Warnings** are review reasons only, never verdicts: `zombie_or_stopped`, `public_bind` (0.0.0.0 / :: / * / [::]), `root` (uid 0), `high_rss` (> 1 GB), `high_cpu` (> 2 h CPU time), `long_uptime` (> 90 d), `temp_cwd` (cwd in `/tmp`, `/var/tmp`, `/private/*`, `/dev/shm`, `/var/folders/**`, or `/` for a non-launchd process), `temp_exe`, `deleted_binary`, `dyld_injection`, `no_supervisor` (Init/Unknown source, ppid 1, no launchd label, not protected), `parent_exited`, `name_mismatch` (label tail vs executable basename heuristic — noisy on this Mac, KI-4). On this Mac ~486–498 of ~790 processes carry at least one warning; root/no_supervisor/temp_cwd/name_mismatch dominate.

### 4.3 Port rules (`curfew.model/port.blood`)

- Owner pid is a **dead loaded launchd job** (`dead_label`) → Review, rule `port.dead_job` (Logged).
- No owner pid → Review `port.unowned` (Unknown; "gap, never hidden").
- PID 1 owner: exactly one socket job claims the port → Keep `port.socket_job` (Logged; source = that launchd job; note `Sockets: port N (launchd starts <program> on a connection)`); two or more claim it → Keep `port.socket_job_ambiguous` (Inferred; "stays launchd"); zero claim it → Keep `port.launchd` (Logged).
- Owner pid not in the process table → Review `port.missing_owner` (Unknown).
- Owner process: resolved through `decide_process`; ClearNow → `port.orphan_clear`; Review → `port.orphan_review`; otherwise Keep `port.owner_keep`.
- Warnings: `public_bind` when the listen address is public. On this Mac 37/37 ports are `port.owner_keep` (no PID-1 listener, no dead-job listener); the socket-job/dead-job/unowned rules are fixture-proven only (KI-8).

### 4.4 Disk rules (`curfew.model/disk.blood`)

Thresholds: temp clear age 48 h; repo stale 21 days; artifact stale 14 days.

Protected set (`disk_protected_reason`, checked in order; Keep, never selectable): `~/.hermes/**` (`hermes-protected`, bytes forced to 0 — never counted), Curfew's store `~/Library/Application Support/Curfew` (`curfew-store`), `/System` and `/usr` (`system-path`), app bundles (`app-bundle`: a path inside `.app/Contents` or a direct child of an Applications dir — a cache dir merely ending `.app` is not a bundle), remote access (`~/.ssh`, `/etc/ssh`, Tailscale state), any `.git` path segment, the current session cwd subtree (`current-session-cwd`, only when cwd is a real directory under `$HOME`; `/`, `/Users`, `$HOME` do not protect — KI-15 fixed), and live-held write intent (`live_held` flag / write holders from `lsof -F pcfan`; a root with write-held paths carves the held subtree(s) into `Keep / disk.protected:live-held` rows and keeps the rest reclaimable with `held_paths`; more than 16 held paths are grouped by nearest parent subtree under the root into ≤16 rows; safe-delete preserves those paths; read-only/mapped holders are advisory annotations only, never Keep). Protected items are Keep with their bytes counted except Hermes (0).

Allowed roots (`path_is_safe` also refuses non-absolute paths and any `..`): `/tmp`, `/var/tmp`, `/private/tmp`, `/private/var/tmp`, the scan temp root, `~/.cache`, `~/.npm`, `~/Library/pnpm`, `~/.bun`, `~/.cargo`, `~/.rustup`, `~/Library/Caches`, `~/Library/Developer`, `~/Library/Logs`, `~/Projects`, `~/.local/share/opencode`, `~/.codex`, `~/.claude`, `~/.omp`, `~/Library/Application Support/Tern/omp`. Symlink resolution walks recorded `SymlinkFact` prefixes (≤16 hops); `is_selectable` requires ClearNow/Regenerable, safe path, and a protected-free resolved target. The UI also blocks Keep checkboxes.

Item rules:
- Protected → Keep `disk.protected:<reason>`.
- Live owner (session/process owner recorded) → Keep `disk.live_owner`.
- Temp root older than 48 h (strictly `> 48 h`) → **Clear now** `disk.temp_precedence`; "Clear now beats Regenerable". Exactly 48 h does not qualify.
- Temp root ≤ 48 h: known regenerable label → Regenerable `disk.regenerable`; otherwise Keep `disk.temp_recent`.
- Disposable labels (`node-compile-cache`, `tsx-cache`, `dsh-workspace-changes`, `swift-generated-sources`, `dead-session-scratch`) → Clear now `disk.disposable`; restore text "deletion is permanent".
- Regenerable labels (`uv-cache`, `huggingface`, `hy3dgen`, `sccache`, `homebrew`, `pnpm`, `npm`, `rustup`, `bun`, `cargo`, `browser-cache`, `playwright`) → Regenerable `disk.regenerable`; rebuild cost is label-specific: uv wheels / model weights / models / caches rebuild on demand / packages re-download / browsers re-download ("deletion is permanent; …").
- `worktree` label: dirty files > 0 → Review `disk.worktree_dirty` (note includes uncommitted count; "git worktree remove refuses dirty; inspect first"); clean → Keep `disk.worktree_clean`.
- Build output (label `build-output` or repo last commit known): repo age > 21 d **and** artifact mtime age > 14 d → Review, action Quarantine `disk.build_stale` (note carries both ages; "rebuild; quarantine move is restorable"); otherwise Keep `disk.build_warm` ("stays warm").
- Session history labels (`codex-sessions`, `opencode-store`, `claude-projects`, `omp-store`) → Review, action Quarantine `disk.session_history` ("quarantine move is restorable; history kept").
- Unlabeled path under a cache root (Library/Caches, `.cache`, `.npm`, Library/pnpm, `.bun`, `.cargo`, `.rustup`, Library/Developer, Library/Logs) → Review `disk.unlabeled_cache` (Inferred, "inspect first").
- Else Keep `disk.keep`.

Worktree items (`curfew.model.worktree_item`): Review when dirty (`worktree.dirty`), merged (`worktree.merged`), or older than 21 d (`worktree.old`); else Keep `worktree.clean`. Never removable automatically; action is Inspect.

Session-store items (`curfew.model.session_item`): Hermes → Keep `session.hermes_protected`, bytes 0, "~/.hermes is protected: never counted or swept"; live → Keep `session.live`; history → Review, action Quarantine `session.history`. Confidence: witness events > 0 → Observed; logged events > 0 → Logged; root pid present → Inferred; else Unknown. On this Mac: 4 live/protected session rows (ZCode, Hermes, OpenCode, omp) and history rows for Codex, Claude, etc.; sizes vary by store (e.g. Codex sessions 166–174 MB, `~/.zcode` 10.44 GB).

Note: `keep` bytes include non-zero protected Keep disk items (app bundles, `/System`, etc.), while Hermes and Curfew's store stay 0. Write-held disk paths are protected by write intent only (`w`/`u`/missing mode) and carved into `Keep` subtree rows while the remainder of the root stays reclaimable (`held_paths` on the item/plan/apply; safe-delete preserves them; quarantine/uninstall refuses them). Read-only/mapped holders are advisory and never flip a verdict. Real 3-run spread after KI-66: `disk.protected:live-held` 1.208 GB (94 rows: 93 carve/group rows + 1 zero-byte whole-root socket; Firefox cache now a Regenerable root 48,955,392 B with 2 grouped held rows 1,093,881,856 + 71,860,224 B = 1,165,742,080 B instead of the 1.216 GB whole-root fallback), `regenerable` 75.34–75.39 GB across three runs (KI-9 resolved, KI-66 resolved). Fallback remains only when >16 distinct parent groups cannot coalesce under the root, held==root, or unscoped write intent.

### 4.5 Apps and uninstall rules (`curfew.model/apps.blood`, `curfew.scan/apps.blood`)

Eligibility order:
1. Protected: name `Hermes`, `Hermes Agent`, `Curfew`, `Curfew-v2-spike` → `Protected` ("Protected (Hermes/Curfew) — never uninstalled").
2. `/System/…` → `System` ("System app — refused").
3. `/opt/homebrew/Caskroom/…` or name `Homebrew` → `PackageManager` ("Package-manager managed — refused").
4. Any running pid whose executable/command is under the bundle → `Running` ("Running — quit first").
5. Else `Normal` (`Uninstallable`).

Last-used date comes from Spotlight `kMDItemLastUsedDate` via batched `mdls`, length-checked per batch against its arg count (a shortfall re-queries trailing paths per path; KI-57). A null date (or zero) is shown as **Never**, never guessed. On this Mac 67 of 108 apps had no date (Never; 1 unreadable by mdls), and every app matched a per-path mdls check.

Residue map (existing paths only): `~/Library/Application Support/<name|id>`, `~/Library/Caches/<id|name>`, `~/Library/Preferences/<id>.plist`, `~/Library/Saved Application State/<id>.savedState`, `~/Library/LaunchAgents/<id>.plist`, `~/Library/Logs/<name>`, `~/Library/Containers/<id>`, `~/Library/Group Containers/*<id>*`, `~/Library/HTTPStorages/<id>`, `~/Library/WebKit/<id>`, `~/Library/Application Scripts/<id>`, `~/Library/Cookies/<id>.binarycookies`. Matches by bundle id (or exact) are `certain: true`; name-only matches are `certain: false` ("possible residue"). The UI "Total" shows bundle + **all** residue; the uninstall plan moves the bundle + **certain** residue only, and lists name-only residue as a note (never counted in the plan total).

Uninstall plan (`curfew.exec.plan_uninstall`): refuses unknown app, non-Normal eligibility, protected names/paths (`~/.hermes`, Curfew store, bundle path containing `/Hermes` or `/Curfew`, `/System`), bundle not ending `.app` or not under `/Applications/` or `$HOME/Applications/`, and any unsafe (protected/outside allowed root) residue path. One `Uninstall` entry: id `app:<name>`, target bundle path, paths = bundle + certain residue, rule `app.uninstall`, reversible `true`. Uninstall never deletes: it moves paths to quarantine (restorable).

---

### 4.6 Startup items (`curfew.model/startup.blood`, `curfew.scan/startup.blood`)

**Sources (host-conditional counts).** `~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons` read with `/usr/bin/plutil -convert json`; `launchctl list` / `launchctl print-disabled` / `launchctl print gui/<uid>/<label>`; System Events login items (`name, path, hidden`). Labels loaded in `launchctl list` with no local plist are `unregistered` (inspect only). Apple `/System` jobs and `com.apple.*`/`application.com.apple.*` labels with no local plist are counted and hidden (Apple hidden). **Measured on this Mac (2026-12-23):** 34 user agents (32 plists + 2 strays), 7 `/Library/LaunchAgents`, 11 `/Library/LaunchDaemons`, 8 login items, 19 unregistered loaded labels, 912 Apple hidden. Counts are facts about the host, not constants.

**Fields:** kind (`agent|daemon|login_item|unregistered`), scope (`user|system|login|apple`), plist path, label/name, program + args (redacted display), trigger summary (RunAtLoad / KeepAlive / StartInterval / StartCalendarInterval / WatchPaths / QueueDirectories / MachServices / Sockets), state (`running` + pid + RSS, `loaded idle`, `disabled`, `missing program`, `unloaded`, `login item`), runs, last exit, holding (processes, summed RSS, ports), owner/vendor (associated bundle/app or custom).

**Program-target resolution:** beyond `ProgramArguments[0]`, script targets behind interpreters (`/bin/bash <script>`, `zsh -lc`, `osascript -l JavaScript -e …`, `node <script>`, `python3 <script>`) are resolved; a missing script path is a missing target. This is why `com.dsh.restart-head-once` (present `/bin/bash`, missing `/tmp/dsh-restart-head-once.sh`, exit 127, runs 1) is **Orphaned**.

**Verdict precedence — first match wins:** `Protected` (Apple / Hermes / Curfew self) → `Retired app` (plist or label belongs to a retired app/legacy version not used by the current app) → `Restart loop` (last exit ≠ 0 and runs ≥ 3) → `Orphaned` (program/script target missing) → `Admin required` (`/Library` third-party) → `Disabled` (`Disabled` flag or `launchctl print-disabled`) → `App-managed` (current app/vendor-owned) → `Normal`. The precedence is a code rule and is fed to the model-fit review explicitly (§10).

**Roles of measured items on this Mac:** `com.adelvillar1.curfew-menubar` — legacy 0.2.1 label whose plist now points at the installed `Curfew.app --background`, **not running** → `Retired app` with the exact warning `legacy 0.2.1 label; this plist now points at the installed Curfew.app with --background; v2 does not use it; not running.`; `com.dsh.web` → `App-managed` (owner dsh); `ai.hermes.gateway` → `Protected`; `local.agent-config-backup` → `Normal`; `/Library` third-party jobs → `Admin required` (inspect only).

**BTM gap:** Background Items (SMAppService/BTM) are not enumerated because `/usr/bin/sfltool dumpbtm` hung > 20 s on this host. `sfltool` is **never invoked** (a test asserts the scan/action sources never name the binary). The app shows `Background Items list unavailable — open System Settings → General → Login Items` with a button that opens `x-apple.systempreferences:com.apple.LoginItems-Settings.extension`.

**Actions (preview → journal intent → act → verify → outcome; dry-run default; no root; no auto):**
- `Disable` user LaunchAgent: `launchctl disable gui/<uid>/<label>` + `launchctl bootout gui/<uid>/<label>` (bootout skipped with a note when not loaded); `Enable` reverses with `launchctl enable` + `launchctl bootstrap gui/<uid> <plist>`. Rollback on failure (a failed bootout re-enables; a failed bootstrap re-disables).
- `Quarantine` user plist: bootout, move the plist to `<store>/quarantine/<date>/<qid>/` with `manifest.json` + `startup.json` (bytes and mode preserved, never deleted); `restore` puts it back and optionally re-bootstraps; second restore → `already-restored`.
- `LoginRemove`: System Events `delete login item "<name>"` (list → delete → re-list to verify); not auto-reversible.
- **Guards / refusals (before any command runs):** `refused:root-not-allowed` (uid 0), `refused:protected-apple`, `refused:protected-hermes`, `refused:protected-curfew-self`, `refused:protected-ancestor` (a running pid in Curfew's own ancestor chain), `refused:admin-required` (`/Library`, Apple system), `refused:unregistered` (loaded label without plist), `refused:not-found`, `refused:path-escape` (symlinked plist/LaunchAgents dir/`..`), `refused:plist-parse-error`, `refused:label-mismatch`, `refused:invalid-label`, `refused:invalid-login-name`, `refused:wrong-kind`, `refused:apple-event-denied` (System Events denied; nothing changed), `journal-unreadable` (stop before mutating). Action exit codes: 0 dry-run/ok, 1 failed, 2 not-found, 3 apple-event/permission denied, 4 refusal/conflict/invalid, 5 journal unreadable, 6 unregistered (inspect only).
- **Reversibility:** disable ↔ enable; quarantine → restore (same volume required for mode preservation, KI-72); login item removal is not auto-reversible.

### 4.7 MCP servers (`curfew.model/mcp.blood`, `curfew.scan/mcp.blood`, `curfew.scan/mcp_edit.blood`, `curfew.exec/mcp_actions.blood`)

**Process inventory:** running processes matched by MCP argv/executable (`mcp` subcommand, `mcp_server.py`, `*mcp*.mjs`, `daemon-cli.mjs mcp`, `--od-mcp-managed`, or an exact config command/args), parent ancestry, launchd label, RSS/age/ports. Noise is excluded token-wise (shell wrappers, Curfew's own `mcp` verb, browser `webmcp` flags, crashpad annotations, `tail …/mcp.log`).

**Config readers (read-only, no secrets):** Hermes `~/.hermes/config.yaml` `mcp_servers`; Codex `~/.codex/config.toml` `[mcp_servers.*]`; OpenCode `~/.config/opencode/opencode.json` `mcp`; Claude `~/.claude.json`/`~/.claude/settings.json`/project `.mcp.json`; omp `~/.omp/agent/mcp.json`; ZCode `~/.zcode/cli/config.json`; **DSH is read-only/manual** (no safely parseable MCP server config — attribution comes from the observed parent only). Emitted: name, transport, command path, redacted args, URL **host only**, enabled. Never emitted: env values, `env_vars`, API keys, bearer tokens, URL query/paths. A JSON parse failure yields `error: "malformed"`, never raw bytes.

**Harness attribution:** *configured* (a config entry names the server) and *observed* (a running pid's parent chain sits under a harness gateway/web process or launchd label). Chips show the source (`cfg`, `obs`, `cfg+obs`); shared servers list every harness; `launchd`/`app-managed` owners appear as their own chip. Same canonical command groups rows; same name with a different command stays separate.

**Status precedence — first match wins:** `Broken` (config command/script path missing) → `Orphaned` (running MCP process with no harness config reference, **no observed harness parent** and no launchd/app owner) → `Disabled` (`enabled=false`, not running) → `Remote idle` (URL entry, no local process; never probed) → `App-managed/launchd` (launchd job or app-owned MCP without a harness config) → `In use` (running and referenced by a harness config or observed parent) → `Configured idle` (enabled config, no process; a stdio server may start on demand — **not called unused**). "Not started since boot" is an observation, never a verdict. Review queue = Disabled / Orphaned / Broken; any entry can be explicitly uninstalled.

**Host time-shift (recorded, not padded):** the fixture golden pins the approved gate set (15 running servers: DSH 10 / Hermes 3 / launchd-app 2, 3 shared, config entries Hermes 6 / Codex 3 / OpenCode 1 / Claude 0); the N2 live re-measure on this Mac reported 18 running (DSH 10 / Hermes 5 / launchd-app 2 / wwjd 1), 5 shared, 15 config entries (Hermes 6 / Codex 3 / OpenCode 1 / Claude 1 / omp 1 / ZCode 3) because harnesses had spawned more children and configs existed. Fixture counts are not a promise about the host.

**Uninstall (preview → journal intent → act → verify → outcome; dry-run default; no root; no auto):** the preview names the selected harness entries, config paths, pids + RSS, install source, the shared-harness warning ("shared by … — removing from <h> leaves … untouched") and the harness-reload note. For a config entry: back the whole file up (0600) into a 0700 quarantine dir, remove only the named entry through the format adapter (Hermes YAML, Codex TOML, OpenCode/Claude/omp/ZCode JSON), preserve unrelated keys/comments/formatting, re-parse + validate, atomic replace, roll back on failure. Running processes of the selected harness are stopped after the config edit: pid identity re-checked with `/bin/ps`, `SIGTERM` only, up to 10 polls × 500 ms (≤ 5 s), **no SIGKILL**, no harness or gateway restart (a new session picks the change up); `partial:still-running`, `partial:pid-identity`, `partial:kill-failed` otherwise. Optional install-dir quarantine only for a user-local versioned dir `~/.local/share/<tool>/<version>` (second explicit confirmation `--quarantine-install`); project source (`~/Projects/**`, `~/Developer/**`), system paths, `/Applications`, the Hermes runtime and shared managers are never moved or deleted. Hermes config is an explicit user-initiated edit only; `~/.hermes/cache/**` is never traversed; `~/.hermes` runtime is never restarted. `--stop` covers the Orphaned case (process stop with no config entry removed); there is **no `--no-stop`** — a selected config harness always has its pids stopped.
**Restore:** `curfew mcp restore <qid|mcp:uninstall:<qid>>` verifies each live config's hash against the recorded post-uninstall hash before writing (`refused:config-changed` otherwise, atomic — nothing restored), puts the backups back with their original modes, optionally moves the install dir back, and writes a `restored` marker (`already-restored` on a second call). Quarantine layout: `<store>/mcp-quarantine/<date>/<qid>/{configs/0_<basename>, install/<name>, mcp.json, restored}` (0700 dirs, 0600 files) — deliberately separate from the sweep `quarantine/` tree so `curfew restore <qid>` cannot touch an MCP entry; journal actions are `McpUninstall` / `McpRestore` with entry ids `mcp:uninstall:<qid>` / `mcp:restore:<qid>`.
**Guards / refusals:** `refused:select-harness` (shared server, no `--from`/`--all`), `refused:config-readonly` (DSH/observed-only harness), `refused:harness-not-referencing`, `refused:unknown-harness`, `refused:app-managed` (launchd/app-owned), `refused:unsupported-config` (project `.mcp.json`/outside home), `refused:path-escape` (symlinked config or version dir), `refused:no-config` (orphan without `--stop`), `refused:not-found`, `refused:invalid-id`, `refused:config-changed`, `refused:ambiguous-server`, `failed:config-edit` (rolled back), `failed:quarantine-dir-mode`, `journal-unreadable`. Action exit codes: 0 preview/applied/verified/already-restored, 1 partial or failed, 2 not-found, 3 permission, 4 every other refusal/conflict, 5 journal/quarantine IO. Secrets never appear in the doc, renderer, journal or `mcp.json`; backup files can contain secrets, are written 0600 and are never printed.

**Model fit.** Startup/MCP v1 is **rules-only**: no Jev, GLiDE, GLiNER, embeddings or LLM call for inventory, verdicts, statuses, filters, harness attribution, uninstall, restore or safety guards, and no runtime network. The plan's `wwjd` review (12 atoms, 6/6 + 6/6 head agreement, MCP safety noul 0.51) is recorded in `docs/plans/2026-12-23-startup-mcp-visibility.md`; model output cannot authorize an action. The optional on-demand AI-alternatives advisor belongs to the Memory plan and is not built.

---

## 5. Per-view behavior

The visual system is in `DESIGN.md`. Behaviorally:

### Overview
- Shows the current report only (no actions beyond navigation): state title, sentence, `<N> session trees` and orphan candidates, 4-metric strip, Residue atlas (select bucket → detail + `Open in Disk →` drilled into that bucket), Session trees (select → `Open in Processes →` filtered to that session; `All →` when >3), Start-here list (temp aggregate + three largest non-Keep disk rows; Preview/Inspect navigate). Empty states are explicit (no residue; no live trees; "The house is quiet." when no live trees and no candidates). A rescan request sets the "Rescanning…" banner and keeps the previous numbers until the new report replaces them; tick-driven refresh is verified (KI-16 resolved; the `Rescan` click uses the same `want_scan` request path).

### Processes
- Shows every process item from the report, grouped by origin (`session`, `launchd`, `app`, `orphan`/`omp`, `protected`, other); filters (`All`, `Session-owned`, `Launchd`, `Apps`, `Orphans`) are UI filters over `origin`. A session drill (from Overview or Sessions) filters to the session root's pid, its direct children, and processes whose cwd is at/under the session store path; the chip clears back to all. Table caps at 120 rows with an explanatory note (the report still contains all rows; use filters/drilldown).
- Selecting a row updates the inspector: Why-It-Exists chain with break markers, Source taxonomy with description/details, launchd label, Logs pointer, Warnings, file holders, CWD, verdict/rule/evidence. No process action is triggered from this view; Clear-now Reap candidates are included automatically in the Sweep selection (and only when `reap_guard` allows). The inspector's Reap copy reflects the wired flow: “Reap… re-checks pid, start time, command hash and uid immediately before signalling. Select it, then preview and confirm the exact plan in Sweep.” (KI-51 fixed).

### Ports
- Read-only table of listening TCP ports with filters by owner (`All`, `Launchd`, `App`, `Session`, `Unowned · dead`), row selection, and inspector (owner, origin, owner process, verdict/rule/evidence, socket-job/source detail and chain, warnings). No actions; a port "becomes actionable" only via its owning process or dead-job classification. Empty filter state is explicit.

### Disk
- Root state: hero totals (disk/worktree/session items), treemap of four buckets (click bucket → drill into its children; `← All residue` clears), list of the 60 largest non-Keep disk rows (temp items aggregated into one row; checkboxes for non-Keep rows; `Preview`/`Inspect`; rule and rebuild/restore cost), action bar counting listed checked rows plus the separate temp clear-now aggregate, and inspector. Initially all Clear-now disk/worktree items are checked (`checked_init` after first scan); toggling any checkbox invalidates an existing Sweep preview. Drilled state: child treemap (top 8), child list (top 8), `Inspect` selects the child; inspector shows child details or bucket verdict/mix/children. Keep rows are never selectable.
- No data is changed by this view.

### Sessions
- Table of session-store items with state/root/helpers/RSS/verdict and action: live rows `Inspect tree` (→ filtered Processes), history rows `History · N` when the witness ledger has events for that harness (otherwise disabled `History`). Selecting a row shows store root pid, helpers, memory, rule, evidence, note, warnings. The Ancestry ledger panel shows up to 8 witness events (orphan-candidate, root-live, or root-exited) from `<store>/witness`, the overflow count, or the not-started state with the legacy 21 Nov incident row. Evidence precedence copy (observed > logged > inferred > unknown) is shown; attribution is never fabricated. Session history items are actionable only through the Disk list selection (quarantine), not from this view.

### Startup
- Inventory table over the current StartupDoc with 7 chips (All / Login items / User agents / System-wide / Running / Review / Disabled) and a local search (label/name/plist/program/owner/rule/verdict substring, ASCII-folded). Row select → inspector; actions only where `startup_can_act` allows (user agent: disable/enable/quarantine; login item: remove; Protected/Admin/unregistered are inspect only). The BTM tag + `Open Login Items settings` button are in the header (above the fold) and the full BTM note + button are in the inspector. An action opens the modal; the preview comes from `startup_plan` (live, fixture preview via `startup_preview_from_item`) and is the contract; confirm applies only that plan and reports the journaled outcome (Done/Refused/Failed + result + verified + qid + restore command). Fixture mode never applies. Empty/absent fixture state is explicit.

### MCP
- Table of MCP servers with 6 chips (All / Running / In use / Review / Configured idle / Disabled) and a local search over name/command/harness/config path/rule/status. Row select → inspector; `Uninstall MCP…` opens the modal (disabled for app-managed/launchd entries with the refusal reason shown), `Reveal configs` opens the config paths, `Open in Processes` jumps to the Processes view. The modal's preview comes from `mcp_uninstall_plan` (the exact N3 doc) and re-plans when the harness selection changes; confirm applies only that plan through the journaled executor. Configured idle is listed apart from the review queue and never called unused; "not started since boot" is an observation.

### Apps
- Table of installed apps (all four Application roots), filters (All / Never used / Running / System·protected), last-used label, bundle/residue/total bytes, state chip, last-action note, row action (`Uninstall…` only for Normal; `Quit first` for Running; System/Homebrew/Protected text otherwise). Selecting shows metadata and exact residue paths/sizes with `possible` markers and an Uninstall button reflecting eligibility. `Uninstall…` opens the modal preview (bundle + residue + total + plan/refusal). `Move to quarantine` is disabled when refused or busy; confirm runs the planner's exact one-entry plan through the journaled executor (`apply_plan`), shows Done/Refused/Failed + verified + qid, updates the app's last-action note, then reloads the store and rescans. Name-only residue is not moved. Running/system/package-manager/Hermes/Curfew refusals are re-checked at apply time (`uninstall_refusal`).

### Sweep
- Selection = checked Disk ids + all Clear-now Reap candidates that pass `reap_guard` (deduped). No "select all" and no implicit CLI default; an empty selection disables Preview. `Preview selection` builds the exact plan via `plan_sweep` (+ `enrich_plan` for real scans; fixture plans are preview-only) and displays it; the preview is invalidated if the selection signature changes. `Confirm & apply` is enabled only when a preview exists for the current selection, entries > 0, refusals empty, and nothing is in flight; it applies **that** previewed plan (`apply_plan`), shows Last apply outcomes, then reloads the store and rescans.
- Sweep log lists the journal (append-only) with open-intent count, unreadable-journal stop state, and the quarantine list (restore entry point). `Restore…` opens a confirmation naming the qid and paths, then calls `restore_by_id`; the result line names the code (ok / already-restored / conflict / refused / not-found / failed / journal-unreadable) and restored paths/errors.

---

## 6. Sweep, uninstall, and restore lifecycle

### 6.1 Plan selection

`curfew sweep [--dry-run|--yes] [--json] [--fixtures DIR] [--id ID]... [--app NAME]... [--store DIR]`; default mode is dry-run (no `--yes`).

- **No `--id`/`--app`:** default plan = orphan `Reap` candidates passing `reap_guard` + disk `Reclaim` items where verdict is ClearNow/Regenerable, rule is `disk.temp_precedence`/`disk.disposable`/`disk.regenerable`, and `is_selectable` holds (path safe, resolved target safe). **Review items and apps are never in the default plan.**
- **Explicit `--id`:** supplying any `--id` **replaces** the default selection: the plan contains only the explicitly named ids (any `--app` entries are appended). Each id is looked up in the report; Reap ids need `reap_guard`; Reclaim ids need ClearNow/Regenerable + allowed rule + safe path; Review `Quarantine` items (e.g. `disk.build_stale`, `session.history`) are planned as Quarantine when the path is safe; unknown or non-actionable ids are recorded in `refused` (CLI dry-run exits 4 when any refusal exists). Duplicate ids are ignored.
- **Explicit `--app`:** planned via `plan_uninstall` (Normal eligibility, bundle + certain residue, safe paths); refusals carry the reason.
- Plan order is deterministic: action rank (`Reap` 0, `Reclaim` 1, `Quarantine` 2, `Uninstall` 3, `Inspect` 4, `None` 5), then entry id ascending. Property tests pin determinism and path safety.

### 6.2 Preview (dry-run)

- Prints/encodes the plan without writing any journal or touching any target. Human output: `sweep plan: N action(s): reap r, reclaim c, quarantine q, uninstall u; B B`, each entry (`Reclaim d-temp <path> 4 B irreversible rule=disk.temp_precedence`), refusals, and `dry-run: no journal written (<journal path>)`. `--json` emits `SweepDoc` with `Mode: "dry-run"`, `Entries`, `Refused`, `Notes`, `Applied: 0`, `Failed: 0`, `Outcomes: []`, `Recovered: 0`, `Journal`, `Errors`.
- A real (non-fixture) `sweep --dry-run` still runs the scanner (and therefore may write the rescan cache); it writes no journal (KI-25).
- Exit: 0 when no refusals and scan complete; 4 when any refusal; 1 when the scan is incomplete.

### 6.3 Apply (intent → act → verify → outcome)

`--yes` (mutually exclusive with `--dry-run`; both → exit 4):
1. Load the journal; an unreadable/malformed journal stops everything before mutation (exit 5; nothing touched).
2. Recover unresolved intents in reverse order: each open intent is replayed idempotently (terminate / reclaim / quarantine finish / restore manifest), appending a closing `recovered:<result>` outcome; an unreadable intent plan is noted and skipped. Recovery runs before any new action and before restore.
3. For each entry: append an `intent` record (`seq, ts, kind:"intent", entry_id, action, plan = entry JSON, result:"", verified:false`), perform the action, verify it (path gone / quarantine manifest complete / process gone / bundle+residue moved), append an `outcome` record (`kind:"outcome", result, verified`). A refusal (guard/eligibility/identity/unsafe path/unreadable) closes the entry with an outcome marked `refused: …` and `verified:false`. A hard failure (e.g. move/delete error) leaves the intent open for the next apply/restore to recover.
4. Actions:
   - **Reject/Reap:** re-read `/bin/ps -p PID -o lstart=,stat=,uid=,command=` and compare identity (pid, `start_raw`/lstart, FNV-1a command hash, uid) captured at plan time (real scans capture identity via `enrich_plan`; fixture plans do not — KI-22). Refuse if the pid is 1, self, an ancestor, gone/zombie, non-caller uid, or identity changed. `SIGTERM`, wait up to 2 s, verify gone; only then `SIGKILL`; verify again. A second attempt at a gone process is `already-gone` (idempotent).
   - **Reclaim:** delete the path permanently (`remove_tree_no_follow`: `lstat` recursion, unlinks symlinks without following, removes directories only when empty; same-volume as planned). Verify the path is gone.
   - **Quarantine:** same-volume `rename` into `<store>/quarantine/<date>/<qid>/payload/<idx>_<basename>` with a `manifest.json` (`id, created, reason, entries[{orig, stored, bytes, kind}]`); if cross-volume, copy + verify bytes/nodes + remove source. Quarantine finish is resumable/idempotent and detects conflicts (both exist with different bytes). Verify all stored entries exist and originals are gone.
   - **Uninstall:** one action; re-checks bundle eligibility and running processes at apply time; quarantines bundle + certain residue into one qid; name-only residue untouched; notes list excluded uncertain residue.
5. After apply, the CLI prints `sweep applied: N ok, F failed, R refused, C recovered`, each outcome, and the journal path (or JSON doc with `Mode:"applied"`, counts, `Outcomes`, `Journal`, `Errors`). Exit precedence: journal failure 5 (`Errors` non-empty with zero applied/failed/refused/recovered), any failed 1, any plan refusal or refused outcome 4, incomplete scan 1, else 0.

Journal format (`~/Library/Application Support/Curfew/v2/journal.jsonl`): one JSON object per line, append-only; `seq` strictly increments; `plan` embeds the exact `PlanEntry`; paths/pids only — no file contents or secrets (e2e grep for planted contents in the journal returned none).

### 6.4 Quarantine and restore

`curfew restore <id> [--json] [--store DIR]` (UI: Sweep → Quarantine → Restore… → confirm):
- Replays unresolved journal intents first (recovery-before-restore); empty id → `invalid`; unknown qid → `not-found`; already-restored qid → `already-restored` with exit 0 and no journal writes.
- Pre-flight: reserved/protected origins are refused; any destination that already exists is a `conflict` (never overwritten); missing payload → `failed`. On success moves every manifest path back to its original location, appends the restore outcome, and marks the manifest restored. Restored paths are reported; errors are listed.
- Exit codes: ok 0, `not-found` 2, `invalid`/`refused`/`conflict` 4, `journal-unreadable` 5, `failed` 1, else 6. `--json` emits `{Id, Result, AlreadyRestored, Paths, Errors, Notes}`.
- A conflict or refusal closes its restore intent with `verified:false`; a hard failure leaves the intent open for the next recovery (KI-24). `restore` builds a minimal `ScanContext` from `$HOME` (no scan, uid 0, temp root `/tmp` — KI-27).
- There is no automatic quarantine expiry/emptying in v1; the owner empties it (spec open question). Quarantine is restorable until emptied manually.

### 6.5 Model-checked invariants

`tests/lifecycle_tests.blood` runs a `pkg/verify` model of Idle → Planned → Applying → Applied/Partial → Restored: no outcome without intent, no delete without intent, no double apply, restore loses nothing, restored == quarantined, recovery-before-restore; `Proved` over 95 states (KI-28 notes the abstract model scope). Property tests cover path safety, plan determinism, journal replay idempotency.

---

## 7. Attribution and the witness

- **`curfew witness [--interval SECS] [--once] [--json] [--store DIR]`**: default interval 15 s (1–86400 valid); `--once` runs one sample and exits (0 ok / 1 sample failed / 4 invalid); `--json` requires `--once` (otherwise exit 4). The loop runs until terminated/signalled (signal stop not e2e-exercised). No launchd agent or login item is installed by this release; run it manually. Read-only except for its ledger directory.
- Sample content and storage: `<store>/witness/YYYYMMDD.jsonl` one JSON sample per tick (timestamp, tracked process rows with pid/ppid/uid/start/cmd/cwd/root/depth, launchctl pid→label, listening ports, notes) and a bounded `ledger.json` derived from them. Default store root `~/Library/Application Support/Curfew/v2` → witness dir `<store>/witness`. Retention: 7-day rolling window (day files pruned; ledger capped to bounded tracked/root/seen/event counts); daily file append stops at 8 MiB (`FILE_MAX_BYTES`; capped flag recorded). Only session roots and their observed descendants (25–30 processes typical) are stored, not the full process table. No root/network.
- Root detection: harness signatures (Hermes/Codex/Claude/OpenCode/ZCode/omp/DSH) with a topmost-signature filter; descendants are attached by observed ancestry. Known noise: a Hermes `osascript` helper and bare `omp` CLI processes can still classify as roots; a QA root under `~/.hermes/**` is classified hermes and claimed by the live Hermes root — QA roots must live outside `~/.hermes` (KI-46).
- Event semantics (Sessions view + `status`): a root seen live → `root-live`; after an observed root exit, any tracked child still present → `orphan-candidate` (root exited, child survives); an exited root with no survivor → `root-exited`. Status states: `not-started` (no ledger), `fresh` (last sample within 45 s), `stale` (older, "chain may be cold"). The rail, Sessions header, and Ancestry ledger read the ledger from the store; an empty ledger is shown as not started, never guessed.
- Scan integration: `apply_witness` marks process facts observed (`witness_observed`, `witness_root_exited`, root pid/harness/sample count) and session facts witness events from the ledger; an unsupervised orphan with observed ended-session evidence can reach `ClearNow`/Reap, and a witness-only orphan shows as `proc.candidate_no_evidence`/Review/Observed only when the ledger actually carries it. `why`/`all`/`scan`/`apps` read the witness ledger from `~/Library/Application Support/Curfew/v2/witness`, or from `<DIR>/witness` with `--store DIR` (KI-47 resolved: verified end-to-end with a TempDir store — `curfew witness --once --store T` twice around a killed QA root, then `curfew scan --store T` reported the surviving child as `orphan Observed` with note `witness observed: root pid … (codex) exited · 2 sample(s)` and wrote `<T>/scan-cache.json` while the real store cache kept its mtime). Verified: with a TempDir HOME and the real sampler, `why --pid <surviving child>` returns Review with note `witness observed: root pid … (codex) exited · N sample(s)`; without the ledger it returns `proc.candidate_no_evidence` (KI-48 resolved).
- Attribution labels: `Observed` (witness chain recorded), `Logged` (session record/cwd/time match), `Inferred` (pattern/root pid only), `Unknown`. Precedence observed > logged > inferred > unknown; the UI prints the label and never fabricates a stronger one. On this Mac without a running witness, Codex/Claude/OpenCode/ZCode show `Logged`/`Inferred`; omp's `__omp_worker_daemon` is Review (`proc.daemon_helper`); Hermes store is protected with 0 bytes.

---

## 8. CLI reference

Binary: `build/curfew` (`blood build curfew.main -o build/curfew`). Usage text lists `scan`, `why`, `apps`, `all`, `sweep`, `restore`, `witness`; hidden worker verb `__walk` exists for the process-pool walker (read-only, not public surface). `curfew apps` (KI-54) lists installed apps as a table or `--json`; the Apps view remains the interactive surface, `scan --json` (`Apps`) the raw records.

### 8.1 Verbs and flags

```text
curfew scan [--json] [--fixtures DIR|FILE] [--fresh] [--store DIR]
curfew why [name] [--pid N]... [--port N]... [--file PATH]... [--app NAME]...
           [--exact] [--short|--tree|--warnings] [--json] [--fixtures DIR|FILE] [--store DIR]
curfew apps [--json] [--fixtures DIR|FILE] [--fresh] [--store DIR]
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
           [--summary] [--short|--tree] [--json] [--fixtures DIR|FILE] [--store DIR]
curfew sweep [--dry-run|--yes] [--json] [--fixtures DIR|FILE]
             [--id ID]... [--app NAME]... [--store DIR]
curfew restore <id> [--json] [--store DIR]
curfew witness [--interval SECS] [--once] [--json] [--store DIR]
```

- `--fixtures DIR|FILE`, `--store DIR`, `--fresh`, `--interval`, `--once`, `--exact`, `--short`, `--tree`, `--warnings`, `--summary`, `--listening`, `--source`, `--since`, `--parent` are each scoped to specific verbs; a flag applied to the wrong verb, a missing value, an empty value, or an unknown flag is usage → exit 4. `--dry-run` with `--yes` → exit 4. `sweep`/`scan` reject why-only flags; `why`/`all`/`restore`/`witness`/`apps` reject mutation/filter flags that don't apply.
- `why` accepts exactly one target kind per call (positional name, `--pid`, `--port`, `--file`, or `--app`; mixing → exit 4), one positional name; `--short`/`--tree`/`--warnings` are mutually exclusive. Positional matching: process name substring first; command-line argument only if no name matched (`--exact` = whole name or path segment). Multiple matches print a candidate list and suggest `--pid` (exit 4); empty value is exit 4, never match-all. `--config`/`--env` do not exist (no environment dump).
- `all` filters: same filter repeated ORs (e.g. `--source shell --source ssh`), different filters AND. `--since` all digits = epoch (`start_time >= epoch`); digits with `s|m|h|d|w` = age (`age_secs <= dur`); `0`/`0s`/unknown/negative/empty → exit 4. `--parent PID` matches descendants directly or through others; the parent itself never matches; a recycled parent breaks the walk. `--short` is exclusive with `--tree`/`--summary` (`--summary --tree` is allowed).
- `why --file <path>`: unions corpus file-holder facts with a live `/usr/sbin/lsof -nP -F pcn -- <path>` query. **A shared file is not ambiguous (KI-35 resolved):** every holder is listed in `Holders` (`PID`, `Process`, `Command`, `Source`, `SourceName`, `Verdict`); the report's `Process`/`Ancestry` describe the **first** holder, `Context.Ambiguous` stays empty, and the exit code follows that holder's normal rules (0/1/3/6, never 4 because of holder count). A note names the holder count and the described pid; `--short` lists every holder row. Live: `why --file ~/.hermes/logs/gateway.log` → 3 holders, exit 1 (was exit 4).
- `why --app <name>` (KI-36 resolved): matching is **case-insensitive** on app name, bundle id and bundle path. Ranking: exact name/bundle id/bundle path → substring of the app name → a process whose executable or command sits under `/<name>.app` (or `/<name>` when the target ends in `.app`, and a bare substring when the target names a `.appex`). `.appex` extension helper processes and extension app records are **excluded** while matching a parent app name; an exact ask that names the extension (its record name, bundle id or bundle path) or a target containing `.appex` is honoured. Several genuine apps stay ambiguous (exit 4). Live: `--app Notes` → pid 699 only; `--app Tailscale` → 696 only; `--app "Activity Monitor"` → 702; `--app note` → 699 + 811 exit 4 (genuine ambiguity).
- `why`/`all` run a light collector (`collect_why`/`collect_all`: one ps snapshot, lsof, launchctl list/print, port facts, app records; **no disk walk**); `why --pid 1` measured 0.50 s, `all --short` 0.40 s / `all --json` 0.34–0.36 s / `all --summary` 0.41 s warm on this Mac. `curfew apps` runs the **full** scan (bundle/residue bytes need the disk walk): live 10.2 s wall cold on this Mac, 108 apps, 69.2 GB total. No shared snapshot with `scan` (KI-38, KI-43). `restore` does not scan (KI-27).
- `curfew apps [--json]` (KI-54 resolved): one row per installed app — `Name`, `BundlePath`, `BundleID`, `Version`, `LastUsed` (+`LastUsedLabel`; null → `Never`), `BundleBytes`, `ResidueBytes`, `TotalBytes` (= bundle + all residue, including name-only matches), `State` (`Running`, `Protected`, `System · protected`, `Package manager`, `Never used`, `Installed`), `Running`, `RunningPIDs`, `Protected` (never uninstalled: protected/system/package-manager), `System`, `PackageManager`, `Uninstallable`. Rows are ordered by total bytes (largest first), then name. The table prints the header, the rows, a `totals:` line and the report's errors/notes; `--json` is `{Apps, Count, Total, BundleBytes, ResidueBytes, Errors, Notes}` where `Total` is the sum of row totals. No new rules: rows come from the scan report's `AppRecord` (`build_report`). Golden `fixtures/apps_contract.golden`. Exit 0 complete, 1 incomplete, 4 usage.
- `startup [--json] [--user|--system|--login|--review|--running] [--fixtures DIR] [--store DIR]` — read-only Startup inventory (see §4.6). `--json` is `StartupDoc` (`fixtures/startup_contract.golden`). Exit 0 clean, 1 review items or collector errors, 2 no filter matches, 4 invalid flags/unknown filter (e.g. `--idle`, `--review --running`), 5 fixture dir missing. `startup disable|enable|quarantine <label>` and `startup login-remove <name>` print the exact plan and **write nothing without `--yes`**; `startup restore <journal-id|qid>` previews/undoes a quarantine. `--fixtures` is rejected on an action (exit 4). No real startup item or login item is changed by any test or evidence run.
- `mcp [--json] [--running|--review|--idle] [--fixtures DIR] [--store DIR]` — read-only MCP inventory (see §4.7). `--json` is `McpDoc` (`fixtures/mcp_contract.golden`). Exit 0 clean, 1 review items or collector errors, 2 no filter matches, 4 invalid flags/unknown filter, 5 fixture dir missing. `mcp uninstall <server> [--from harness]... [--all] [--stop] [--quarantine-install] [--dry-run|--yes]` prints the exact preview; a shared server with no selector refuses `refused:select-harness` (exit 4); `mcp restore <qid|mcp:uninstall:<qid>>` verifies hashes before writing. Dry-run default; `--yes` applies; `--dry-run --yes` → exit 4.
- Output sanitization: `why` and `all` pass text through `curfew.model.sanitize` before terminal **and** JSON output: C0/DEL/invalid UTF-8 bytes → `\xNN`; C1, soft hyphen U+00AD, ALM U+061C, MVS U+180E, BOM U+FEFF, zero-width U+200B–200F, bidi controls/isolates U+202A–202E and U+2066–2069, LS/PS U+2028/2029, U+2060–206F (word joiner, invisible operators, U+2065, deprecated format controls), Arabic/Syriac signs U+0600–0605, U+06DD, U+070F, U+0890–0891, U+08E2, interlinear U+FFF9–FFFB, variation selectors U+FE00–FE0F and U+E0100–E01EF, tag characters U+E0000–E007F, Kaithi U+110BD/110CD, Egyptian hieroglyph controls U+13430–1343F, shorthand U+1BCA0–1BCA3, musical U+1D173–1D17A → BMP hex escape (4 digits) or astral hex escape (8 digits, KI-42); 512-byte cap with `...`; idempotent; clean text unchanged. Residuals: explicit hidden-character list (a new invisible code point outside the listed ranges still passes through), the 512-byte cap is a byte budget not a column width, raw non-ASCII kept; an emoji carrying U+FE0F now prints the variation selector as an escape (KI-42 updated). No `--env`, no environment dump.

### 8.2 JSON contracts (stable shapes; additive only)

- `scan --json`: `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, scan, totals, Items, Apps, Errors, Notes}`; `scan` `"complete"|"incomplete"`; `totals` `{clear_now, regenerable, review, keep, processes, ports, items, apps}`; `Filters` `{source, category, listening, warnings}`.
- `why --json`: `{Target, Process, Ancestry, Source, Warnings, Context, Holders}` where `Context = {CWD, Ports, Verdict, Rule, Note, FileHolders, Ambiguous, Notes}` and `Holders` is `[{PID, Process, Command, Source, SourceName, Verdict}]` — every holder of a `--file` target, empty for every other target kind (additive, KI-35); `--tree --json`: `{Target, Ancestry, Children}` with nested `{PID, Command, Source, Warnings, Children}`; `--short --json`: list of `{PID, Command, PPID, ParentExited}`; `--warnings --json`: `{Target, PID, Process, Command, Warnings}`. `Process` is `Option` (`null` when no process owns a port target; a port target's `Process` is the owner or PID 1 for a socket job, with `Context.Rule`/`Verdict` carrying the port rule). On ambiguity (multi-match name/pid/app), `--json` emits the first match with `Context.Ambiguous` (exit 4) — a shared `--file` is never ambiguous; other edge semantics in KI-37.
- `apps --json`: `{Apps, Count, Total, BundleBytes, ResidueBytes, Errors, Notes}`; `Apps` rows `{Name, BundlePath, BundleID, Version, LastUsed, LastUsedLabel, BundleBytes, ResidueBytes, TotalBytes, State, Running, RunningPIDs, Protected, System, PackageManager, Uninstallable}`; golden `fixtures/apps_contract.golden` (KI-54).
- `all --json`: `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, Processes, Errors, Notes}`; `Processes` rows: `{PID, PPID, UID, Command, Exe, CWD, Source, SourceName, Warnings, Ports, AgeSecs, StartTime, Verdict, Rule, ParentExited, ParentUnreadable}`. `--short`: `Processes` rows `{PID, Command, PPID, ParentExited}`. `--summary`: `Sources:[{Type, Name, Count, PIDs, WarningPIDs, Commands}]` instead of `Processes`. `--tree` or `--summary --tree`: `Tree:[{PID, Command, Source, Warnings, Children}]`. `Filters = {Listening, Source:[kind…], Since:"<raw>", Parent:[u32…], Warnings}`; `Notes` ends with `total: N matched of M process(es) scanned`. Four goldens (`fixtures/all_contract_{processes,short,summary,tree}.golden`) and four `why_contract_*.golden` are pinned with encode→decode→encode round trips; `fixtures/all/corpus_hostile.json` pins sanitization.
- `sweep --json`: `{Mode, Entries, Refused, Notes, Applied, Failed, Outcomes, Recovered, Journal, Errors}`; `Mode` `"dry-run"|"applied"`; `Entries` are `PlanEntry` (`id, action, target, pid, command, bytes, reversible, rule, evidence, start_raw, cmd_hash, uid, qid, reason, paths[{orig, stored, bytes, kind}]`); `Outcomes` `{id, action, ok, verified, result}`.
- `restore --json`: `{Id, Result, AlreadyRestored, Paths, Errors, Notes}`.
- `witness --once --json`: `{Ts, Ok, Error, Appended, Capped, File, Bytes, Samples, Tracked, Roots, Orphans, PrunedFiles, Ledger, Status}` (`Status = {state, fresh, samples, last_ts, age_secs, tracked, roots, orphans, capped, reason}`).
- `startup --json`: `StartupDoc` (`CapturedAt, Hostname, Version, Home, Counts, Summary, Filters, Items, BTM, Errors, Notes`); `fixtures/startup_contract.golden` pins the fixture corpus.
- `mcp --json`: `McpDoc` (`CapturedAt, Hostname, Version, Home, Counts, Harnesses, Servers, Errors, Notes`); `fixtures/mcp_contract.golden` pins the fixture corpus (no secret, no host path).
- `startup disable|enable|quarantine|login-remove|restore --json`: `StartupActionDoc` (`Action, Mode, Target, Label, Name, Kind, Scope, PlistPath, Program, Args, Loaded, Running, PID, RSSBytes, Runs, LastExit, Disabled, RunAtLoad, Verdict, Rule, Warning, Commands, Reversible, ReversibleBy, Warnings, Notes, Refused, Refusal, Reason, Ok, Verified, Result, JournalID, QID, StoredPath, Journal, Errors`). Goldens: `fixtures/startup_action_disable_preview.golden`, `fixtures/startup_action_refused.golden`.
- `mcp uninstall|restore --json`: `McpActionDoc` (`Action, Mode, Target, Server, Status, Rule, Harnesses, ConfigPaths, Backups[{Harness, Path, Backup, PreHash, PostHash, Bytes, Mode}], PIDs, Processes[{PID, Harness, CommandHash, RSSBytes, Signalled, Exited}], InstallSource, InstallDir, InstallBytes, InstallQuarantine, Commands, Reversible, ReversibleBy, Warnings, Notes, Refused, Refusal, Reason, Ok, Verified, Result, QID, JournalID, Journal, Errors`). Goldens: `fixtures/mcp_action_uninstall_preview.golden`, `fixtures/mcp_action_uninstall_refused.golden`, `fixtures/mcp_action_restore_preview.golden` (scratch base path, qid, date and FNV hashes normalized to `<base>`/`<qid>`/`<date>`/`<hash>`; backup `Bytes` normalized to `<bytes>` and pinned by an assertion that it equals the config file size).

### 8.3 Exit codes

Global meanings (borrowed from witr): `0` clean/ok; `1` warnings or Review present / incomplete scan / failed sweep action; `2` not found / no matches; `3` permission (unreadable ancestor); `4` invalid input, ambiguous target or refusal; `5` internal / unreadable fixture corpus / unreadable journal; `6` cause unknown; Blood-native trap `101`; interrupted `130`.

Per verb:
- `scan`: 0 complete, 1 incomplete, 4 usage/unknown flags, 5 unreadable/malformed fixture.
- `why`: precedence **5 > 4 > 2 > 3 > 1 > 6 > 0** — fixture load 5; usage/empty/mixed targets/ambiguous/exclusive modes 4; target not found 2; any unreadable ancestry row 3 (fixture-proven; KI-37/40); any warning or Review verdict 1; `unknown` source with no warnings 6; else 0. Consequence: a cut chain carrying `parent_exited` exits 1, never 6. Live runs produced 0, 1, 2, 4; fixture runs produced 3, 5, 6.
- `all`: precedence **5 > 4 > 2 > 3 > 1 > 6 > 0** — fixture 5; invalid flags/values/modes 4; no rows 2; any row with `ParentUnreadable` 3 (fixture-proven); incomplete scan or any warnings 1; every matched source `unknown` and no warnings 6; else 0. On this Mac `all` exits 1 (warnings) for ~489–498 warned processes; `--warnings` narrows.
- `sweep`: dry-run 0/1/4 as §6.2; applied: journal failure 5, any failed 1, any plan or apply refusal 4, incomplete scan 1, else 0.
- `restore`: 0 ok/already-restored, 2 not-found, 4 invalid/refused/conflict, 5 journal-unreadable, 1 failed, else 6.
- `witness --once`: 0 sample ok, 1 sample failed, 4 invalid. Loop returns on termination.
- `startup` (inventory): 0 clean, 1 review items (Retired app / Restart loop / Orphaned) or collector errors, 2 no filter matches, 4 invalid flags/unknown filter (`--idle`, `--review --running`, `--idle`), 5 fixture dir missing.
- `startup disable|enable|quarantine|login-remove|restore`: 0 dry-run/ok, 1 failed, 2 not-found, 3 apple-event-denied / permission-denied, 4 refusal/conflict/invalid (root, protected Apple/Hermes/Curfew self/ancestor, admin-required, unregistered is 6, path-escape, plist parse error, label mismatch, invalid label/login name, wrong kind, `--dry-run --yes`, `--fixtures` on an action, unknown action), 5 journal-unreadable, 6 unregistered (inspect only).
- `mcp` (inventory): 0 clean, 1 review items (Broken / Orphaned / Disabled) or collector errors, 2 no filter matches, 4 invalid flags/unknown filter, 5 fixture dir missing.
- `mcp uninstall|restore`: 0 dry-run/applied/verified/already-restored, 1 partial (`partial:still-running`, `partial:pid-identity`, `partial:kill-failed`) or `failed:*`, 2 `refused:not-found`, 3 `refused:permission-denied`, 4 every other refusal/conflict (`select-harness`, `config-readonly`, `app-managed`, `config-changed`, `path-escape`, `unsupported-config`, `ambiguous-server`, `harness-not-referencing`, `unknown-harness`, `no-config`, `invalid-id`, `--dry-run --yes`, unknown action), 5 journal/quarantine IO (`journal-unreadable`, `failed:quarantine-dir-mode`, `failed:missing-quarantine`).

Evidence for exit 0–6 is the fixture matrix plus live runs (0, 1, 2, 4); exit 1 for a failed apply / exit 3 for `all` and exit 6 are fixture/unit-proven as noted in KI-30/KI-40; full e2e for exit 1 incomplete scan and hard-failure intent recovery remains open (KI-30 update).

### 8.4 Test/QA overrides

- `--fixtures DIR|FILE` for `scan`/`why`/`apps`/`all`/`sweep` (preview-only reap identity; KI-22) and `startup`/`mcp` inventory (`fixtures/startup`, `fixtures/mcp`). `--fixtures` on a `startup`/`mcp` **action** is usage → exit 4 (actions are never fixture-driven; the app uses the pure fixture preview only in QA capture mode).
- `--store DIR` for `sweep`/`restore`/`witness` (journal/quarantine/witness root) and since burn-down A also for `scan`/`why`/`all`/`apps`: the witness ledger is read from `<DIR>/witness` (the layout `curfew witness --store DIR` writes) and the rescan cache from `<DIR>/scan-cache.json`; an empty `--store` keeps the default home store (`KI-27`, `KI-47` resolved). The default store keeps the cache one level above the v2 store root (`…/Curfew/scan-cache.json` vs `…/Curfew/v2/witness`) — a `--store DIR` puts both directly under `DIR`.
- `--fresh` for `scan` and `apps` forces a full disk walk.
- `CURFEW_*` env overrides exist only in the app and only as documented in §2.3.

---

## 9. Empty, error, and keyboard behavior (summary)

- Every view has explicit loaded, empty, disabled and error states as detailed in `DESIGN.md` §7: scanning card, load-error panel, rescanning banner, incomplete banner + unreadable-paths note, per-view empty messages, dimmed disabled controls with reasons, warning lists, in-flight/busy labels, refused/conflict results, and the unreadable-journal stop state. Nothing is silently hidden: unowned/missing-owner ports are Review rows, unreadable paths are Errors, and incomplete scans say so instead of claiming "no findings".
- Keyboard: `⌘K` jump palette (9 fixed destinations, no text filter), `⌘1`–`⌘9` views in rail order (Overview, Processes, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep — `⌘6` Startup, `⌘7` MCP, `⌘9` Sweep; Memory is not built, the memory plan will insert it 3rd and renumber to `⌘1`–`⌘0`), `⌘⏎` Sweep, `⌘R` rescan, `Esc` closes overlays. No Tab focus traversal or focus ring is implemented; row/tile/checkbox selection is pointer-driven (`DESIGN.md` §9). Key events are ignored while the palette or any modal is open.
- Auto-refresh: 3 s tick; while focused/loaded, a scan is requested after 10 ticks (≈30 s) with doubling backoff to 40 ticks (≈120 s); paused when unfocused; `Rescan` resets. Verified (KI-16 resolved): real app delivers ticks every 3 s and pauses while unfocused; with `focused=true` a second scan fires on tick 10 and the next interval doubles to 20 ticks.

---

## 10. Known limits and open items

Authoritative ledger: `docs/known-issues.md` (rows through **KI-88** at N5a; the ledger keeps every id, including fixed and accepted rows). Highlights relevant to behavior:

- **Startup / MCP (`KI-68`..`KI-88`, plan `docs/plans/2026-12-23-startup-mcp-visibility.md`):** `KI-68` mockup sample facts are stale (host truth: legacy Curfew not running, `restart-head-once` runs 1 → Orphaned; Restart loop proven only by fixture runs 14); `KI-69` live `com.workbuddy.converter` is Orphaned (missing `.venv/bin/python`); `KI-70` `so.stencil.tern.remote` cannot be printed in the gui domain (`Runs` null); `KI-71` five empty Google Keystone placeholder plists classify Orphaned; `KI-72` cross-volume quarantine copy drops POSIX mode (same-volume only); `KI-73` no journal-intent replay for startup actions; `KI-74` quarantine metadata files are not 0600; `KI-75` `startup_redact_arg` over-redacts `--author`; `KI-76` config-target process matching is positional (wrapper-spawned servers can be missed); `KI-77` `refused:not-orphaned` is an unreachable defensive branch; `KI-78` `Commands` mixes executables with prose descriptions (the UI renders them as numbered human steps, never a shell block); `KI-79` MCP restore is not resumable if the marker write fails; `KI-80` JSON/TOML edit adapters are textual/simple-syntax only; `KI-81` only canonical `$HOME` config paths are accepted; `KI-82` no crash replay for a half-applied multi-config uninstall; `KI-83` install-dir candidate takes the first qualifying version; `KI-84` no `--no-stop` and `--stop` is a no-op with a config selected; `KI-85` pluralisation `(s)`/`1 helpers` — **fixed in N5a** (`numer()`); `KI-86` Disk rule wrap/subtitle/treemap verdict — **fixed in N5a** except narrow tiles dropping the size (see `KI-89`); `KI-87` MCP modal exceeding window height — **fixed in N5a** (scrolling body, pinned footer, hint line; at 1024 the fold can slice the next body line — `KI-93`); `KI-94` `(s)` placeholders remain in `curfew.exec`/`curfew.model` note strings and CLI summaries (app copy clean since N5b).
- **Startup BTM gap:** Background Items are not enumerated; `sfltool dumpbtm` hung >20 s and is never invoked. The UI says so and deep-links to Login Items settings.
- **Startup host-conditional counts:** 34 user agents / 7 `/Library/LaunchAgents` / 11 `/Library/LaunchDaemons` / 8 login items / 912 Apple hidden were measured on this Mac on 2026-12-23; the fixture corpus (`fixtures/startup_contract.golden`, 41 items) is the deterministic contract, not a host promise.
- **MCP host time-shift:** the fixture golden pins the approved gate set (15 running: DSH 10 / Hermes 3 / launchd-app 2; entries Hermes 6 / Codex 3 / OpenCode 1 / Claude 0); the live re-measure reported 18 running and 15 config entries (Claude 1 / omp 1 / ZCode 3), because harnesses spawned more children and configs existed. DSH is read-only/manual. Fixture counts are not a host promise.
- **Model fit:** Startup/MCP v1 is rules-only — no Jev/GLiDE/GLiNER/embeddings/LLM in inventory, verdicts, statuses, guards or actions, and no runtime network. The optional AI-alternatives advisor belongs to the Memory plan and is not built.

Remaining highlights from before N5a:

- **KI-46 (Medium):** witness root-detection noise — a Hermes `osascript` helper and bare `omp` CLI processes can still classify as roots; the 8 MiB/day cap path and ledger trim have no automated test; samples store only tracked roots/descendants.
- **KI-47 (resolved in burn-down A):** `scan`/`why`/`all`/`apps` accept `--store DIR`; the witness ledger is read from `<DIR>/witness` and the rescan cache written to `<DIR>/scan-cache.json`, so a TempDir QA store needs no `HOME` override.
- **KI-49 (Low):** `scripts/package-app.sh --install` replaces an existing `dev.curfew.app` install by design; legacy `dev.curfew.menubar` is refused and never moved. (The build output's previous `Curfew.app` is moved to `build/Curfew-prev.app`; the already-installed v2 app in `~/Applications` is removed and replaced as the code does.)
- **KI-25 (Low):** real-machine `sweep` (even `--dry-run`) still runs the scanner and can write the rescan cache; real-Mac dry-run/apply was not run — evidence is fixture corpora + TempDir CLI/QA e2e. **No real-machine sweep, reap, uninstall or restore has been performed.**
- **KI-26 / KI-34 / KI-33:** default CLI plan excludes Review and apps; the app requires explicit selection; Sessions `History` is enabled only when the witness ledger has events for that harness, otherwise disabled; UI Reap was verified with a QA-spawned orphan (real scans yield 0 ClearNow Reap candidates without witness evidence; run `curfew witness` first).
- **KI-9 (resolved in burn-down C; KI-66 resolved in burn-down E1):** live-held is write-intent + subtree-scoped; read-only/mapped holders are advisory only. >16 write-held paths group by nearest existing parent directory under the root (climbing until ≤16 rows) — Firefox cache 1.216 GB now carves into 2 Keep rows with the root Regenerable; whole-root fallback remains only when >16 distinct groups cannot coalesce under the root, held path == root, or unscoped paths; 3-run real `regenerable` stable at 75.34–75.39 GB.
- **KI-13 (Medium):** rescan cache is shallow — reuses a root only when its own mtime/key match inside a 120 s TTL; deep changes inside a stable root are missed until TTL/`--fresh`.
- **KI-7 / KI-14:** permission-denied leaves (71–79 paths) make totals lower bounds; the two hung media-cache dirs are skipped by name and named in Errors/Notes (host wedge itself remains; totals lower bounds).
- **KI-6 / KI-12:** cold scan 9.6–9.8 s quiet, 9.5–10.7 s under load; the `<10 s` gate is host-dependent; pool code remains off by default.
- **KI-8 / KI-4:** socket-job/dead-job/unowned port paths are fixture-proven only on this Mac; `name_mismatch` warning is a noisy substring heuristic (review reason only).
- **KI-35..KI-43 (post burn-down A):** `why`/`all` limits — multi-holder `--file` now lists every holder and is never ambiguous (KI-35 resolved); `--app` is case-insensitive and skips `.appex` helpers (KI-36 resolved); edge semantics pinned (KI-37); no shared snapshot, light collector ~0.4–0.5 s (KI-38/KI-43); `all` is a subset of witr filters and `--summary` is unbounded (KI-41, 69 KB JSON on this Mac); sanitizer residuals: explicit hidden-character list is wider (variation selectors, tag characters, Arabic/Syriac signs, U+2060–206F, musical/shorthand/Kaithi/Egyptian controls) but still a list, byte cap is not column width (KI-42 updated).
- **KI-18 / KI-19 / KI-32:** UI gaps — no SVG nav/topbar icons, palette has no text filter, byte-budget truncation, UTC clock labels, Disk inspector lacks a "held open by" holder line, no headless UI tests (app wiring via QA harness + vision-read captures), ellipsised long values/notes.
- **KI-31 / KI-27 / KI-30:** QA env surface (`CURFEW_*`) and `--store` are test overrides to remove/document; exit 1 (incomplete scan/failed action) and exit 6 e2e plus a hard-failure intent recovery are not exercised end-to-end (unit/fixture only).
- **KI-16 update (resolved in burn-down E1):** every app request is fulfilled inside `drive()` on the same `Runner.next` return; real app ticks arrive every 3 s (probe log), paused with `focused=false` while the screen was locked, and a focused probe fires the second scan at tick 10 (~30 s) with the interval doubling to 20; `Rescan` click not independently clicked but shares the `want_scan` path.
- **Not implemented from the spec:** optional `curfew tui`; optional menubar item; witness launchd agent; system-appearance auto-switch; keyboard focus traversal/ring; port "server vs accepted connections" Unix-socket split (KI-35 residual). `curfew apps` exists since burn-down A (KI-54). `NO_COLOR` is satisfied for the terminal CLI: it emits plain text with no ANSI/ESC sequences (verified byte scan across `scan`, `apps`, `why`, `all`, `sweep`); the GUI is not a terminal and its theme is controlled by the theme button/`CURFEW_THEME`.

Observed while writing these docs — resolved since (kept for history):
1. KI-51 fixed: the Clear-now Reap inspector copy now reflects the wired Sweep preview/confirm flow.
2. KI-52 fixed: the session-tree legend now reads “rust ring = parent gone”, matching the renderer.
3. Spec §6.7 clauses: `NO_COLOR` is satisfied for the CLI (plain text, zero ESC/CSI bytes; GUI is not a terminal); auto-refresh is 3 s tick × 10 (~30 s) then doubling to 40 ticks (~120 s), not "every 3 s with backoff" — documented deviation (KI-53); no app keyboard focus traversal/visible focus ring remains open in KI-53 (pkg/ui supports Tab + ring only for styles with `focus_for`; curfew.app declares none).
4. KI-54 fixed: `curfew apps [--json]` exists since burn-down A; `curfew tui` named in spec §7.2 still has no implementation.
5. CLI `totals` byte buckets include process RSS (all items), while the UI Overview/Disk figures are disk-only (disk/worktree/session items); both reconcile with their own sets but the two "Needs review" numbers can differ. Worth an explicit contract note or a separate disk-totals field.
