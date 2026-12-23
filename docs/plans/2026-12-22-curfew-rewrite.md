---
status: active
created: 2026-12-22
updated: 2026-12-22
slug: curfew-rewrite
---

# Plan: Curfew — agent-residue observatory (Blood rewrite)

## Context

Curfew lives at `~/Projects/dev-mode` as a Swift 6 launchd/quiet-mode tool. Its residue coverage is narrow: the orphan scan matches only `tail -f /dev/null` (`OrphanScan.swift`), hygiene covers three Swift build dirs for one repo (`HygieneReport.swift`), and the window is service/quiet-mode centric. The owner's actual pain is what coding-agent sessions leave behind — process trees, ports, caches, build artifacts, dirty worktrees, session stores — and the current app largely does not show or act on it.

Measured on this Mac, 2026-12-22: 739 processes; 37 listening ports; 0 true orphans right now (last incident 1,232 keep-alives / 580 MB on 21 Nov, in `docs/STATE-SNAPSHOT.md`); 101.6 GB of disk residue scanned — 69 MB clear now, 84.0 GB regenerable, 17.0 GB needs review. Live trees: ZCode 14 helpers / 111 MB, Hermes 4 / 330 MB, omp 3 / 292 MB, DSH web service 6 / 179 MB, Open Design app 5 / 84 MB.

The owner called the app "largely not doing what it was meant to do", asked for a clean-slate rewrite in Blood with a graphical, easy, visually appealing UI, and set constraints: **Hermes runtime/cache is off the table** (protected, never counted or swept), **omp (Oh My Pi) is included** as a supported harness alongside Hermes, Codex, Claude, OpenCode, ZCode and DSH, the dashboard must carry **visualizations with drilldown**, and it must **list installed apps with last-used dates and uninstall them plus their residue**. The owner approved the UI. Measured app samples: Blender 907 MB / never used / 2 MB residue, Antigravity 511 MB / never / 13 MB, Open Design 1.0 GB / 21 Dec / 2.2 GB, Firefox 531 MB / today / 1.2 GB.

A review of [witr](https://github.com/pranshuparmar/witr) (Apache-2.0, Go, v0.4.0; concepts reimplemented, no code copied) contributes the causal "why is this running?" layer: Why-It-Exists ancestry chain and Source taxonomy, launchd plist and socket-activated job resolution, parent-exited/adoption/PID-reuse rules, warning signals, file-holder queries, JSON contract and exit codes, self-protection, absolute system binaries, sanitization, and batch ancestry memoization. Full adopt/adapt/skip table: spec §11.

## Approach

New repo `~/Projects/curfew` in Blood (v0.0.19), six packages: `curfew.model` (pure types, source/warnings, rules), `curfew.scan` (collectors, why/source/launchd/file-holders/attribution), `curfew.apps` (installed-app discovery, last-used, residue map, uninstall plan), `curfew.exec` (plan/journal/apply/restore), `curfew.cli` (JSON + CLI), `curfew.app` (`pkg/ui` native app), plus optional `curfew.witness`. `~/Projects/dev-mode` stays as the legacy reference and incident ledger. The approved design lives in `docs/plans/mockups/2026-12-22-curfew-rewrite/` (interactive HTML, tokens, PNGs): cool graphite/cobalt, state-as-title, Residue atlas treemap with drilldown, Session trees, Start-here list, Apps view with last-used and uninstall preview, four-way verdict (Clear now / Regenerable / Needs review / Keep), preview-then-journal sweep. The UI stays as approved; the causal fields land inside the existing detail inspector, not in a new layout. Product rules, data model and Blood architecture: `2026-12-22-curfew-rewrite-spec.md`.

High-level steps:

1. **M0 spike** — install Blood; verify `/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl` (list + `print`), `/usr/bin/mdls`, `plutil`/plist reading, signals, filesystem walk/metadata, JSON, `pkg/ui` window + canvas + scroll + fonts, `.app` packaging. Timebox; record gaps and fallbacks.
2. **M1 model** — pure types and rules with a fixture corpus: Source taxonomy, Why-It-Exists chain, parent-exited/adoption/PID-reuse, Warnings, verdicts, app/uninstall model; `curfew scan --json` read-only; no mutations. Unit + property tests.
3. **M2 collectors** — processes (one snapshot + memoized ancestry), ports (incl. launchd socket-activated jobs), launchd plist metadata (label, plist, KeepAlive, schedule/triggers, logs), file holders (`--file`), disk, worktrees, session stores (Hermes, Codex, Claude, OpenCode, ZCode, omp, DSH), installed apps (bundle, `kMDItemLastUsedDate`, residue paths), source detection, warnings, attribution with observed/logged/inferred/unknown, incomplete-scan reasons.
4. **M3 UI** — `pkg/ui` shell matching the approved mockup: Overview, Processes, Ports, Disk, Sessions, Apps, Sweep; drilldowns; night + paper; empty/error/disabled states; keyboard. Detail inspector adds Why-It-Exists chain, Source/plist/Logs and Warnings for the selected process/port; no visual redesign.
5. **M4 sweep** — plan → journal intent → act → verify → journal outcome; reap (identity re-check, SIGTERM→SIGKILL), quarantine (restorable move), reclaim (delete regenerable only), uninstall (app bundle + residue to quarantine); dry-run default; restore; model-checked lifecycle.
6. **M5 CLI + witness + polish** — `curfew why <pid|port|path|app>` (`--short|--tree|--json`), `curfew all --summary --tree` with filters, stable JSON contract + golden tests, exit codes 0–6, rolling ancestry sampler (`curfew witness`, optional launchd agent), history, packaging, docs.

Model-fit result (wwjd, 2026-12-22; report `2026-12-22-curfew-rewrite-model-fit.md`): atomize split the work into 12 atoms (partial fit). On 11 measured samples Jev matched rules 10/11; the miss (temp scratch → `regenerable` not `clear_now`) was overlapping criteria, fixed by precedence and re-asked to `clear_now` 1.00. Companion Nouls ranged 0.50–0.98 beside 1.00 Choices, confirming that coverage cannot be inferred from Choice confidence. **Rules are the default and the only authority:** all verdicts, eligibility, attribution, source, ranking and warnings are code; a model verdict never authorizes a delete or reap. Optional Jev shadow heads (behind a flag, off by default) cover only ambiguous review cases — daemon-like helpers, `inferred`/`unknown` origin, cut-chain source, unlabeled caches, priority tie-breaks, ambiguous child ownership — and require a labelled calibration corpus (200+ rows/head) and local thresholds before serving. No GLiDE, GLiNER or embeddings in v1; GLiNER only for free-text session logs later, never paths.

## Use cases

- [ ] A: The owner opens the window and in one screen knows what is safe to clear, what is regenerable, what needs review, and what is live.
- [ ] B: The owner can see which session owns a process, which children survive it, and which ports are supervised vs unowned.
- [ ] C: The owner can preview and reclaim disposable residue without losing user data or breaking live services, and can restore what was quarantined.
- [ ] D: The owner can point at a session or a path and see the evidence behind its verdict, and drill from any visualization into its detail/filtered view.
- [ ] E: The owner can see installed apps, when each was last used, the residue each left behind, and preview an uninstall that moves the bundle and residue to quarantine.
- [ ] F: The owner can ask "why is this running?" for a pid, port, file or app and see the ancestry chain, source, launchd plist/KeepAlive/triggers, logs pointer, and warnings — or "unknown", never a guess.
- [ ] G: The owner can see which ports are held by launchd for a socket-activated job and which processes hold a given file open.

## Acceptance criteria

- [ ] C0: `blood check && blood test` in `~/Projects/curfew` passes and `blood build curfew.main -o build/curfew` produces a binary whose `curfew scan --json` emits a report with `scan: complete|incomplete`, measured totals, and evidence fields on every item.
- [ ] C1: Collectors cover processes, ports, disk, worktrees, agent stores, launchd findings and apps on this Mac; a scan of 700+ processes, 37 ports and the measured cache roots completes in under 10 s without root, using one process snapshot and memoized ancestry (not O(n²) parent reads).
- [ ] C2: Rule tests (fixtures + property tests) prove no process is offered for reap unless its parent is gone, it is not in launchd, it is the caller's uid and not protected; no path outside allowed roots or through a symlink escape is selectable; `~/.hermes/**`, the Curfew store, `/System`, `/usr`, app bundles, `.git`, current session cwd and remote access are refused.
- [ ] C3: Disk verdicts reconcile exactly with the three totals on the fixture corpus; every regenerable/review row states its rule and rebuild or restore cost.
- [ ] C4: The app renders Overview, Processes, Ports, Disk, Sessions, Apps and Sweep in night and paper themes at 1280×880 and 1024×768 with no overflow or clipped text; it matches the approved tokens and carries loaded/empty/disabled/error states; screenshots are the evidence.
- [ ] C5: `curfew sweep --dry-run` prints the exact plan and writes no journal; `--yes` journals intent before each action, verifies the postcondition and journals the outcome; a failed action leaves its intent open; a second restore is a no-op.
- [ ] C6: A `pkg/verify` model of the sweep lifecycle proves no applied action is lost on restore, no delete occurs without an intent, and journal replay is idempotent; property tests cover path safety and plan determinism.
- [ ] C7: Witness attribution works across a fixture session start → exit → surviving child: the child is flagged as an orphan candidate with its evidence chain; without witness/log evidence attribution is `inferred` or `unknown`, never fabricated; the omp worker daemon is classified as review.
- [ ] C8: Packaging produces `Curfew.app` launched from `~/Applications` with no root for read-only scan; contract docs are updated and no secrets appear in journal or logs.
- [ ] C9: The Apps view lists installed apps with Spotlight last-used date (null shown as Never, never guessed), bundle size and residue size; selecting an app lists its exact residue paths; Uninstall previews bundle + residue and moves them to quarantine with journal/restore; running apps and `/System` apps are refused; Hermes and Curfew's own store are never touched.
- [ ] C10: `curfew why <pid|port|file|app> [--short|--tree|--json]` resolves the Why-It-Exists chain and Source (launchd/shell/ssh/cron/supervisor/init/unknown; unknown when nothing explains it); parent-exited/adoption/PID-reuse rules are tested (parent start-time invariant, session mismatch, recycled PID); launchd plist metadata (label, plist path, KeepAlive, schedule/triggers, Logs) is shown; a port held by PID 1 resolves to a socket-activated job when exactly one job claims it and stays `launchd` when ambiguous; `curfew all --summary --tree` groups by source; warnings list (public bind, root, high RSS, >90 d, temp cwd/exe, deleted binary, DYLD_*, no supervisor, parent exited) is emitted as review reasons; JSON shapes are pinned by golden tests and exit codes 0–6 behave as specified.
- [ ] C11: Security hardening is tested: Curfew never acts on itself, its ancestor shell, `sudo`, `tmux` or its terminal; confirmation names the exact pid and command; helper binaries are invoked by absolute path (not PATH); control and hidden Unicode characters are sanitized in terminal and JSON output; environment variables are not dumped; `curfew why --file <path>` identifies file holders and the Disk rule marks live-held paths Keep.
- [ ] C12: Model-fit guardrail: every verdict, eligibility, attribution, source, ranking and warning is computed by code rules; no runtime network call is required in v1. Any optional Jev shadow head is disabled by default, advisory only, logs agreement against code, and cannot authorize an action; tests assert the rules win and that the shadow path is off unless explicitly enabled. The temp-scratch precedence (`Clear now` over `Regenerable` in temp roots >48 h) is pinned in rule tests.

## Files to be touched

**New repo (`~/Projects/curfew`):**
- `workspace.blood`, `package.blood` — workspace and packages
- `packages/curfew.model/*` — types, source, warnings, why-chain, verdicts
- `packages/curfew.scan/*` — process/port/launchd/socketjob/fileholders/disk/worktree/session collectors, attribution
- `packages/curfew.apps/*` — installed-app discovery, last-used, residue map, uninstall plan
- `packages/curfew.exec/*` — planner, journal, executor, restore
- `packages/curfew.cli/*` — `curfew scan|why|all|apps|sweep|restore|witness`; JSON contract
- `packages/curfew.app/*` — `pkg/ui` views and detail inspector
- `packages/curfew.witness/*` — rolling ancestry sampler
- `tests/*_tests.blood`, `fixtures/` — rule corpus, golden scans, `json_contract.golden`, sanitize/self-protection fixtures
- `docs/features/agent-residue.md`, `DESIGN.md`, `FUNCTIONAL-SPECIFICATIONS.md`, `TECHNICAL-DOCUMENTATION.md`, `docs/known-issues.md`
- `scripts/` — app bundle, Info.plist, icon, packaging

**Legacy reference only (`~/Projects/dev-mode`):** `Sources/CurfewKit/OrphanScan.swift`, `HygieneReport.swift`, `docs/STATE-SNAPSHOT.md`, `docs/known-issues.md`.

## Out of scope

- Quiet-mode service stopping, bundles, privileged helper, root daemons; v1 is user-level residue only.
- Deleting user data, editing source, changing git history; uninstalling system apps, Homebrew/package-manager-managed apps, or running apps (refused until quit).
- Apple per-user agent disabling and remote-access path changes.
- Menubar status item (window + optional CLI watcher first).
- Crypto/TLS, networking, production distribution/notarization.
- Model-driven auto-actions; no delete or reap without human confirmation.
- witr's Go code, multi-OS/container/systemd scope, root escalation, arbitrary process actions (kill/pause/resume/renice), environment dumps, file-lock scanning beyond the file-holder query, TUI as primary (optional `curfew tui` later), release attestations.

## Verification

- **C0:** `blood check && blood test`; `blood build curfew.main -o build/curfew && ./build/curfew scan --json`; `blood --version`.
- **C1:** time `curfew scan --json`; compare counts to `ps`/`lsof`/`du` samples; assert <10 s; profile ancestry reads to confirm memoization.
- **C2/C3:** `blood test -k rules`; property-test seeds; fixture scan against golden JSON.
- **C4:** run the built app; capture night + paper at 1280×880 and 1024×768; compare to `docs/plans/mockups/2026-12-22-curfew-rewrite/overview-{dark,light}.png`; assert no horizontal scroll and no clipped text.
- **C5/C6:** sweep a `TempDir` fixture with planted files; inspect `journal.jsonl` (intent before outcome); kill mid-run and rerun; `blood test -k sweep`; `pkg/verify` reports `Proved`.
- **C7:** fixture process tree; start witness, spawn root + child, kill root, assert candidate; check omp worker daemon classification on this Mac.
- **C8:** build app; open from `~/Applications`; scan without sudo; grep journal/logs for secrets.
- **C9:** `mdls -name kMDItemLastUsedDate` on this Mac vs `curfew apps --json`; fixture app bundle + residue tree → uninstall preview → quarantine → restore; running app refusal; Hermes path refusal.
- **C10:** `curfew why --pid <pid> --tree`, `curfew why --port <port> --json`, `curfew why --file <path>`, `curfew why --app <name>` on this Mac; compare ancestry to `ps` and source to `launchctl list`/plist; launchd socket-job fixture + `launchctl print`; `curfew all --summary --tree --json`; `blood test -k why`; golden JSON diff; exit-code matrix 0–6.
- **C11:** `blood test -k security`; fixture command lines with ESC/C1/bidi chars; fixture ancestry containing Curfew/shell/sudo/tmux/terminal; assert absolute binary paths in code; grep output for env/secret leakage.
- **C12:** `blood test -k rules` covers temp-scratch precedence and all verdict/eligibility tables; run the binary with network blocked and assert identical output; inspect the shadow flag is off by default; confirm no code path calls a model for an action.

## Linked artifacts

- `docs/plans/2026-12-22-curfew-rewrite-spec.md` — product, rules, data model, Blood architecture, UI spec, witr adopt/adapt/skip (§11), model-fit review (§13).
- `docs/plans/2026-12-22-curfew-rewrite-model-fit.md` — wwjd atomization (12 atoms), Jev sample results, reviewed routing and calibration plan.
- `docs/plans/mockups/2026-12-22-curfew-rewrite/` — approved mockup, tokens, PNGs, README.
- `DESIGN.md` — cool graphite/cobalt design system, tokens, states, motion.
- `FUNCTIONAL-SPECIFICATIONS.md` — first run, scan, processes, ports, disk, sessions, apps, sweep, restore, why, edge cases.
- `TECHNICAL-DOCUMENTATION.md` — Blood workspace/packages, collectors, why-chain/source/warnings, journal, witness, JSON contract.
- `docs/features/agent-residue.md` — screens, rules, evidence.
- `docs/known-issues.md` — entries opened during the rewrite; legacy KIs referenced.

## Risks

- **Blood is pre-alpha (v0.0.19).** Process spawn/signals, UI canvas or `.app` packaging may have gaps. M0 gates the stack; fallbacks: `std.sys.Process`/FFI for process control, `pkg/ui` canvas or `pkg/tui`; do not start M2 until M0 passes.
- **Scan cost.** Walking 100+ GB of caches can be slow; use directory metadata and bounded depth, never read file contents; budget scan time.
- **False orphan attribution.** Witness must label observed/logged/inferred/unknown; never auto-reap; re-check pid + start time + command at signal time; parent start-time invariant + session adoption prevent stitching recycled PIDs.
- **launchd plist/socket-job parsing.** Binary plists, `launchctl print` output and permission limits vary by domain; parse defensively, cache, treat ambiguity as `launchd`, and show "not reported" rather than guessing.
- **Warning false positives.** Root processes, long uptime and temp dirs are normal on macOS; warnings are review reasons only, never verdicts or actions.
- **Sanitization.** Process names/paths can contain control or hidden Unicode; sanitize at the display/JSON boundary and test with adversarial fixtures.
- **Deleting caches breaks offline builds.** Only Clear-now items are preselected; regenerable/review require explicit selection and show the cost.
- **Owner approval gate.** This plan stays `draft` until the owner approves; no build before then.

## Dependencies

- Blood compiler v0.0.19 on this Mac (not installed as of 2026-12-22; installer needs owner approval).
- Owner approval of this plan (UI already approved).
- `pkg/verify` for model checking; `pkg/ui`, `ui.app`.
- macOS tools invoked by absolute path: `/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl`, `/usr/bin/mdls`, `/usr/bin/plutil`, `/usr/bin/git`, `/usr/bin/du`.

## Notes

- `~/Projects/dev-mode` remains the legacy reference and incident ledger.
- Hermes cache is off the table by owner ruling: `~/.hermes/**` is protected in rules, UI copy and tests.
- omp is first-class: `~/.omp` (agent.db, history.db, logs, run/daemon), `~/Library/Application Support/Tern/omp`, processes `omp`, `__omp_worker_daemon`, `__omp_worker_js_eval_process`.
- witr evaluation is incorporated in spec §11 and in M1/M2/M3/M5 above; no Go code is vendored; UI layout unchanged from the approved mockup.
- wwjd model-fit review is recorded in `2026-12-22-curfew-rewrite-model-fit.md` and spec §13: 12 atoms, partial fit, 10/11 Jev sample agreement, rules remain the only authority, optional Jev shadow only after calibration.

## Evidence

**M0 spike — 2026-12-21/22 — base commit `3249abd`; plan remains `status: active` (M0 is the gate, not the project completion).**

### 1. Blood install and toolchain smoke

Official installer pinned to v0.0.19 (no root):

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.19
```

```text
Downloading blood 0.0.19 (macos-arm64) from anomalyco/blood...
Installed blood 0.0.19 to /Users/alejandrodelvillar/.blood/toolchains/v0.0.19
Set default toolchain to 0.0.19 (/Users/alejandrodelvillar/.blood/bin/blood)
```

```text
$ ~/.blood/bin/blood --version
blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)

$ shasum -a 256 /tmp/blood-0.0.19-macos-arm64.tar.gz
7cbb55dae59d7224e2d1fb1c6a204a4d360105c258f7a8a0e463637ced922128  blood-0.0.19-macos-arm64.tar.gz
```

The installed archive hash matches the release `SHA256SUMS.txt` entry (`7cbb55da…922128`). Throwaway `blood new hello`:

```text
blood check: ok: check
blood test:  ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
blood build: ok: built hello.main -> build/hello
run:         hello from hello
```

### 2. Platform probes (`spike/probes`, built from `curfew.spike.probes.main`)

All helpers invoked by absolute path through `std.sys.Process`; SIGTERM via `std.sys.Process.kill(pid, 15)` (no FFI needed). Real run output:

```text
ps: PASS lines=636 elapsed_ms=23
lsof-listen: PASS ports=50 elapsed_ms=14
launchctl-list: PASS lines=588
launchctl-print: PASS uid=501 bytes=121813
launchctl-print-service: PASS label=com.apple.progressd
mdls: PASS kMDItemLastUsedDate = 2026-12-23 01:22:00 +0000
binary-plist: PASS magic_ok=true label=curfew.m0.probe sock=curfew-probe keep=true
git: PASS head=3249abd
git-worktree: PASS lines=4
du: PASS 165036	/Users/alejandrodelvillar/Projects/curfew
sigterm: PASS pid=8262 exit=signal(15)
lsof-file: PASS holder_pid=8265 matched=true
launchd-plists: PASS total=39 parsed=35 socket_jobs=0 sample_label=ai.hermes.gateway sample_sock=
socket-job-fixture: PASS sock=curfew-probe
cache-walk: PASS files=10000 dirs=1058 bytes=3231039934 ms=52
probes: ALL PASS
```

- `/bin/ps -axo pid=,ppid=,uid=,rss=,etime=,lstart=,command=` → 636 lines in 23 ms.
- `/usr/sbin/lsof -nP -iTCP -sTCP:LISTEN` → 50 listening rows in 14 ms (dual-stack rows included).
- `/bin/launchctl list` → 588 lines; `/bin/launchctl print gui/501` → 121,813 bytes; per-service print via `launchctl print gui/501/com.apple.progressd` PASS.
- `/usr/bin/mdls -name kMDItemLastUsedDate /Applications/Firefox.app` → real date `2026-12-23 01:22:00 +0000`.
- Binary plist: wrote XML, `/usr/bin/plutil -convert binary1`, confirmed `bplist00` magic, `/usr/bin/plutil -convert json -o -` parsed `Label=curfew.m0.probe`, `SockServiceName=curfew-probe`, `KeepAlive=true`; no custom plist parser.
- `/usr/bin/git -C ~/Projects/curfew rev-parse --short HEAD` → `3249abd`; `git worktree list --porcelain` → 4 lines.
- `/usr/bin/du -sk ~/Projects/curfew` → `165036`.
- SIGTERM: spawned `/bin/sleep 30` (pid 8262), killed with `std.sys.Process.kill`, `ps` gone, exit `signal(15)`.
- File holders: `/usr/sbin/lsof -nP -F pcn -- <file>` matched live `/usr/bin/tail -f` pid 8265.
- `~/.cache` metadata walk (no content reads): 10,000 files, 1,058 dirs, 3,231,039,934 bytes in **52 ms**.
- Launchd plist scan (`~/Library/LaunchAgents` + `/Library/LaunchAgents`): 39 plists, 35 parsed with a Label, 0 with `SockServiceName` on this Mac; the fixture plist with `SockServiceName=curfew-probe` was detected PASS. Four unparsed/no-Label cases are tracked as `KI-2`.

### 3. `pkg/ui` probe (`spike/ui`)

The spike window has a canvas treemap (5 filled rects = 10 triangles), an 8-row scrollable list, text, a Paper theme switch, a measured-text line, and `ui.Cmds.send` on theme toggle.

```text
blood check: ok: check
blood test:  ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
blood build curfew.spike.ui.main -o build/Curfew:
  ok: built curfew.spike.ui.main -> build/Curfew  (5.878 s, 1,538,003 bytes, Mach-O 64-bit arm64)
```

Headless test (`ui.Window.headless` + `ui.Scene.step_with` + `ui.OutlineText`) asserts layout rects for root/treemap/rows/measured, `a11y_count > 0`, `fb.tris.len() == 10`, `fb.runs.len() > 0`, theme toggle state and `ui.Cmds.len() == 1`, then re-renders in paper. `v.measure_text("Curfew M0 probe", title_font)` reports 149 px in the live window.

### 4. Packaging and launch

Packaged as a distinct bundle so the legacy `~/Applications/Curfew.app` is not touched:

```text
~/Applications/Curfew-v2-spike.app
  Contents/MacOS/Curfew             (sha256 9f38b63dc4a3ae4f8a6ed8730d7535e44b02437e47d2d9a4e265d308702c5518)
  Contents/Resources/Curfew.icns    (51,151 bytes, 10-image iconset)
  Contents/Info.plist
    CFBundleIdentifier = dev.curfew.spike
    CFBundleName       = Curfew v2 Spike
    CFBundleExecutable = Curfew
    CFBundleIconFile   = Curfew
    CFBundlePackageType= APPL
```

```text
codesign --force --deep --sign - ~/Applications/Curfew-v2-spike.app
codesign --verify --deep --strict --verbose=2 ~/Applications/Curfew-v2-spike.app
  valid on disk / satisfies its Designated Requirement
open -n ~/Applications/Curfew-v2-spike.app
ps -axo pid,uid,command:
  12169   501 /Users/alejandrodelvillar/Applications/Curfew-v2-spike.app/Contents/MacOS/Curfew
```

First live launch showed the list rows rendered as blank bars (text shared the row container style/padding). Fixed by separating row container and text styles and rebuilding/resigning; final launch showed the full 8-row list. Screenshot read at `/Users/alejandrodelvillar/.hermes/profiles/builder/cache/scratch/m0/curfew-v2-spike-window.png` (3420×2224): dark graphite window, "Curfew M0 probe" title, "Paper theme" switch, `measure_text= 149px · picked= 0 · cmds= 0`, five-tile canvas treemap, and all eight readable rows; no clipping or blank rows. App quit after capture; no spike process left running.

Legacy bundle verified intact: `~/Applications/Curfew.app` still has `CFBundleIdentifier=dev.curfew.menubar`, `CFBundleShortVersionString=0.2.1`, `CurfewRepoPath=/Users/alejandrodelvillar/Projects/dev-mode`.

### 5. Gaps and fallbacks recorded

- **Packaging name collision (`KI-1`):** the legacy `Curfew.app` occupies the default v2 bundle name; M0 used `Curfew-v2-spike.app` / `dev.curfew.spike`. M5/C8 must pick a distinct final name or explicitly retire the legacy app.
- **Launchd plist coverage (`KI-2`):** 4/39 scanned plists yielded no Label through `plutil` → `std.json.Cursor`; no real socket-activated launchd job exists on this Mac, so `SockServiceName` detection is fixture-proven only.
- **Process/signal fallback not needed:** `std.sys.Process.run_status`, `std.sys.spawn_io`, and `std.sys.Process.kill` cover the M0 probes; FFI `kill(2)`/`posix_spawn` remains unexercised.
- **Binary plist decision:** `/usr/bin/plutil -convert json -o -` plus `std.json.Cursor` is the chosen path; no third-party parser.
- **`pkg/ui` decision:** `ui.Scene`/`ui.run`/`ui.kit`/canvas/scroll/headless all work; no `pkg/tui` fallback needed for M0. `pkg/verify` was not exercised in M0 (scheduled for M4).
- **Files created:** `spike/workspace.blood`, `spike/package.lock`, `spike/.gitignore`, `spike/probes/package.blood`, `spike/probes/main.blood`, `spike/ui/package.blood`, `spike/ui/main.blood`, `spike/ui/ui_tests.blood`; external bundle `~/Applications/Curfew-v2-spike.app`; `docs/known-issues.md`. `spike/.blood/` and `spike/build/` are ignored and not committed.

**M1 model + fixture scan — 2026-12-22 — base commit `26497fa`; plan remains `status: active` (M2–M5 pending).**

### 1. Workspace and packages

Root: `workspace.blood` (`members: ["packages/curfew.model", "packages/curfew.cli", "tests"]`), `packages/curfew.model/package.blood`, `packages/curfew.cli/package.blood` (`entry: "curfew.main"`), `tests/package.blood`, `fixtures/`, `.gitignore` adds `.blood/`. Deviation to report: the plan file map lists a root `package.blood`; in a Blood workspace the root carries `workspace.blood` and each package carries its own `package.blood`, so there is no root `package.blood` (the CLI entry still builds as `curfew.main`).

`packages/curfew.model` (pure, no deps, no I/O/network): `types.blood` (Category, Verdict, Action, Confidence, SourceType, UninstallEligibility, Source, ProcessRef, Warning, Evidence, ResidueItem, ResiduePath, AppRecord, Totals, Filters, ScanReport), `facts.blood` (fixture facts + Corpus), `text.blood` (path helpers), `source.blood` (walk_chain, resolve_source, warnings_for, warning code constants), `process.blood` (decide_process/process_item, protected set, orphan candidate rules, reap_guard), `port.blood` (socket-job resolution, ambiguity stays launchd, dead job, unowned, missing owner), `disk.blood` (protected set, path safety, symlink resolution, disk verdict precedence, worktrees, sessions, rebuild cost), `apps.blood` (eligibility facts, residue certainty, last-used label), `totals.blood` (compute_totals, reconcile), `report.blood` (build_report, report_json).
`packages/curfew.cli`: `fixtures.blood` (fixture loader, `--fixtures DIR|FILE`), `main.blood` (read-only `curfew scan [--json]`; no sweep/reap/uninstall verbs exist in M1).

### 2. Verification commands (real output)

```text
$ blood --version
blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1)

$ blood check
ok: check

$ blood test
ok listed=0 picked=24 executed=13 passed=24 failed=0 skipped=0 refused=0 cached=11

$ blood test -k property --seeds 0:64
ok listed=0 picked=4 executed=4 passed=4 failed=0 skipped=0 refused=0
# each property: pass cases=64 (path safety, temp precedence, totals, reap safety)

$ blood lint
# exit 0, 0 warnings (advice-only needless_clone on read-borrow clones remains)

$ blood build curfew.main -o build/curfew
ok: built curfew.main -> build/curfew   (516,531 bytes)

$ ./build/curfew scan
scan complete: 80 items, 6 apps
clear_now=457839104 regenerable=65068582957 review=3262543436 keep=3344119360
processes=29 ports=9 errors=1 notes=1
# exit 0

$ ./build/curfew scan --json > build/scan.json          # exit 0
$ ./build/curfew scan --json --fixtures fixtures/corpus_incomplete.json
# exit 1; scan="incomplete", Errors=["unreadable path: /Users/owner/Library/Caches/com.apple.protected"],
# Notes=["partial fixture: one cache root could not be read", "incomplete reason: permission: ..."]
$ ./build/curfew bogus                                 # exit 4 (usage)
$ ./build/curfew scan --json --fixtures /nonexistent    # exit 5 (cannot read fixture corpus)

$ ./build/curfew scan --json | cmp - fixtures/scan.golden.json
golden: identical
```

Golden: `fixtures/scan.golden.json` (72,147 bytes) pins the compact report; `tests/golden_tests.blood` compares the model report and round-trips `std.json.decode<ScanReport>` → `encode` identically. `grep -rnE 'Jev|jev|http|std\.sys\.Net|std\.net' packages tests` → no matches: rules are the only authority, no network/model runtime (C12).

### 3. Scan JSON contract sample (fixture corpus)

Top-level shape emitted: `{CapturedAt, Hostname, Version, BootedAt, Total, Filters, scan, totals, Items, Apps, Errors, Notes}`.

```json
{"CapturedAt":1797940800,"Hostname":"curfew-fixture-mac","Version":"2.0.0-m1","BootedAt":1797900000,"Total":80,"Filters":{"source":"","category":"","listening":false,"warnings":false},"scan":"complete","totals":{"clear_now":457839104,"regenerable":65068582957,"review":3262543436,"keep":3344119360,"processes":29,"ports":9,"items":80,"apps":6},"Items":[...],"Apps":[...],"Errors":["mdls: 1 app returned no Spotlight date (shown as Never)"],"Notes":["fixture corpus: M1 model rules; collectors arrive in M2"]}
```

Verdict counts over the 80 items: `ClearNow 5, Regenerable 7, Review 28, Keep 40`. Totals reconcile exactly: `tests/disk_tests.blood` ("totals reconcile exactly with the items (C3)") recomputes the four byte buckets, process/port counts (29/9), `Total == Items.len() == 80`, `apps == 6`, and `reconcile()` returns true; Hermes items are 0 bytes (never counted).

Representative items:

```text
proc:4300  ClearNow Reap     proc.orphan_clear    Observed  source=Init  (tail -f /dev/null, witness root exited, ppid 1, no port/file)
proc:4200  Review   Inspect  proc.daemon_helper  Inferred  source=Init  (__omp_worker_daemon)
proc:500   Review   Inspect  proc.candidate_no_evidence Unknown source=Unknown parent_exited=true ("pid recycled: parent started after child")
proc:510   Keep     Inspect  proc.keep           Unknown   source=Unknown ("parent unreadable (exists, not gone)")
proc:520   Review   Inspect  proc.candidate_no_evidence Inferred source=Init parent_exited=true (session mismatch adoption)
port:5432  Keep     Inspect  port.socket_job     Logged    source=Launchd dev.postgres.socket, note "Sockets: port 5432 (launchd starts /opt/homebrew/bin/postgres on a connection)"
port:5433  Keep     Inspect  port.socket_job_ambiguous Inferred source=Launchd launchd (two jobs claim port; stays launchd)
port:8888  Review   Inspect  port.dead_job       Logged    source=Launchd dev.dead.job
disk-temp-uv ClearNow Reclaim disk.temp_precedence Observed ("temp root, older than 48 h, no owner: Clear now beats Regenerable", label uv-cache)
disk-hermes  Keep   Inspect  disk.protected:hermes-protected (bytes 0, never counted or swept)
disk-symlink-escape Keep Inspect disk.protected:hermes-protected (resolved symlink target)
disk-build-stale Review Quarantine disk.build_stale (repo 40 d / artifact 30 d old)
disk-build-warm  Keep Inspect disk.build_warm (repo 3 d / artifact 2 d old: stays warm)
Blender    Normal  uninstallable=true  last_used=null  residue certain=[false,true,true]
Firefox    Running uninstallable=false "Running — quit first"
Hermes/Curfew Protected; Safari System; Ollama PackageManager — all uninstallable=false
```

### 4. Rule coverage and tests (24 tests, `tests/*_tests.blood`)

- `tests/rules_tests.blood`: recycled PID stops chain + `parent_exited`; session-mismatch adoption (Init, not started-by); unreadable parent vs absent parent; source taxonomy (launchd label + plist metadata `keep_alive`/`trigger`/`domain`/logs, shell, ssh + remote_ip, cron, supervisor pm2, init, unknown); warning codes (all 13 emitted as review reasons); process classification over fixture corpus (protected self/ancestor, launchd service, app-owned, session-owned, orphan ClearNow, omp daemon Review, candidate port, no evidence, young, other uid, recycled, unreadable, adopted, gone, pm2/ssh/cron sources, high_rss/high_cpu/long_uptime, public_bind/deleted_binary/dyld_injection, temp_cwd/temp_exe); `reap_guard` refuses mutated candidates (C2); ports (socket job, ambiguity, dead job, unowned, missing owner, orphan, live owner, plain launchd).
- `tests/disk_tests.blood`: temp-scratch precedence >48 h beats Regenerable; boundary at exactly 48 h stays Keep; owned temp Keep; regenerable/disposable/build/worktree/session-history/unlabeled/keep; every Regenerable/Review disk row has rule + restore cost (C3); protected set refusals for `~/.hermes/**`, Curfew store, `/System`, `/usr`, `.app`, `.git`, current cwd, `~/.ssh`, live-held, symlink escape; path safety (relative, `..`, system, hermes, curfew store refused; allowed roots accepted); selectable only when safe; worktrees dirty/merged/old/clean; sessions live/history/Hermes 0 bytes/confidence Observed/Logged/Unknown; totals reconciliation.
- `tests/apps_tests.blood`: Blender normal + null last-used → Never + name-only residue `certain:false`; Firefox running refused; Hermes/Curfew protected; Safari system; Ollama package-manager; residue match certainty and last-used labels.
- `tests/property_tests.blood` (seeded Tape, 8 seeds default, 64 seeds verified): path safety + symlink escape never selectable; temp >48 h no owner ClearNow regardless of cache label; totals reconcile on generated corpora; no process offered for reap unless parent gone, not launchd, caller uid, not protected.
- `tests/golden_tests.blood`: JSON contract keys, evidence on every item, round-trip stable, golden scan identical, incomplete scan names reasons/errors and reconciles.

Fixtures: `fixtures/corpus.json` (29 processes incl. omp daemon + orphan tail + recycled/adopted/unreadable/gone + launchd service + pm2/ssh/cron trees; 9 ports incl. one/two-job socket fixtures, dead job, unowned, missing owner; 32 disk facts incl. temp uv scratch, uv/hf/hy3dgen/sccache/homebrew/pnpm/npm, artifacts, protected set, symlink escape, dirty worktree, session history, unlabeled; 4 worktrees; 6 sessions incl. Hermes; 6 apps Blender/Firefox/Hermes/Curfew/Safari/Ollama), `fixtures/corpus_incomplete.json`, `fixtures/scan.golden.json`.

### 5. Gaps and KIs

- `KI-3`: unlabeled `ppid == 1` processes resolve to `Init`; launchd jobs without plist/`launchctl` metadata are indistinguishable from adopted orphans until M2 supplies launchd membership.
- `KI-4`: `name_mismatch` warning is a substring heuristic; calibrate thresholds later.
- `KI-5`: M1 scan is fixture-backed and resolves `fixtures/` relative to cwd; M2 replaces the loader with real collectors.
- M1 exit codes are 0 complete / 1 incomplete / 4 usage / 5 fixture load failure; full 0–6 matrix and golden CLI matrix are M5.
- No collectors, mutations, sweep/reap/uninstall, UI edits, root/sudo, or network calls were added.
- Files created: `workspace.blood`, `.gitignore` (+`.blood/`), `packages/curfew.model/{package.blood,types.blood,facts.blood,text.blood,source.blood,process.blood,port.blood,disk.blood,apps.blood,totals.blood,report.blood}`, `packages/curfew.cli/{package.blood,fixtures.blood,main.blood}`, `tests/{package.blood,helpers.blood,rules_tests.blood,disk_tests.blood,apps_tests.blood,property_tests.blood,golden_tests.blood}`, `fixtures/{corpus.json,corpus_incomplete.json,scan.golden.json}`, `docs/known-issues.md` (KI-3..KI-5).

**M2 collectors (real read-only scan) — 2026-12-22 — base commit `50ccd16` (M1), findings commit `aa93b8f`; plan remains `status: active` (M3–M5 pending).**

### 1. What shipped

New package `packages/curfew.scan` (deps: `curfew.model` only; `curfew.model` stays pure):

- `exec.blood` — absolute-path tool runner (`/bin/ps`, `/usr/sbin/lsof`, `/bin/launchctl`, `/usr/bin/plutil`, `/usr/bin/mdls`, `/usr/bin/git`, `/usr/bin/du`, `/usr/bin/id`, `/usr/sbin/sysctl`), clock/stat epoch helpers, never-failing numeric parse.
- `parse.blood` — pure parsers (unit-tested on recorded output): `ps` snapshot (`etime`/`time`/`stat`/`tty`/`sess`/`command`), `lsof -F pcPn` listeners, `lsof -F pcn` cwd+files+holder names, `launchctl list` (`-` = loaded not running), `launchctl print` `services = {` block, `sysctl kern.boottime`, batched `mdls` dates (`(null)` → none, non-UTC rejected), `git worktree list --porcelain`, `du -sk`, and plist JSON metadata (Label, KeepAlive, StartInterval/StartCalendarInterval/WatchPaths/QueueDirectories/RunAtLoad/Sockets, StandardOutPath/ErrorPath, SockServiceName, Program; `{}` → `no_label`).
- `launchd.blood` — membership across **both** domains (`launchctl list` + `launchctl print system`), plist index by filename across `~/Library/LaunchAgents`, `/Library/LaunchAgents`, `/Library/LaunchDaemons`, `/System/Library/LaunchAgents`, `/System/Library/LaunchDaemons`; metadata filled once per running label (budget 220 plutil calls); `socket_claims` (SockServiceName + `launchctl print <domain>/<label>`) called only for PID-1 listeners; `dead_job_for` exact label-tail match only.
- `disk.blood` — `measure_roots`: depth-3 leaf expansion (≤2500 tasks; files inside split dirs measured individually) → 48 round-robin buckets → 12 concurrent `/usr/bin/du -sk -- <paths>` via `for_n_bounded` + `PoolTasks`; TCC denials named; errors deduped; symlinked roots recorded as `SymlinkFact` and never followed.
- `collect.blood` — one `/bin/ps` snapshot, lsof enrichment (cwd, user open files, ports), launchd fill, own-pid ancestry + session, cache/artifact/temp roots, worktree scan (`git -C <repo> worktree list --porcelain`, `log -1 --format=%ct`, `status --porcelain` count, bounded 40 repos / 60 projects), session harnesses (Hermes off-table, Codex, Claude, OpenCode, ZCode, omp incl. `~/Library/Application Support/Tern/omp`, DSH), harness roots/children/logged entry counts.
- `apps.blood` — `/Applications`, `~/Applications`, `/Applications/Utilities`, `/System/Applications`; `plutil` Info.plist bundle id/version; batched `mdls` last-used (null → `last_used: null`, 42/107 apps); residue map by bundle id (`certain`) and display name (name-only) with existence check; bundle/residue bytes from the same du pool; running pids; system (`/System/`), package-manager (`/opt/homebrew/Caskroom`, Homebrew), protected (Hermes / Hermes Agent / Curfew / Curfew-v2-spike).
- `join.blood` — fact joins: disk facts (bytes, lstat age, file holders from the `lsof -F pcn` name/owner lists, live-held), worktree/session byte fill, port facts, `session_of`, `attribute_logged` (cwd under a live store → `logged_session`), `session_owners`.
- `scan.blood` — `collect()` → `curfew.model.Corpus`, sets `version: "2.0.0-m2"`, `scan: complete|incomplete`, `incomplete_reasons`, `errors`, `notes`.
- `packages/curfew.cli/main.blood` — `curfew scan [--json] [--fixtures DIR]`: default = real collectors; `--fixtures` keeps the M1 corpus for tests/golden; exit 0 complete / 1 incomplete / 4 usage / 5 fixture load.
- Model deltas (both keep the fixture golden byte-identical): `ProcFact.launchd_checked` (default `true`) gates the `ppid == 1 → Init` branch so an unconfirmed launchd membership stays `unknown` (KI-3 fix); `disk_protected_reason` `app-bundle` now requires `.app/Contents` or a direct child of an `/Applications` directory, so `~/Library/Caches/<bundle-id>.app` cache dirs are not misclassified as app bundles (found on the real machine: `chat.atomic.app`, `dev.kiri.app`, `dev.zcode.app`, `sh.brew.app`).

### 2. Verification commands (real output)

```text
$ blood check
ok: check

$ blood test
ok listed=0 picked=35 executed=13 passed=35 failed=0 skipped=0 refused=0 cached=22

$ blood test -k property --seeds 0:64
ok listed=0 picked=4 executed=4 passed=4 failed=0 skipped=0 refused=0
# each property: pass cases=64

$ blood lint
# exit 0; advice-only needless_clone in tests/disk_tests.blood (pre-existing style)

$ blood build curfew.main -o build/curfew
ok: built curfew.main -> build/curfew

$ ./build/curfew scan
scan complete: 1337 items, 107 apps (14076 ms)
clear_now=112181248 regenerable=73097048064 review=24078012416 keep=31493840896
processes=687 ports=37 errors=79 notes=3

$ time ./build/curfew scan --json > build/real-scan.json
real 0m13.702s  user 0m2.500s  sys 0m58.695s      # exit 0; 3 runs: 14.1 s, 13.7 s, 15.2 s

$ ./build/curfew scan --json --fixtures fixtures | cmp - fixtures/scan.golden.json
golden: identical
$ ./build/curfew scan --json --fixtures fixtures/corpus_incomplete.json >/dev/null ; echo $?
1
$ ./build/curfew bogus ; echo $?
4
$ ./build/curfew scan --json --fixtures /nonexistent ; echo $?
5
$ cd /tmp && /Users/alejandrodelvillar/Projects/curfew/build/curfew scan
scan complete: 1339 items, 107 apps (14721 ms)      # exit 0, cwd-independent (KI-5)
```

### 3. Real scan content (this Mac, 2026-12-22)

- **Processes** 687 items from one `ps` snapshot (ps count at the same moment: 690): sources Launchd 441 / Init 151 / Unknown 69 / Shell 28; verdicts: 66 app-owned Keep, 406 system-path Keep, 175 launchd_service Keep, 28 keep, 5 curfew-self-or-ancestor Keep, 5 protected-base Keep (WindowServer, loginwindow, Tailscale, Terminal, launchd), 1 session-owned, 1 other-uid. Warning histogram: `root` 139, `no_supervisor` 158, `temp_cwd` 89, `name_mismatch` 115 (KI-4), `high_cpu` 5. No `ClearNow` process — no orphan candidate has the ended-session evidence the rule requires (witness is M5).
- **Ports** 37 items = 37 unique ports from `lsof -F pcPn -iTCP -sTCP:LISTEN` (exact set match; the 50 raw rows collapse dual-stack IPv4/IPv6 listeners, public bind address preferred). All 37 `port.owner_keep`; no PID-1 listener on this Mac, so socket-job / dead-job / unowned paths remain fixture-proven (KI-8).
- **Launchd** 962 plist files across the five launchd dirs indexed by label (first hit wins); metadata (`plist`, KeepAlive, trigger, logs) filled for running jobs up to the 220-plutil budget; 4 Keystone `<dict/>` plists classified `no_label` (KI-2).
- **Disk** (du-exact): 13 `disk.regenerable` items — `~/.cache/uv` 16,282,252 KB, `~/.cache/huggingface` 14.2 GB, `~/Library/Caches/Mozilla.sccache` 10,420,424 KB, `~/.cache/hy3dgen` 7.2 GB, `~/Library/pnpm` 6,878,064 KB, `~/.npm` 4.8 GB, `~/.rustup` 2.4 GB, `~/Library/Caches/Homebrew` 2.3 GB, `~/.bun` 1.6 GB, `~/Library/Caches/Google` 1.5 GB, `~/Library/Caches/pnpm`, `ms-playwright`, browser caches; 163 unlabeled cache children (`Review`, 11.4 GB); 307 temp entries older than 48 h → `disk.temp_precedence` ClearNow (0.11 GB); 70 young temp entries Keep (0.51 GB); 13 project artifact dirs (`node_modules`/`.next`/`.build`/`target`): 10 `build_warm` Keep (12.4 GB), 1 `build_stale` Review; 39 live-held roots Keep (6.6 GB in the final run, up to 23 GB when a process holds a file under `~/.cache/uv` — KI-9); totals `clear_now` 0.11 GB, `regenerable` 73.1 GB, `review` 24.1 GB, `keep` 31.5 GB; `~/.hermes` never measured (session item bytes 0).
- **Worktrees** 3 extra worktrees (2 in `cruisingintelligence`, 1 in `elo-scenario-lab`), all dirty → `worktree.dirty` Review (2.08 GB total).
- **Sessions** hermes Keep (0 B, protected); codex 174.1 MB Review (logged events 2); claude 0.85 MB Review (logged 9); opencode 268.7 MB live Keep; zcode 10.44 GB Review (10,195,264 KB = du); omp 1.76 GB live Keep (root 20766, 1 child, includes Tern/omp 1.37 GB); dsh live Keep (Inferred, root 1137).
- **Apps** 107 bundles: 42 with no Spotlight date → `last_used: null` ("Never"); Blender 950 MB / null; Firefox Running (refused); Hermes, Hermes Agent, Curfew, Curfew-v2-spike Protected; Homebrew PackageManager; Opera/Firefox/Google Drive/OneDrive/Kiri/Tern/WhatsApp/Open Design Running; residue split bundle-id (`certain: true`) vs name-only (`certain: false`).
- **Errors** 79 named, all permission (KI-7): `~/Library/Caches/*` TCC dirs, `~/Library/Containers/*/Data`, `$TMPDIR/com.apple.*/TemporaryItems`; Notes line says totals are lower bounds.
- **JSON contract** unchanged (same keys, `Version: "2.0.0-m2"`, process items 687, `ports` 37, `items` 1337, `apps` 107); golden fixture identical.

### 4. Counts vs `ps` / `lsof` / `du`

| Source | Reference | curfew | Note |
| --- | --- | --- | --- |
| `/bin/ps -axo pid=` | 690 | 687–692 process items | same snapshot moment; `±` churn between runs |
| `lsof -F pcPn -iTCP -sTCP:LISTEN` unique ports | 37 | 37 | exact set match (`missing: []`, `extra: []`) |
| `du -sk ~/.cache/uv` | 16,282,252 KB | 16,282,252 KB | exact after per-file fix in split dirs |
| `du -sk ~/Library/Caches/Mozilla.sccache` | 10,420,424 KB | 10,420,424 KB | exact |
| `du -sk ~/Library/pnpm` | 6,878,064 KB | 6,878,064 KB | exact |
| `du -sk ~/.zcode` | 10,195,264 KB | 10,195,264 KB (session zcode) | exact |

First pass under-reported `~/.cache/uv` by 1.05% (16,111,928 vs 16,282,252 KB): a split directory's own files were never measured. Fixed by measuring direct files individually inside split dirs; re-verified exact above.

### 5. Gaps and KIs

- **KI-6 (High): 13.7–15.2 s real scan, over the C1 `<10 s` gate.** Dominated by the metadata walk (12 concurrent `du` children, sys ~55 s); everything else ~1.5 s. Seam for a faster walker: `curfew.scan.measure_roots`. No roots dropped.
- **KI-7:** 79 permission denials named in `Errors`; totals lower bounds (TCC).
- **KI-9:** live-held is whole-root → totals flip by 16.5 GB depending on one open file under a cache root.
- **KI-10:** `meta.current_cwd` empty in real scans → `current-session-cwd` protection inert (KI-10).
- **KI-11:** harness child attribution is cwd-only (0 children for codex/claude/zcode; `dsh` root picked the bridge pid); witness is M5.
- KI-8: socket-job / dead-job / unowned port rules have no real instance on this Mac (37/37 owner_keep) — fixture-proven only.
- No mutations, no sweep/reap/uninstall verbs, no UI edits, no network/Jev, no root, no secrets. `curfew.model` stays pure (no I/O added).
- Files: new `packages/curfew.scan/{package.blood,exec.blood,parse.blood,launchd.blood,disk.blood,collect.blood,join.blood,apps.blood,scan.blood}`; changed `packages/curfew.cli/{main.blood,package.blood}`, `packages/curfew.model/{facts.blood,source.blood,disk.blood}`, `tests/{package.blood,collector_tests.blood}` (11 new collector tests, 24 → 35), `workspace.blood`, `docs/known-issues.md` (KI-2/3/5/6/7/8 updated, KI-9/10/11 new). No fixture or golden file changed.

**M2b bulk walker (`getattrlistbulk`) + KI-10 — 2026-12-22 — base commit `3f1abed`; plan remains `status: active` (M3–M5 pending).**

### 1. Integration

- `packages/curfew.scan/bulk.blood`: Blood FFI walker (`ffi: Ffi { symbols: ["getattrlistbulk"] }` in `curfew.scan` and `curfew.cli` manifests; `pub shareable extern service Sys { fn getattrlistbulk(dirfd, alist, mut buf, options) }`; `@repr(C) @derive(Copy) struct AttrList` = 24-byte `struct attrlist`). Record layout verified with ctypes probes (`~/.hermes/cache/scratch/m2perf/probe2..5.py`) for `RETURNED_ATTRS|NAME|DEVID|OBJTYPE|OBJID|FILEID|ERROR` + file `LINKCOUNT|ALLOCSIZE|DATALENGTH`: `u32 length; attribute_set returned; [u32 error]; attrref name; u32 devid; u32 objtype; fileid objid (8B); u64 fileid; u32 linkcount; i64 allocsize; i64 datalength; name bytes` — probe confirmed `devid == st_dev`, `fileid == st_ino`, `linkcount == st_nlink`, `alloc == st_blocks*512`, `datalength == st_size` on pnpm store files and uv archive dirs.
- `walk_dir` counts regular-file `ALLOCSIZE`, hardlink-dedupes by `fileid` only when `linkcount > 1` (map holds just the multi-link inodes), records `.`/`..` skips, counts dirs/links/others, names unreadable leaves (`unreadable path: <dir>`, ≤24 per root) and flags `failed` on a non-permission root open error or a `getattrlistbulk` errno. 256 KiB buffer and 400-level depth cap per task.
- `measure_roots` (`disk.blood`) is the single seam: classify roots by `lstat` (missing → skip, symlink → `SymlinkFact` + KiB from `lstat`, single file → KiB from `lstat`, dir → bulk task), alias roots whose path repeats (app residue dir that is also a cache root: 748 → 716 walked roots), walk with `for_n_bounded(n, 8)` (`WALK_CONCURRENCY`), aggregate to `Measured` (KiB = bytes/1024, exact against `du -sk`), merge `errlog` into `Errors`, and fall back to the retained `du` bucket path only for `failed` roots. `DiskMeasure` gains `notes` (dedupe/fallback/alias lines) and `walked/dup_bytes/dup_files`; `scan.blood` merges the notes and adds `timings: total … ms, disk walk … ms (N roots, D hard-link dup(s), pool width W)` and `disk walk: N root(s) via getattrlistbulk, T du fallback task(s)` to the report Notes.
- KI-10: `curfew.scan.cwd_now()` (`std.sys.cwd()` via `std.sys.FsSys`, provided in `curfew.cli/main.blood`, `getcwd` declared in `tests/package.blood`) fills `meta.current_cwd`; scan Notes/`timings` and the JSON are unchanged for the contract.
- No model rule changed in M2b; `curfew.model` stays pure.

### 2. Verification (real output)

```text
$ blood check
ok: check

$ blood test
ok listed=0 picked=37 executed=14 passed=37 failed=0 skipped=0 refused=0 cached=23

$ blood test -k property --seeds 0:64
ok listed=0 picked=4 executed=4 passed=4 failed=0 skipped=0 refused=0

$ blood build curfew.main -o build/curfew
ok: built curfew.main -> build/curfew

$ time ./build/curfew scan --json > build/real-scan.json      # 3 runs
real 13.68 / 13.69 / 13.70 s  (exit 0)
# Notes (from the JSON): timings: total 13694 ms, disk walk 11169 ms (716 roots, 2124 hard-link dup(s), pool width 10)
#                        disk walk: 716 root(s) via getattrlistbulk, 0 du fallback task(s), 0 bucket(s)
#                        bulk walk: 2124 hard-link duplicate(s) counted once (1193287680 bytes skipped)
# totals: clear_now=117841920 regenerable=73097048064 review=24084344832 keep=31308261376
#         processes=686 ports=37 items=1336 apps=107 errors=79

$ ./build/curfew scan --json --fixtures fixtures | cmp - fixtures/scan.golden.json
golden: identical

$ cd ~/.cache && /Users/alejandrodelvillar/Projects/curfew/build/curfew scan --json | grep -o 'disk.protected:current-session-cwd' | head -2
"rule":"disk.protected:current-session-cwd"      # KI-10 fix observed end-to-end (scan run from a cache root)
```

### 3. Bytes vs `du -sk` (exact)

| Root | curfew (KB) | `du -sk` (KB) | match |
| --- | --- | --- | --- |
| `~/.cache/uv` | 16,282,252 | 16,282,252 | exact |
| `~/Library/Caches/Mozilla.sccache` | 10,420,424 | 10,420,424 | exact |
| `~/Library/pnpm` | 6,878,064 | 6,878,064 | exact |
| `~/.zcode` (session zcode) | 10,195,264 | 10,195,264 | exact |
| `~/.cache` | 43,108,192 items + 480 direct root files = 43,108,672 | 43,108,672 | exact |

Hardlink dedupe: 2,124 duplicate inodes skipped, 1,193,287,680 bytes (uv/pnpm/npm stores + Electron framework copies) — matches the spike's `statsum.py` hardlink delta pattern; dedupe is per root, like `du`. `~/.cache` direct root files (`.DS_Store`, `graphify-rebuild.log`, driver `.py`, lock/log files = 480 KB) are not residue rows; `du` counts them, so items sum + those files reconciles.

### 4. Timing — gate still missed on this host (KI-6, KI-12)

- M2 (`du` buckets): 13.7–15.2 s, `sys` ~55–59 s.
- M2b (bulk walker): **13.7 s** wall, disk walk **11.2 s**, `sys` 19.7 s, `user` 1.2 s; pool width 10; 716 roots; 0 `du` fallback.
- CPU work fell ~3x (`sys` 58 → 20 s) but wall did not: the walk uses ~1.5–2 cores (`sys` 19.7 s / wall 13.7 s). Concurrency 8 and 16 give the same wall (`sys` 31.6 s at 16, wall 14.7 s). The same walker binary measured **2.08 s** for `~/.cache` (475k files) in the isolated spike and **6.1 s** during this session (host metadata state ~3x slower; 4 parallel `walkbin` processes gave 2.5x wall speedup on disjoint roots: 25 s → 10 s). So on this host today the floor is ~11 s for ~2M files; under the spike's isolated conditions the same code would be ~3–4 s. KI-12 records the in-process scaling question (why `PoolTasks` workers do not run the FFI loop concurrently); KI-6 stays open with the walker adopted.
- No roots were dropped; `/Applications` bundles (107 roots, 367k files), project artifacts (13 dirs, 523k files), cache roots and 307 temp entries are all still measured.

### 5. Files and KIs

- New: `packages/curfew.scan/bulk.blood`. Changed: `packages/curfew.scan/{disk.blood,scan.blood,exec.blood,package.blood}`, `packages/curfew.cli/{main.blood,package.blood}`, `tests/{package.blood,collector_tests.blood}` (2 new KI-10 tests, 35 → 37), `docs/known-issues.md` (KI-6/KI-7/KI-9 updates, KI-10 fixed, KI-12 new). Probes: `~/.hermes/cache/scratch/m2perf/probe2..5.py`, `par_test.sh`. No fixture/golden/mockup/contract change; no mutations, no UI/M3, no network/Jev, no root.

**M2c KI-12 experiment (libc open/close via C shim) — 2026-12-22 — falsified, reverted; no code change; base `50a0f22`; plan stays `status: active`.**

- Hypothesis: `std.sys.Fs.open` (shareable service) serialises the walk across `PoolTasks` workers. Test: `packages/curfew.scan/bulk.blood` opened directories through a C shim (`curfew_open_dir`/`curfew_close_fd` in `packages/curfew.cli/shim.c`, `ffi.common: Link { c_sources: ["shim.c"] }` on the root package; path passed as `[u8]` → `(ptr, len)`, NUL-terminated on the C stack — no `std.ffi.CStr`, no `std.mem.Arena`). `c_sources` must live inside the package that declares them (`../…` is rejected at manifest check), so the shim belongs in `curfew.cli`.
- Measured (same host, same roots, byte-exact): `blood check` ok, `blood test` 37/37, build ok; 3 runs **13.67 / 13.57 / 13.59 s** wall, disk walk **11.01 / 11.03 / 11.00 s**, `sys` 19.2–19.3 s over 13.6 s wall (~1.4 cores) — identical to the `std.sys.Fs` path (13.68/13.69/13.70 s). Bytes vs `du -sk`: uv 16,282,252 = 16,282,252; sccache 10,420,424 = 10,420,424; pnpm 6,878,064 = 6,878,064; `~/.zcode` 10,195,264 = 10,195,264; `~/.cache` 43,109,952 items + 480 direct files = 43,110,432 = `du`; 2,124 hard-link dups / 1,193,287,680 bytes skipped; 79 named errors.
- `WALK_CONCURRENCY` 16 (Fs path, M2b) and 24 (shim path, M2c): 13.5–14.7 s — no change. Separate processes do scale: 8 `walkbin` processes on 8 disjoint roots = 35 s of serial walk → **10 s** wall (3.5x), 4 processes 25 s → 10 s, straggler = the single `~/.cache/uv` root (10.2 s under contention).
- Outcome: shim **reverted** (`git checkout` of `bulk.blood`, `disk.blood`, both `package.blood`; `shim.c` removed) — not strictly better, adds a C build unit and a new manifest surface. Recorded in KI-12 (with KI-6 pointing at it). The limit is per-process APFS metadata throughput, not the Fs service, the open path, or the worker count.
- Decision left to Planner: process-pool walker (N child processes of a worker entry point — separate-process scaling is 3.5x) vs accept ~12–14 s on this host plus cached rescans. Host variance: the same walker binary was 2.08 s for `~/.cache` (475k files) in the isolated spike and 6.1 s in M2c.

**M2d process-pool walker + directory-task split — 2026-12-22 — base `23a81ec`; plan stays `status: active`.**

- Code: `packages/curfew.cli/main.blood` hidden worker verb `curfew __walk d:<path>|s:<path> ...` (read-only, never spawns; one `WalkMsg` JSON line per task; bad spec → exit 1; other verbs unchanged). New `packages/curfew.scan/pool.blood`: `WalkTask`, `expand_tasks` (depth-bounded expansion: a shallow task counts a directory's direct files, children become tasks; deep leaf at `subdirs < 2` or depth 0; 4,657 tasks from 716 roots), `peek_weight` (2-level weight proxy), `assign_workers` (weight classes cycle across workers), `walk_pooled` (8 children via `run_tool`), `self_exe` (`std.os.argv0_bytes()` — `Env.arg(i)` is 0-based over user args, not argv[0]). `bulk.blood`: `BulkOut` gains `errs: Vec<str>` + `ml: Vec<WalkLink>` (multi-link inodes counted, first occurrence), `WalkMsg`/`to_msg`, `walk_root(root, shallow)`. `disk.blood`: `measure_roots` expands roots into tasks, optionally runs the pool, walks unanswered tasks in-process at `WALK_CONCURRENCY`, sums bytes per root key, dedupes cross-task hardlinks by `key|fileid`, keeps the `du` fallback for failed roots; `USE_POOL: bool = false`.
- Measured (this host, 3 runs, load ~2.9): **11.93 / 12.01 / 11.96 s** total, disk walk **9.49 / 9.50 / 9.44 s** (was 13.57–13.70 s / 11.0 s in M2b). Process pool with the same tasks: **16.0–16.4 s** (disk 13.4–13.8 s), child ms 2.9..13.2 → one child carries a heavy deep task (app bundle / big cache subtree), so `USE_POOL` stays `false`. Two bugs found on the way: `Vec<u64>` element `+=` does not write back (index read is a view) — that sent all 4,657 tasks to worker 0 (55 s); `self_exe()` via `Env.arg(0)` returned the verb, not argv[0].
- Verification: `blood check` ok; `blood test` **39/39** (2 new: `walk task assignment spreads heavy tasks across workers`, `WalkMsg round-trips through the worker wire format`); `blood test -k property --seeds 0:64` 4/4; `blood build curfew.main -o build/curfew` ok; `--fixtures fixtures | cmp - fixtures/scan.golden.json` → identical; bytes vs `du -sk` exact: uv 16,282,252 · sccache 10,420,424 · pnpm 6,878,064 · `~/.zcode` 10,195,264 · `~/.cache` 43,121,088 items + 480 direct files = 43,121,568 = `du`; 2,124 hard-link dups / 1,193,287,680 bytes skipped; 79 named errors. Pool path verified byte-exact too before it was switched off (`walk pool: 8 child process(es) (0 nonzero), 4657/4657 task(s) pooled`).
- Outcome: 11.9 s ≠ <10 s gate; improved 13.6 → 11.9 s by load-balancing tasks, but the pool does not win because static weights can't see a 50k-file app bundle. KI-6/KI-12 stay open; next options are cost-aware weights (or dynamic work pulling across workers), or accepting ~12 s + cached rescans. No roots dropped; no model/contract/mockup change; no mutations/UI/network/root.

**M2e cost-aware split + dynamic-pull pool — 2026-12-22 — attempted, pool still slower, code reverted to M2d (`594189b`); plan stays `status: active`.**

- Tried, in order: (1) deeper expansion — expand one-child chains (`Foo.app/Contents`) down to `subdirs == 0`, depth 6, cap 12,000 → 13,888 tasks from 716 roots (expansion cost measured: `expand_ms` 1.72–1.74 s); (2) dynamic work pulling — 64 round-robin chunks pulled by 8 workers via `for_n_bounded(64, 8)` (a slow chunk delays one worker, not the round); `assign_workers` reduced to `i % chunks`; pool phase, per-child ms, sum of child ms, `expand_ms` instrumented in the `walk pool:` note. (Weights/`peek_weight` dropped: chunk pull makes them moot at this granularity.)
- Measured (load ~2.7): **pool 18.10 s** total, disk **15.37 s** (`walk pool: 64 chunk(s) in 13622 ms (sum 50457 ms, per-child 62..10853 ms, 0 nonzero), 13888/13888 task(s) pooled`, expand 1.74 s); **in-process with the same 13,888 tasks 13.03–13.27 s**; **M2d in-process (4,657 tasks) 11.9–12.4 s** — best; reverted config re-verified 12.32 / 12.43 / 13.74 s (load 2.7), disk 9.7–10.9 s.
- Why the pool cannot win here: the children's wall times sum to 50.5 s for the 2M files the in-process walk handles in ~20 s of CPU (≈25 µs vs ≈10 µs per file) — concurrent metadata calls inflate per-call latency, so effective concurrency stays ~3.5–3.7 and extra processes buy no throughput, only expansion + spawn + 4.2 MB JSON parse overhead. Deeper splitting also costs 1.7 s of `list` work in the parent (in-process 4,657 tasks: no measurable expansion cost).
- Reverted: `git checkout 594189b -- packages/curfew.scan/{pool,disk,bulk}.blood` (pool stays off, `USE_POOL: bool = false`, 64→8-worker chunk code removed; server-side worker verb and pool module from M2d kept). Verified after revert: `blood check` ok · `blood test` 39/39 · property 4/4 · golden identical · bytes vs `du -sk` exact (uv 16,282,252 · sccache 10,420,424 · pnpm 6,878,064 · `~/.zcode` 10,195,264 · `~/.cache` 43,124,044 + 480 = 43,124,524 = `du`) · 2,124 hard-link dups · 79 errors · items 1341.
- Remaining options for <10 s (for Planner): fingerprint/cached rescans (skip re-walking unchanged roots; the walk is 9.7–10.9 s of the 12.3 s) — the only lever that does not cut correctness; or make the C1 gate host-conditional (isolated spike: 2.08 s for 475k files ⇒ ~4 s full walk). More parallelism is exhausted: threads 1.8–2.4 effective, processes 3.5–3.7 effective with worse latency, on a host whose APFS metadata throughput saturates at ~2–3.5 cores.




**M2f rescan cache + parallel tool batches — 2026-12-22 — base `de1b0d0`; plan stays `status: active`.**

- **Parallel tool batches** (`std.sys.run_argvs`): the non-disk collectors were serial spawns. Batched: launchd `plutil` metadata (220 labels: 406 → 64 ms), app `Contents/Info.plist` `plutil` (109 bundles: 328 → 62 ms), `mdls` date batches (3 batches in one round), `git worktree list` + worktree `log`/`status` (worktrees 418 → 51 ms), artifact `git log`/`status` (roots 554 → 141–215 ms). Added a `phases:` note with per-phase ms (launchd, ps, lsof-ports, lsof-files, join, sessions, worktrees, apps, roots, disk) and a `timings:` line. `bulk.blood` attribute request trimmed to what is read (`NAME|OBJTYPE|FILEID|ERROR` + `LINKCOUNT|ALLOCSIZE`; no timing change, bytes identical).
- **Rescan cache** (`packages/curfew.scan/cache.blood`): `~/Library/Application Support/Curfew/scan-cache.json` (the model's `curfew-store` protected path), versioned, host-bound, TTL 120 s, written atomically after a complete scan, ignored on version/host/clock mismatch or `--fixtures`. Entries: root key, path, KiB, ok, root mtime, walk `errs`, `dup_files`, `dup_bytes`. `measure_roots(roots, cached)` reuses an entry when the root's **own mtime** and key match (skips expansion + walk), re-emits cached errors/dup notes, and rebuilds entries for the next scan. New `--fresh` flag forces a full walk. Used 672 of 673 roots on a warm run.
- **Measured** (this host, load ~2.6–2.9): cold full scans **10.12 / 10.45 / 10.46 / 10.48 / 10.49 / 10.52 / 10.50 / 10.60 s** (disk walk 9.22–9.36 s; one `--fresh` run 9.62 s, disk 8.37 s) — was 11.9–12.4 s (M2d) and 13.6 s (M2b); **rescan 0.77 / 0.79 / 1.16 / 1.17 / 1.21 s** (disk 2–4 ms) — spec §8 asks `< 10 s` full and `< 2 s` rescan. Non-disk cost is now ~0.5 s; the walk (8.4–9.4 s) is the wall and is host-FFS-throughput bound (parallelism exhausted, KI-12).
- **Verification**: `blood check` ok; `blood test` **41/41** (2 new cache tests: `rescan cache: an entry matches only the same path and mtime`, `rescan cache: ScanCache round-trips through JSON with errors and dup counts`); property 4/4; build ok; `--fixtures fixtures | cmp - fixtures/scan.golden.json` → identical; bytes vs `du -sk` on the cold scan exact (uv 16,282,252 · sccache 10,420,424 · pnpm 6,878,064 · `~/.zcode` 10,195,264 · `~/.cache` 43,139,012 + 480 direct root files = 43,139,492 = `du`); 2,123 hard-link dups / 1,193,287,680 bytes skipped; 71 unreadable paths named (KI-7, TCC count varies); warm rescan reports the same 71 errors and the same items (1,340) as the cold scan.
- **Files**: new `packages/curfew.scan/cache.blood`; changed `packages/curfew.scan/{disk,scan,collect,launchd,apps,bulk}.blood`, `packages/curfew.cli/main.blood` (`--fresh`), `tests/collector_tests.blood`, `docs/known-issues.md` (KI-6 updated, KI-13 new). Commit `38d5031`. No model/contract/mockup change; no mutation verbs; no roots dropped; no network/root.
- **Verdict on C1**: full scan is now 9.6–10.6 s on this host (borderline at the 10 s gate, host-dependent), rescan 0.8–1.2 s. Side effect recorded as KI-13: scan writes one ~100 KB cache file in the Curfew store; cache freshness is root-mtime shallow inside the 120 s TTL.

**M2g overlap the facts-root walk with the process collectors — 2026-12-22 — base `5d3ffcb`; plan stays `status: active`.**

- Structure (`packages/curfew.scan/scan.blood`): `collect()` builds the facts roots first (`disk_roots`: cache children, temp entries, project artifacts — known without any process fact) and runs `let (m1, cc) = all { measure_roots(fact_measure, cached.clone()), { collect_facts(...); measure_roots(rest, cached.clone()) } }`. The new `collect_facts` (FactsOut struct) holds launchd/ps/lsof/ports/enrich/fill_launchd/ancestors/sessions/worktrees/apps and then walks the roots those collectors discovered (app bundles, residue dirs, session stores, worktrees) — so the ~0.6 s of process-side collectors is hidden behind the first walk instead of preceding it. A discovered root whose path equals a facts root path (8 of them: app residue dirs that are cache roots) is aliased to the facts measurement rather than walked twice; `merge_measures` (new, `disk.blood`) concatenates lists and sums counters; `phases:` note now reports roots ms, collectors ms, walk window ms (facts N + discovered M roots, K aliased), post ms.
- Fork constraint found and fixed: a forked arm may not reach non-shareable extern services (`std.sys.Env` → `EnvSys`); `pool.blood::self_exe` switched from `argv0_bytes()+cwd` to `std.sys.Process.self_path()` (shareable `ProcSys`) — cleaner call and it removed `Env`/`FsSys` from `measure_roots`' needs. A first draft also shipped `-sTCP=LISTEN` instead of `-sTCP:LISTEN`; the incomplete-scan path caught it (exit 1, `incomplete reason: ports: /usr/sbin/lsof ... failed`, ports=0, items 1302) before any commit — fail-closed behaved as designed.
- Measured (cold = cache file removed; warm = rescan): **9.72 / 9.76 / 9.81 s** (`total 9714 / 9759 / 9811 ms`, walk window 9,194 / 9,228 / 9,284 ms; facts 527 + discovered 146 roots, 8 aliased, post 309–312 ms); `--fresh` **9.62 s**; rescan **1.17 s** (672/673 roots reused); earlier samples 9.55 / 10.37 / 10.67 s under load 3–4. Interleaved A/B against M2f on the same host: **M2f 10.47 / 10.98 / 11.17 s vs overlap 9.77 / 10.23 / 10.33 s** (≈0.7 s gain, every pair).
- Verification: `blood check` ok; `blood test` **41/41**; property 4/4; build ok; `--fixtures | cmp golden` identical; exit codes 1/4/5; bytes vs `du -sk` exact (uv 16,282,252 · sccache 10,420,424 · pnpm 6,878,064 · `~/.zcode` 10,195,264 · `~/.cache` 43,146,516 + 480 direct root files = 43,146,996 = `du`); 2,123 hard-link dups; 71 unreadable paths named; ports 37; items 1338–1349 (process count varies); no incomplete scans after the typo fix.
- Files: `packages/curfew.scan/{scan,disk,pool}.blood`. Commit `00ca9af`. KI-6 updated. No model/contract/mockup change; no roots dropped; no mutation verbs; no network/root.
- C1 status: cold full scan **9.6–9.8 s quiet / 9.5–10.7 s under load** — at the gate; rescan 0.7–1.2 s (spec < 2 s). The walk (8.8–9.4 s) is the remaining wall and is host metadata-throughput bound.

**M3 UI (`pkg/ui` app) — 2026-12-22 — base `5abeeba`; commit `43f6854` (shell + 7 views, read-only) + follow-up fixes; plan stays `status: active` (M4/M5 pending).**

### 1. What shipped

New package `packages/curfew.app` (`entry: curfew.app.main`, deps: `curfew.model`, `curfew.scan`, `ui`, `ui.app`, `ui.tokens`; ffi `getattrlistbulk`, `chdir`), added to `workspace.blood`; root `package.lock` locks the `ui` packages from the offline store cache (`spike/package.lock` entries). No model rule, contract, fixture, golden or mockup file changed.

- `tokens.blood` — `Pal` night + paper built from `docs/plans/mockups/2026-12-22-curfew-rewrite/tokens.css` (graphite/cobalt, sage/amber/rust/slate, diagram; no brown); `fmt_bytes`, `fmt_age`, `fmt_hm`, `fmt_day`, `fmt_last_used` (null → "Never"), `ellip`, `pretty` (`/Users/<name>` → `~`), `wrap_lines`, `plural`, `base_name`.
- `prep.blood` — read-only aggregation only (no re-derived verdicts): four atlas buckets (`cache`, `libcache`, `package`, `artifacts`) over non-Keep disk/worktree/session items + temp aggregate; disk/review/clear byte sums; clear-now id list; per-bucket child notes; process/port/session/app index + filter helpers; session→process matching by root pid, direct children and cwd under store path; port number/address/owner labels; app residue/total/last-used helpers.
- `widgets.blood` — hairline/edge primitives, chips (semantic dot + word), primary/outline buttons (disabled dims, no handler), flat checkbox, kv rows, canvas logo (crescent), canvas session tree (root ring, helper circles sized by RSS, trunk lines, rust ring when parent exited), `TileV` + squarified-style `treemap` (proportional columns, stacked tail, semantic top edge, accent selected border, click via `MsgKind` + index).
- `state.blood` — `ViewKind` (Overview, Processes, Ports, Disk, Sessions, Apps, Sweep), `Msg { kind, a, b }`, `State` (report, loaded/scanning, theme, selections, filters, checked ids, palette/uninstall flags, backoff ticks, window size), update; only flags scan requests — no mutation path exists.
- `draw.blood` — window shell: ⌘K palette, ⌘1–⌘6 views, ⌘7/⌘⏎ Sweep, ⌘R rescan, Esc closes overlays; rail (brand crescent, 7 nav items with live counts, witness-not-started block, host/uptime, last-scan ms); topbar (crumb incl. `Disk / <bucket>`, ⌘K, `◐ Paper`/`◑ Night`, `Rescan`/`Scanning…`); scanning state; rescan banner; incomplete-scan amber banner; non-complete errors note; palette overlay (7 destinations); uninstall preview overlay (bundle + residue + total, confirm disabled "Available in M4", note "Preview only — executing an uninstall arrives in M4").
- `views.blood` / `views2.blood` — Overview (state hero, 4-metric strip, Residue atlas treemap + legend + selected-bucket detail + `Open in Disk →`, Session trees up to 4 trees + `Open in Processes →`, Start-here list with temp aggregate + top residue rows); Processes (filter chips, session drill chip + `← All processes`, grouped tree table capped 120 rows, inspector with Why-it-exists chain (`? (original parent exited)` / `(unreadable, not gone)`), Source kind/name/details, launchd label, Logs, Warnings, File holders, Action / why-no-action, orphan note); Ports (filter chips, table, inspector with socket-job note, owner chain, warnings); Disk (treemap + drilldown into children, `← All residue`, list with checkboxes/rule/verdict, temp aggregate row, action bar, inspector with rule/rebuild cost/protected set/inside-bucket); Sessions (agent session rows, `Inspect tree` → filtered Processes, selected-session detail, witness ledger with witness-not-started + legacy 21 Nov incident); Apps (last used / Never, bundle/residue/total, state chips, `Quit first`, residue breakdown, `Uninstall…` preview only); Sweep (preview summary + Reclaim/Quarantine/Reap groups from checked items, `Available in M4` disabled confirm, empty journal panel).
- `main.blood` — `Runner.next` loop with `WindowSpec.Standard` 1280×880 (`min` 1024×720), `Shell.on_change` focus, `Shell.every` 3 s tick; scan via `curfew.scan.collect(false)` in `provide { PoolTasks, curfew.scan.Sys, FsSys }`; `chdir($HOME)` before scanning (KI-15); QA env overrides `CURFEW_THEME`, `CURFEW_VIEW`, `CURFEW_DRILL`, `CURFEW_SIZE` (no mutation verbs).

### 2. Verification commands (real output)

```text
$ ~/.blood/bin/blood check
ok: check

$ ~/.blood/bin/blood test
ok listed=0 picked=41 executed=14 passed=41 failed=0 skipped=0 refused=0 cached=27

$ ~/.blood/bin/blood build curfew.app.main -o build/curfew-ui
ok: built curfew.app.main -> build/curfew-ui
```

Headless UI tests were not added (`tests/` count stays 41) — see KI-18.

### 3. Launch and captures (honest state)

- Bundle for capture: `build/CurfewM3.app` (`dev.curfew.v2.m3`, ad-hoc signed; `build/` is gitignored). Launch `open -n build/CurfewM3.app` → `ps`: pid 2799, uid 501, `/Users/alejandrodelvillar/Projects/curfew/build/CurfewM3.app/Contents/MacOS/Curfew`. Window found by CGWindowList (`winall`): `id 6853 · owner "Curfew M3" · title "Curfew — residue" · 1280x880 · on-screen`. Window capture: `/usr/sbin/screencapture -x -o -l 6853` → 2560×1760 Retina PNG.
- **First capture (commit `43f6854`) loaded the Overview with real data** and was read by vision. The PNG at `~/.hermes/profiles/builder/cache/scratch/m3/night-overview.png` was later overwritten by failed-capture attempts (the loaded frame is not reproducible while KI-14 holds; only the vision reading is recorded). Real data read: rail `Processes 699 · Ports 37 · Disk 108.7 GB · Sessions 4 trees · Apps 107`, `Witness not started`, host line, `Last scan 04:20 · 0 ms`; topbar `⌘K Jump to …`, `◐ Paper`, `Rescan`; note "71 unreadable path(s) named in the scan. Totals are lower bounds."; hero "The house is still warm." with `4 session trees are live with 5 helpers recorded. 0 orphan candidate(s) … 0 B clear … 0 B cache … 9.9 GB needs a look`; stats Clear now 0 B / Regenerable 0 B / Needs review 9.9 GB / Orphan processes 0; Session trees Hermes (4 helpers · 718 MB), OpenCode (0 helpers · 44.4 MB), omp (1 helpers · 30.4 MB); Start here `~/.zcode` 9.7 GB, `~/.codex/sessions` 166.1 MB, `~/.claude/projects` 832 KB; footer "Measured Today 04:20 …".
- **Defects the vision read found (fixed in the follow-up commit):** atlas detail strip described `~/.cache · 0 B · Keep` while the only visible tile was `Project & worktrees 9.9 GB` (selected tile now defaults to the largest non-empty bucket when the chosen one has 0 B); "1 helpers" pluralization → `plural(n, "helper")`; Start-here rows repeated the path as title and sub (title = item name, sub = path); 4 live sessions but only 3 trees (now up to 4 with per-column char ellipsis); `last_scan_ms` never assigned (`0 ms` — now timed around each scan); uptime `20810d 4h` before the first scan (`booted_at 0` — only drawn from a loaded report).
- **0 B Clear now / 0 B Regenerable in that capture was a real rule interaction (KI-15):** the app launched by `open` had cwd `/`; `disk_protected_reason` treats `current-session-cwd` as an ancestor of every path. Reproduced with the CLI: `cd / && build/curfew scan` → `clear_now=0 regenerable=0 review=10614951936 keep=116005134336` with `603 "rule":"disk.protected:current-session-cwd"`. M3 mitigation in the app: `chdir($HOME)` via `curfew.app.AppSys` before scanning (compile-verified; end-to-end value not re-captured because of KI-14).
- **After ~22:27 the host filesystem wedged (KI-14):** every further scan hangs at 0% CPU with a walker thread blocked in `open(2)`; `find ~/Library/Caches -maxdepth 2` also times out (180 s), while `ls ~/.cache` works. The M2 CLI binary `build/curfew scan` hangs the same way, so this is not an app regression. A later capture shows only the scanning state (`~/.hermes/profiles/builder/cache/scratch/m3/night-overview.png`, 210,243 bytes, 2560×1760): rail zeros, `Scanning this Mac` card, `Scanning…` button — i.e. loaded-view, paper-theme, 1024×768 and other-view captures could not be produced.
- **`Runner.next` blocks in its event poll** (KI-16): the scanning-state capture sat in `__ulock_wait`; an AppleEvent activate timed out after 120 s. The 43f6854 flow only reached the scan because window-open events returned turns; not reliable. The follow-up keeps the flow one-scan-per-return; rescan/auto-refresh are unverified (KI-16).

### 4. Gaps and KIs

- **KI-14 (High):** host filesystem wedge in `~/Library/Caches` blocks scans and captures (walker in `open`; `find` hangs). Blocks loaded-view, paper, 1024×768 and other-view screenshots.
- **KI-15 (High):** `disk.protected:current-session-cwd` protects the whole disk when cwd is `/` (603 items, totals collapse); app mitigates with `chdir($HOME)`; rule-side fix needed in `curfew.model`.
- **KI-16 (Medium):** `ui.app.Runner.next` blocks in its poll; rescan/auto-refresh scheduling unverified.
- **KI-17 (Medium):** first loaded-view capture overwritten; loaded-view defects recorded from the vision read only (fixes listed above).
- **KI-18 (Low):** no nav/topbar icons; palette has no text filter; byte-budget truncation; Disk inspector lacks a "held open by" holder line; times are UTC; no headless UI tests; no `.app` packaging (M5); 1024×768 capture missing.
- No mutations/sweep/reap/uninstall execution; no M4/M5; no Jev/network; no root; no secrets; no contract/mockup/rule edits. Files: `packages/curfew.app/{package.blood,tokens.blood,prep.blood,widgets.blood,state.blood,draw.blood,views.blood,views2.blood,main.blood}`, `workspace.blood`, `package.lock`, screenshots under `~/.hermes/profiles/builder/cache/scratch/m3/`.
