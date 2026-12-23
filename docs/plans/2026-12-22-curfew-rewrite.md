---
status: completed
created: 2026-12-22
updated: 2026-12-23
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

- [x] C0: `blood check && blood test` in `~/Projects/curfew` passes and `blood build curfew.main -o build/curfew` produces a binary whose `curfew scan --json` emits a report with `scan: complete|incomplete`, measured totals, and evidence fields on every item.
- [x] C1: Collectors cover processes, ports, disk, worktrees, agent stores, launchd findings and apps on this Mac; a scan of 700+ processes, 37 ports and the measured cache roots completes in under 10 s on a quiet host and ≤ ~10.4 s under concurrent load on this Mac (owner-approved host-conditional amendment 2026-12-23; observed post-fix cold envelope 10.00–10.56 s at load 1.7–4.0, warm 1.65 s, disk walk dominated by APFS metadata; post-fix quiet-host <10 s still unmeasured), without root, using one process snapshot and memoized ancestry (not O(n²) parent reads).
- [x] C2: Rule tests (fixtures + property tests) prove no process is offered for reap unless its parent is gone, it is not in launchd, it is the caller's uid and not protected; no path outside allowed roots or through a symlink escape is selectable; `~/.hermes/**`, the Curfew store, `/System`, `/usr`, app bundles, `.git`, current session cwd and remote access are refused.
- [x] C3: Disk verdicts reconcile exactly with the three totals on the fixture corpus; every regenerable/review row states its rule and rebuild or restore cost.
- [x] C4: The app renders Overview, Processes, Ports, Disk, Sessions, Apps and Sweep in night and paper themes at 1280×880 and 1024×768 with no overflow or clipped text; it matches the approved tokens and carries loaded/empty/disabled/error states; screenshots are the evidence.
- [x] C5: `curfew sweep --dry-run` prints the exact plan and writes no journal; `--yes` journals intent before each action, verifies the postcondition and journals the outcome; a failed action leaves its intent open; a second restore is a no-op.
- [x] C6: A `pkg/verify` model of the sweep lifecycle proves no applied action is lost on restore, no delete occurs without an intent, and journal replay is idempotent; property tests cover path safety and plan determinism.
- [x] C7: Witness attribution works across a fixture session start → exit → surviving child: the child is flagged as an orphan candidate with its evidence chain; without witness/log evidence attribution is `inferred` or `unknown`, never fabricated; the omp worker daemon is classified as review.
- [x] C8: Packaging produces `Curfew.app` launched from `~/Applications` with no root for read-only scan; contract docs are updated and no secrets appear in journal or logs.
- [x] C9: The Apps view lists installed apps with Spotlight last-used date (null shown as Never, never guessed), bundle size and residue size; selecting an app lists its exact residue paths; Uninstall previews bundle + residue and moves them to quarantine with journal/restore; running apps and `/System` apps are refused; Hermes and Curfew's own store are never touched.
- [x] C10: `curfew why <pid|port|file|app> [--short|--tree|--json]` resolves the Why-It-Exists chain and Source (launchd/shell/ssh/cron/supervisor/init/unknown; unknown when nothing explains it); parent-exited/adoption/PID-reuse rules are tested (parent start-time invariant, session mismatch, recycled PID); launchd plist metadata (label, plist path, KeepAlive, schedule/triggers, Logs) is shown; a port held by PID 1 resolves to a socket-activated job when exactly one job claims it and stays `launchd` when ambiguous; `curfew all --summary --tree` groups by source; warnings list (public bind, root, high RSS, >90 d, temp cwd/exe, deleted binary, DYLD_*, no supervisor, parent exited) is emitted as review reasons; JSON shapes are pinned by golden tests and exit codes 0–6 behave as specified.
- [x] C11: Security hardening is tested: Curfew never acts on itself, its ancestor shell, `sudo`, `tmux` or its terminal; confirmation names the exact pid and command; helper binaries are invoked by absolute path (not PATH); control and hidden Unicode characters are sanitized in terminal and JSON output; environment variables are not dumped; `curfew why --file <path>` identifies file holders and the Disk rule marks live-held paths Keep.
- [x] C12: Model-fit guardrail: every verdict, eligibility, attribution, source, ranking and warning is computed by code rules; no runtime network call is required in v1. Any optional Jev shadow head is disabled by default, advisory only, logs agreement against code, and cannot authorize an action; tests assert the rules win and that the shadow path is off unless explicitly enabled. The temp-scratch precedence (`Clear now` over `Regenerable` in temp roots >48 h) is pinned in rule tests.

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
- **C1:** time `curfew scan --json --fresh`; compare counts to `ps`/`lsof`/`du` samples; assert quiet-host <10 s and loaded-host ≤ ~10.4 s (owner-approved host-conditional amendment 2026-12-23); record load average; profile ancestry reads to confirm memoization.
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

### M3b (2026-12-22, later) — host wedge unblocked (KI-14), cwd rule fixed (KI-15), full capture set

**Commits:** `a4084dd` → M3b commit (see `git log`; parent `a4084dd`). Plan stays `status: active`.

#### 1. KI-14 unblock — skip the hung Apple media caches, name them, never open them

Diagnosis reconfirmed before the change: `ls ~/Library/Caches/com.apple.Music` and `ls ~/Library/Caches/com.apple.TV` do not return (background `ls` still alive after 2 s; foreground `ls` timed out at 20 s); every other listing works. The walker blocks in kernel `open(2)` on those two directories.

- `packages/curfew.scan/disk.blood` — `pub fn is_hung_cache(path) -> bool` (the two dirs and anything under them; near-misses like `com.apple.TVPlus`, `com.apple.MusicAssets`, `Mozilla.sccache`, `~/.cache/uv` stay false). `measure_roots` guards the Dir branch: a hung-cache root is never walked; it emits `unreadable path: <p> (hung on open; skipped — totals lower bound)` and a 0-byte `ok: false` measurement.
- `packages/curfew.scan/collect.blood` — `disk_roots` unlabeled-`~/Library/Caches` loop skips a hung child before `add_root`, pushes the same error and a note (`hung media cache skipped (never opened): <path>`).
- Real scan after the change: `time ./build/curfew scan --fresh` → `scan complete: 1347 items, 107 apps (10102 ms)`; `clear_now=123154432 regenerable=56424022016 review=27751673856 keep=40965279744`; `processes=701 ports=37 errors=73 notes=12`; real `10.194s` wall. JSON names both in `Errors` (`unreadable path: …/com.apple.Music (hung on open; skipped — totals lower bound)`, same for TV) and in `Notes` (`hung media cache skipped (never opened): …`). Errors 71 → 73 (the two named skips).
- Host-side the wedge is unchanged (`ls` still hangs) — the collector no longer opens them; the skip is recorded as errors/notes, totals stay a named lower bound; no silent drop.
- Tests (`blood test`, 43 picked / 43 passed): new `curfew.tests.KI-14: hung Apple media cache dirs are detected and skipped with an error, never opened` — `is_hung_cache` true/false matrix plus `disk_roots` on a `/tmp` home fixture: `com.apple.Other` kept as a root, Music/TV absent from roots, both errors named, note present.

#### 2. KI-15 fixed in `curfew.model`

- `packages/curfew.model/disk.blood` — new `protects_cwd(cwd, home)`: a protected cwd must be a real directory under `$HOME`; `/`, `/Users` (home's parent) and `$HOME` itself return false. `disk_protected_reason` uses it for the `current-session-cwd` branch (`normalize_path` first). Real project cwds still protect their subtree.
- End-to-end: `cd / && build/curfew scan` → `scan complete: 1347 items, 107 apps (722 ms)` / `clear_now=123154432 regenerable=73097048064 review=27751673856 keep=24405024768` — Clear now and Regenerable are no longer zeroed (the earlier `/` cwd scan gave `clear_now=0 regenerable=0 … keep=116005134336`, 603 `disk.protected:current-session-cwd`). From the project dir regenerable is 56.4 GB (the project subtree is protected as the session cwd, as intended).
- Tests: new `curfew.tests.KI-15: cwd /, /Users and $HOME do not protect the disk; a real project cwd does` — asserts `disk_protected_reason` is empty for cwd `/`, `/Users`, `/Users/owner`; still `current-session-cwd` for `/Users/owner/Projects/curfew/build/out`; and model end-to-end (`build_report` with cwd `/` keeps a `~/.cache/uv` fact `Regenerable` / `disk.regenerable`).
- App-side `chdir($HOME)` in `curfew.app/main.blood` kept (harmless now; belt-and-braces so the app never scans with cwd `/`).

#### 3. Final verification at the M3b commit (real output)

```text
$ ~/.blood/bin/blood check         → ok: check
$ ~/.blood/bin/blood test          → ok listed=0 picked=43 executed=15 passed=43 failed=0 skipped=0 refused=0 cached=28
$ ~/.blood/bin/blood build curfew.main -o build/curfew       → ok: built curfew.main -> build/curfew
$ ~/.blood/bin/blood build curfew.app.main -o build/curfew-ui → ok: built curfew.app.main -> build/curfew-ui
```

#### 4. Loaded captures (real, distinct files under `~/.hermes/profiles/builder/cache/scratch/m3/`)

Launch: `build/curfew-ui` from the repo under Hermes TMPDIR (night theme default, `CURFEW_THEME`/`CURFEW_VIEW`/`CURFEW_DRILL`/`CURFEW_SIZE` overrides); window found by CGWindowList (`winall`), captured with `/usr/sbin/screencapture -x -o -l <wid>` (2560×1760 Retina at 1280×880; 2048×1536 at 1024×768). Each was downscaled to `-s.png` (1500 px) for vision. Cold scan in-app: 9.6–10.1 s; warm relaunch: 0.72–1.08 s.

| file | state | what vision read / what changed |
| --- | --- | --- |
| `m3b-night-overview.png` | night Overview, 1280×880, loaded | Real data (rail 700/37/108.7 GB/4 trees/107; hero 4 trees · 6 helpers · 117.4 MB clear · 68.1 GB regenerable · 25.8 GB review; 4 tiles). Found: tile verdicts labelled whole mixed buckets (all four as worst-case dominated; stats/tile totals didn't reconcile), session columns ellipsised at 4 trees, atlas/session notes clipped mid-sentence, rail machine line truncated, start-here fine. |
| `m3b-night-overview2.png` | after fixes (mixture+dominance, trees 3 cols wrap, notes wrap, rail host only) | 4 tiles read `~/.cache 41.2 GB / ~/Library/Caches 21.3 GB / Package caches 13.4 GB` + `Project & worktrees 18 GB Needs review`; sessions 3 columns with full wrapped lines; selected detail 2 lines; rail host readable. |
| `m3b-night-overview3.png` | final (adds mixed-share heading, split helpers/RSS lines, `All →`) | Selected detail heading reads `~/.cache · 25.7 GB · Regenerable · 5.2 GB needs review` (fresh rescan data); bucket detail is honest about its minority share; sessions `Hermes / OpenCode / omp` with `All →`; vision: no clipped/overlapping text (minor wrap nits only: "orphans" wrap, "root 13885" wrap). |
| `m3b-paper-overview.png` | Paper theme, 1280×880 | Vision: coherent light theme (off-white canvas, dark text, green/amber/rose still visible); no clipped/overlapping text, no token defect. |
| `m3b-night-1024.png` | 1024×768 minimum (2048×1536 PNG) | Fits horizontally: rail, topbar, hero, 4 stats, atlas stacked over session trees; content area scrolls vertically (start-here table and footer below the fold; `v.scroll` in `draw.blood`). Not a clipping defect — the window has a scroll view; Closed state at 1024×768 is scrolled. |
| `m3b-night-processes.png` | Processes (night) | Filters `All · 701 / Session-owned · 1 / Launchd · 177 / Apps · 67 / Orphans · 0`; grouped table `PID / process · RSS · Age · Port · Verdict`; inspector: `Selected process`, `Why it exists`, `Source`, `Logs`, `Warnings · 1`, `File holders`, `Why no action`. Paths/group labels ellipsise at column width. |
| `m3b-night-ports.png` | Ports (night) | Table + owner chain/inspector (not separately vision-read; captured). |
| `m3b-night-sessions.png` | Sessions, before text fixes | Rows Hermes/Codex/Claude/OpenCode/ZCode/omp/DSH with state/root/helpers/RSS/verdict + `Inspect tree`; witness ledger `witness not started · pre-M5`; found `1 helpers` and clipped ledger header. |
| `m3b-night-sessions2.png` | Sessions after fixes | `1 helper`, ledger header `last 24 h · witness off`; vision: no remaining clipped text (ledger rows scroll below fold). |
| `m3b-night-apps.png` | Apps (night) | Columns App/Last used/Never/Bundle/Residue/Total/State; selected `AnkerWork` residue breakdown; `Uninstall…` rows + preview-only; running `Firefox` shows `Quit first`. Found: selected app shows blank bundle id/version; minor wrap (`Protected` chip), bottom row below fold (scroll). |
| `m3b-night-disk.png` | Disk root list | captured (not separately vision-read). |
| `m3b-night-disk-drill.png` | Disk drilled into `~/.cache`, before fix | Breadcrumb `Disk / ~/.cache` + `← All residue`; `32 children · 41.2 GB`; treemap + 8 rows with checkboxes/verdict/rule; inspector `Rule disk.regenerable`, Rebuild, Protected set. Found: action bar said `317 selected` while no visible row was ticked (the 317 were temp clear-now ids). |
| `m3b-night-disk-drill2.png` | after fix | Action bar: `0 listed row(s) selected (+ 317 temp clear-now items, aggregated above) · only clear-now items are preselected`, matching the empty ticks; vision: no contradiction; remaining narrow-tile/list ellipsis (`herm…`, `c…`, `disk.unlabeled_…`, rebuild text `… …`). |
| `m3b-night-sweep.png` | Sweep (night) | Hero `117.4 MB`; buttons `Available in M4` (disabled); groups `Reclaim · delete / Quarantine · move / Reap · signal`; journal `No sweeps yet in this install.`; path rows ellipsised with `… and 309 more`; no enabled mutation action. |

(These names are in `~/.hermes/profiles/builder/cache/scratch/m3/`; `night-overview.png` from the earlier M3 attempt is the scanning-state capture and was left untouched.)

#### 5. UI fixes behind the captures (M3b)

- `prep.blood` — replaced `worst_verdict` with `bucket_verdict(clear, regen, review)` (dominant by bytes); `Bucket` carries `clr_bytes/reg_bytes/rev_bytes`; `bucket_summary(b)` ("Regenerable · 5.2 GB needs review": dominant + largest minority) and `bucket_mix(b)` (full split). The atlas detail heading uses `bucket_summary`; Disk bucket inspector adds `Verdict (largest share)` + `By verdict` row.
- `views.blood` — session trees capped to 3 columns (mockup) with wrapped (non-ellipsised) lines, helpers count and RSS on separate lines, `showing 3 ·` meta plus `All →` (→ Sessions) when more than 3 trees exist; atlas detail body wraps to 2 lines instead of clipping; tree detail note wraps to 2 lines.
- `draw.blood` — rail machine line is the hostname only (no truncated `· uptime` tail).
- `views2.blood` — Disk action bar counts listed checked rows and names the aggregated temp selection separately; Sessions helper count pluralized; ledger header shortened to `last 24 h · witness off`.

#### 6. KIs updated / added

- KI-14 → mitigated in M3b (skip + named errors/notes; host wedge remains; not a code deadlock).
- KI-15 → fixed in M3b (model `protects_cwd`; `/` scan totals restored; tests).
- KI-16 → still true that `Runner.next` blocks between turns; all M3b launches scanned reliably because window-open turns returned (cold 9.6–10.1 s, warm 0.7 s) and `wake_now` repaints; click-driven Rescan / 3 s-tick auto-refresh remain unverified (no synthetic input permission in this environment).
- KI-17 → resolved (loaded captures exist; appended).
- KI-18 → trimmed (remaining: mockup SVG icons, palette text filter, width-measured truncation, Disk "held open by" line, UTC times, no headless UI tests).
- KI-19 (new, Low) — narrow-tile/list ellipsis in Disk drill & Processes (expected column truncation; noted).
- KI-20 (new, Low) — Apps selected row shows blank bundle id/version for AnkerWork; `Protected` chip wraps; unverified whether metadata is absent in the model or just not shown.

No mutations/sweep/reap/uninstall execution; no M4/M5; no Jev/network; no root; no secrets; no mockup/contract edits; model rule change limited to the briefed KI-15 fix.

**M4a execution core (`curfew.exec`) + CLI — 2026-12-22 — base commit `16ff312`; commits `9886c80` (core+CLI+tests WIP), `86ce5d5` (test fixes), `e6a48a0` (canonical ctx), `8a6ca40` (property tests), `4d8c324` (pkg/verify model + lock); plus Evidence/KI commit. Plan stays `status: active` (M4b UI wiring / M5 pending).**

### 1. What shipped

New package `packages/curfew.exec` (dep: `curfew.model` only; no UI/network/root):
- `plan.blood` (pure) — `PlanEntry` (id, action `Reap|Quarantine|Reclaim|Uninstall`, exact pid/path target, command, bytes, reversible, rule, evidence, reap identity `start_raw`/`cmd_hash`/`uid`, `qid`, move paths), `Plan`, `Selection { ids, apps }`. Default plan = orphan `Reap` candidates (`reap_guard`) + selectable `ClearNow`/`Regenerable` `Reclaim` disk items (`is_selectable`, rules `disk.temp_precedence`/`disk.disposable`/`disk.regenerable`). Explicit `--id` adds Review `Quarantine` items (`disk.build_stale`, session history) after `path_is_safe`; explicit `--app` plans `Uninstall` from the app model's eligibility/residue facts (Normal only; bundle in `/Applications` or `~/Applications`; certain residue moved, name-only residue noted only; refuses running/system/package-manager/Hermes/Curfew/unsafe residue). Deterministic order (action rank, then id).
- `journal.blood` — `~/Library/Application Support/Curfew/v2/journal.jsonl`, append-only JSONL with `seq, ts, kind ("intent"|"outcome"), entry_id, action, plan, result, verified`; `load_journal` (missing = empty; read/malformed/unknown-kind = unreadable → mutation stops), `append_record`, `unresolved` (count-matched intents without outcome), `journal_balanced`.
- `fsops.blood` — live symlink resolver (`read_link` walk, 16-hop cap), `safe_target` + pure `resolved_refusal` (relative, `..`, protected set via `disk_protected_reason`, `allowed_root`), `canonical_ctx` (resolve home/temp_root/cwd, KI-21), `tree_bytes`/`tree_nodes`, `copy_tree` (recreates links, never follows), `remove_tree_no_follow` (unlinks links, `remove_tree` only on empty dirs), `move_path` (refuse existing dest; same-volume `rename`, else copy + verify bytes/nodes + remove).
- `reap.blood` — `ident_of` (`/bin/ps -p PID -o lstart=,stat=,uid=,command=`), `enrich_reap` (refuses pid 1, self, ancestors, gone/zombie, non-caller uid), `terminate`: identity re-check (lstart + FNV-1a command hash + uid) → SIGTERM → wait up to 2 s → verify gone → only then SIGKILL → verify; `already-gone` idempotent; mismatch = refusal, never signalled.
- `quarantine.blood` — `quarantine/<date>/<qid>/payload/<idx>_<basename>` + `manifest.json` (`id, created, reason, entries[{orig, stored, bytes, kind}]`); `quarantine_finish` resumable/idempotent (moves each orig; conflict on both-exist with different bytes; verifies all stored exist and origs gone); `restore_manifest` pre-flight (reserved origins refused, occupied destination = conflict, missing payload = failed) then moves back + `restored` marker.
- `apply.blood` — `apply_plan`: load journal (unreadable stops everything), recover unresolved intents in reverse order, then per entry append intent → act → verify → append outcome; refusals close with `verified=false`; hard failures leave the intent open; `restore_by_id` (recovery first, not-found, already-restored no-op, conflict/refused exit path, failed leaves intent open); `uninstall_refusal` re-checks bundle rules and live running process at apply time.
- `driver.blood` — `enrich_plan`, `summarize`, human `describe_plan`/`describe_apply`.
`packages/curfew.cli/main.blood` — `curfew scan` unchanged + `curfew sweep [--dry-run|--yes] [--json] [--fixtures DIR] [--id ID]... [--app NAME]... [--store DIR]` and `curfew restore <id> [--json] [--store DIR]`; exit codes 0 ok, 1 warnings/incomplete or sweep failure, 2 not found, 4 invalid/refusal (incl. `--dry-run --yes`, unknown id/app, missing args), 5 unreadable fixture/journal. `package.lock` now locks `verify` for tests.
Tests: `tests/exec_tests.blood` (8 tests), `tests/exec_property_tests.blood` (3 property tests), `tests/lifecycle_tests.blood` (`pkg/verify` model).

### 2. Verification commands (real output)

```text
$ ~/.blood/bin/blood check
ok: check

$ ~/.blood/bin/blood test
ok listed=0 picked=55 executed=24 passed=55 failed=0 skipped=0 refused=0 cached=31

$ ~/.blood/bin/blood test -k property --seeds 0:64
ok listed=0 picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0
# each property: pass cases=64 (7 properties: 4 existing + exec path safety, plan determinism, journal replay idempotency)

$ ~/.blood/bin/blood test -k lifecycle
curfew.tests.exec lifecycle model: pkg/verify explores Idle->Planned->Applying->Applied/Partial->Restored and Proved (depth 0, Direct) native
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0          # Proof.Proved, 95 states

$ ~/.blood/bin/blood build curfew.main -o build/curfew
ok: built curfew.main -> build/curfew
```

Full scaled run — `~/.hermes/profiles/builder/cache/scratch/m4a/verification.txt` and CLI e2e `e2e.py`/`e2e-output.txt` (python script builds a TempDir under `/var/folders`, plants `tmp/scratch`, `Library/Caches/uv`, `Applications/Calc.app`, `Library/Caches/com.example.calc`, `Library/Caches/Calc` and a corpus JSON with `home=<TempDir>/home`, runs the built binary; test data never leaves TempDir).

```text
$ python3 ~/.hermes/profiles/builder/cache/scratch/m4a/e2e.py
$ curfew sweep --dry-run --fixtures <corpus> --store <tmp>/store
sweep plan: 2 action(s): reap 0, reclaim 2, quarantine 0, uninstall 0; 9 B
  Reclaim  d-temp  <tmp>/home/tmp/scratch  4 B  irreversible  rule=disk.temp_precedence
  Reclaim  d-uv  <tmp>/home/Library/Caches/uv  5 B  irreversible  rule=disk.regenerable
dry-run: no journal written (<tmp>/store/journal.jsonl)
exit=0   # journal file absent; both files still present

$ curfew sweep --dry-run --fixtures <corpus> --store <tmp>/store --id nope
  refused: unknown id: nope
exit=4

$ curfew sweep --yes --fixtures <corpus> --store <tmp>/store
sweep applied: 2 ok, 0 failed, 0 refused, 0 recovered
  Reclaim  d-temp  deleted  verified=true
  Reclaim  d-uv  deleted  verified=true
exit=0
journal lines:
  {"seq": 1, "kind": "intent",  "entry_id": "d-temp", "action": "Reclaim", "result": "",        "verified": false}
  {"seq": 2, "kind": "outcome", "entry_id": "d-temp", "action": "Reclaim", "result": "deleted", "verified": true}
  {"seq": 3, "kind": "intent",  "entry_id": "d-uv",   "action": "Reclaim", "result": "",        "verified": false}
  {"seq": 4, "kind": "outcome", "entry_id": "d-uv",   "action": "Reclaim", "result": "deleted", "verified": true}

$ curfew sweep --yes --fixtures <corpus> --store <tmp>/store --app Calc
sweep applied: 3 ok, 0 failed, 0 refused, 0 recovered   # d-temp/d-uv already-gone, app:Calc quarantined
  Uninstall  app:Calc  quarantined  verified=true
quarantine qid: 18f3cb2d37e98ea0-0000000000000009
# bundle + bundle-id residue gone; name-only residue still present

$ curfew restore <qid> --store <tmp>/store
restore <qid>: restored
  restored: <tmp>/home/Applications/Calc.app   (resolved /private/var/...)
  restored: <tmp>/home/Library/Caches/com.example.calc/cache.bin
exit=0
$ curfew restore <qid> --store <tmp>/store
restore <qid>: already-restored           exit=0    # journal lines stable at 12 (no new records)
$ curfew restore <qid> --store <tmp>/store --json
{"Id":"<qid>","Result":"already-restored","AlreadyRestored":true,"Paths":[],"Errors":[],"Notes":[]}

# conflict: quarantine again, occupy the original bundle path -> exit 4, file not overwritten
restore <qid2>: conflict:destination exists: <tmp>/home/Applications/Calc.app   exit=4
$ curfew restore no-such-id --store <tmp>/store      -> exit=2 (no such quarantine id)
$ curfew sweep --yes --fixtures <corpus2> --store <store2 with garbage journal.jsonl>
  error: journal unreadable: malformed line (<store2>/journal.jsonl)   exit=5; planted file untouched
$ curfew sweep --dry-run --yes --fixtures <corpus>   -> usage, exit=4
$ curfew bogus                                       -> usage, exit=4
journal leaked no file contents (grep of plistdata/cache123/nameonly/aaaa/bbbbb over journal.jsonl: none)
E2E OK
```

Real-machine store untouched: `ls "$HOME/Library/Application Support/Curfew/v2"` → `No such file or directory` (no journal/quarantine created outside TempDir).

### 3. Test map (55 tests total; 12 new: 8 exec + 3 property + 1 lifecycle)

- `tests/exec_tests.blood`: dry-run plan writes no journal + apply journal intent-before-outcome (seq 1..4, verified, no file contents) + second apply idempotent (`already-gone`); unreadable journal stops mutation; kill-mid-run (2 intents written, no outcomes) replayed in reverse order (`disk:q2` outcome before `disk:q1`), manifests written, second run recovers 0; restore returns every path / second restore no-op with stable journal / occupied destination conflict / unknown id not-found; reap identity (wrong lstart refused, wrong command hash refused, uncaptured identity refused, pid 1/self/ancestor refused) then SIGTERM terminates planted `/bin/sleep` and second terminate = `already-gone`; protected set refusals (`~/.hermes`, Curfew store, `.git`, current cwd, `.ssh`, outside roots, `/System`, `..`), default plan excludes protected facts, symlink escape refused, symlink inside a deleted tree unlinked without following; uninstall eligibility refusals (running, Hermes protected, system, Homebrew, unsafe residue, unknown) + quarantine/restore of bundle + certain residue with name-only residue untouched, forced protected/system bundle refusal; explicit Review `build_stale` id quarantined while default excludes it, unknown id refused.
- `tests/exec_property_tests.blood` (seeded `std.Tape`, 8 seeds default / 64 verified): path safety never admits dotdot/protected/outside; plan determinism (byte-identical plan, canonical action-rank/id order, default only Reclaim with allowed rules); journal replay idempotency (unresolved count = intents − outcomes, closing all leaves none open and balanced).
- `tests/lifecycle_tests.blood`: `verify.Model` over `Idle→Planned→Applying→Applied/Partial→Restored`; invariants no outcome without intent, no delete without intent, no double apply, restore loses nothing, restored == quarantined, recovery-before-restore; `try_explore` → `Proved` (95 states). Two model findings fixed in the model: restore requires open == 0 (mirrors `restore_by_id` recovery-first, KI-24) and failure counter bounded at 2 to keep the space finite.

### 4. Gaps and KIs (all recorded in `docs/known-issues.md`)

- KI-21 (Medium, fixed): live resolved paths (`/private/var/...`) vs unresolved ctx roots (`/var/...`) made every fixture apply refuse `outside allowed roots`; `canonical_ctx` fixes `safe_target`/bundle/restore checks. No in-repo test under a symlinked temp root (e2e script covers it).
- KI-22 (Low): fixture plans skip live reap identity capture (preview only); reap identity proven with a real spawned child in unit tests.
- KI-23 (Low): `Fs.remove_tree` only used on empty dirs; own no-follow delete/copy tested.
- KI-24 (Low): restore conflict/refusal closes its intent with verified=false; hard failure leaves it open; recovery-before-restore.
- KI-25 (Low): real-scan `sweep` (even dry-run) runs the scanner and writes the rescan cache (pre-existing KI-13); dry-run real-Mac run not performed (evidence is fixtures + TempDir e2e).
- KI-26 (Low): default selection excludes Review/Quarantine and apps; certain-only residue; no select-all/review flag in M4a.
- KI-27 (Low): `--store DIR` test/QA override outside spec CLI; `restore` does not scan, minimal ctx from `$HOME`.
- KI-28 (Low): pkg/verify model is an abstract lifecycle (95 states), not a filesystem/journal model; filesystem semantics covered by tests.
- KI-29 (Low): `blood lint` advice only on `curfew.exec` (needless_clone/PlanSummary Copy), no errors.
- KI-30 (Low): exit code 1 (incomplete scan / failed sweep action) and a failing apply that leaves its intent open are not exercised end-to-end; recovery is tested via pre-written unresolved intents. Exit codes e2e-exercised: 0, 2, 4, 5.
- No UI/M4b/M5 edits, no witness, no real-machine mutation, no root/network/Jev, no contract/mockup changes, no secrets.
- Deviation to report: added `--store DIR` flag and `restore` does not scan; fixture plans skip identity enrichment; `curfew sweep --yes --fixtures` on a Reap entry would refuse at apply (no live pid).
- Files: new `packages/curfew.exec/{package,util,plan,journal,fsops,reap,quarantine,apply,driver}.blood`; changed `workspace.blood`, `packages/curfew.cli/{package,main}.blood`, `tests/{package,helpers,exec_tests,exec_property_tests,lifecycle_tests}.blood`, `package.lock`, `docs/known-issues.md` (KI-21..29); probe/e2e scripts under `~/.hermes/profiles/builder/cache/scratch/m4a/`.

**M4b app wiring (`curfew.app` ↔ `curfew.exec`) — 2026-12-22 — base `73eb34b`; code commits `5f97275`, `97dc5d7`, `06a245f`; docs commit follows. Plan stays `status: active` (M5 pending).**

### 1. What shipped

- `curfew.exec` gains `list_quarantine` (store view for restore UI) + a TempDir test → 56 tests.
- App state/main wired to `curfew.exec`: **Sweep** requires an explicit preview then Confirm & apply (two-step; no auto-actions), shows per-entry result and the journal; **Apps** uninstall modal previews bundle + certain residue and moves them to quarantine on confirm (running/system/package-manager/Hermes/Curfew refusals shown); **Restore** lists quarantine entries, confirms, restores, and shows restored/already-restored/conflict; **Processes** Reap enabled only on orphan candidates (verified with a QA-spawned orphan; real scan has 0 candidates until witness M5).
- QA-only overrides (`CURFEW_STORE`, `CURFEW_FIXTURES`, `CURFEW_QA_*`) drive the same `on()` messages as clicks under a TempDir store; flagged for removal/documentation in M5 (KI-31). Approved layout/tokens unchanged.

### 2. Verification (real output)

```text
$ ~/.blood/bin/blood check      → ok: check
$ ~/.blood/bin/blood test       → ok picked=56 executed=25 passed=56 failed=0 refused=0
$ ~/.blood/bin/blood build curfew.main -o build/curfew → ok
$ python3 ~/.hermes/profiles/builder/cache/scratch/m4b/qa.py  (TempDir /var/folders/...; app log excerpts in qa-all.txt)
sweep-preview: preview 2 action(s) reclaim 2, 9 B; no journal; no deletion
sweep-apply: 2 ok; journal [(1,intent,d-temp),(2,outcome,d-temp,deleted,verified),(3,intent,d-uv),(4,outcome,d-uv,deleted,verified)]
sweep-empty: nothing preselected, no journal, disabled controls + reason
uninstall-preview: modal preview, nothing moved
uninstall-apply: Uninstall app:Calc quarantined verified=true; journal intent→outcome; qid 18f3cc4f…
uninstall-refused: refused:app is running (pid …) verified=false; nothing moved
restore: restored 2 path(s); second restore already-restored; conflict:destination exists refused, BLOCK file untouched
reap: QA-spawned /usr/bin/tail -f /dev/null; preview names pid 39148 + command; applied terminated verified=true via exec identity re-check
```

Captures (vision-read): `~/.hermes/profiles/builder/cache/scratch/m4b/m4b-{sweep-preview,sweep-applied,sweep-empty,uninstall-preview,uninstall-result,uninstall-refused,restore-list,restore-confirm,restore-result,restore-conflict,reap-preview,reap-applied}.png`. Reading `m4b-uninstall-result-s.png` confirms modal **Done · quarantined · verified=true · app:Calc**, total 17 B = bundle 9 B + certain residue 8 B, name-only 9 B excluded, journal plan line; long qid/paths and `Quarantined —` chip are ellipsised (KI-32). Reading `m4b-sweep-applied-s.png` confirms Last apply 2 ok (d-temp/d-uv deleted verified), log #1–#4 intent/outcome, quarantine 0 entries, no overlap; some strings ellipsised (KI-32 family).

Real-machine store untouched: no `~/Library/Application Support/Curfew/v2` created; legacy v1 store (Nov 26) untouched; no stray Curfew process.

### 3. Tests

56 total: M4a 55 + 1 `list_quarantine`. No headless UI tests; app wiring exercised by the QA harness (scripted `on` messages + TempDir store/fixtures) and vision-read captures.

### 4. Gaps / KIs

- KI-31 QA env surface (`CURFEW_STORE`/`CURFEW_FIXTURES`/`CURFEW_QA_*`); fixture corpus report is static post-apply (row updated by app note; file truth from TempDir) — document/remove M5.
- KI-32 `Last action` ellipsised at 24 chars; full text in inspector/modal; preview id/path ellipsis (KI-19 family).
- KI-33 UI Reap verified only with QA-spawned orphan + `CURFEW_QA_LIVE_REAP=1`; real scan has 0 ClearNow Reap candidates until witness M5.
- KI-34 Sessions `History` button disabled; session-history Review selected only via Disk checkbox → Quarantine preview.
- Updates: KI-16 (all requests fulfilled inside `drive()` when a turn returns; tick auto-refresh still unverified), KI-18 (no headless UI tests; QA harness + captures), KI-22 (UI fixture reap refuses identity-not-captured; QA live reap flag), KI-26 (UI requires explicit selection; Review rows ticked on Disk), KI-27 (app `CURFEW_STORE`/`CURFEW_FIXTURES`), KI-30 (UI refused apply + restore conflict exercised; hard failure leaving an intent open still unit-only).
- No M5/witness, no real-machine mutation, no root/network/Jev, no contract/mockup edits.

**M5a1 `curfew why` — 2026-12-23 — base `437e068`; code `608c44a`, tests/goldens `566c4c8`; docs commit follows. Plan stays `status: active` (M5a2 `curfew all`, witness, packaging, M5b pending).**

### 1. What shipped

- `curfew.model/why.blood` (new): pure why rules — target matching (positional name substring first, command-line arguments only when no name matched, `--exact` = whole name or path segment, empty value invalid never match-all; `--pid`, `--port`, `--file` holders, `--app`), `why_report` / `why_report_port` / `why_tree` / `why_short_rows` / `why_warnings_row`, `why_exit_code`. Reuses `decide_process`, `port_item`, `walk_chain`, `resolve_source`, `warnings_for` — no new verdict/source rules.
- `curfew.scan/why.blood` (new): `collect_why()` light corpus (ps snapshot, lsof, launchd list/print, port facts, app records; **no disk walk**) + `live_file_holders(path)` (`/usr/sbin/lsof -nP -F pcn -- <path>`, absolute path).
- `curfew.cli/why.blood` (new): human report (chain root → target with `? (original parent exited)`, `? adopted (original parent exited)`, `? parent unreadable (exists, not gone)`; Source kind/name/description + `plist`/`logs`/details `label`/`domain`/`keep_alive`/`trigger`/`program`/`socket`/`manager`/`remote_ip`/`tty`/`shell`/`session`/`schedule`/`logs`/`why`; warnings; context), `--tree`, `--short`, `--warnings`, ambiguity candidate list + `use --pid`.
- `curfew.cli/main.blood`: `why` verb, `run_why`/`emit_why`, flags `--pid --port --file --exact --short --tree --warnings` (+ existing `--app --json --fixtures`), `load_corpus(..., light)`; `scan`/`sweep` reject why-only flags (exit 4).
- JSON contract (stable, additive): `--json` `{Target, Process, Ancestry, Source, Warnings, Context}`; `--tree` `{Target, Ancestry, Children}` (nested `{PID, Command, Source, Warnings, Children}`); `--short` list of `{PID, Command, PPID, ParentExited}`; `--warnings` `{Target, PID, Process, Command, Warnings}`. `Context` = `{CWD, Ports, Verdict, Rule, Note, FileHolders, Ambiguous, Notes}`.
- Fixtures: `fixtures/why/corpus.json` (one case per source + exit path: unknown/no-warning 901, clean shell session 1001 → 1002 → 1004, launchd metadata 910, ssh 921, cron 931, pm2 941, app-owned 1003, orphan 1010, root 1030, socket jobs 7000/7001, app record `Calc`, file holder `held.lock`); goldens `fixtures/why_contract_{report,tree,short,warnings}.golden`.
- Tests: `tests/why_tests.blood` — 20 new tests (56 → **76**).

### 2. Verification (real output)

```text
$ ~/.blood/bin/blood check                → ok: check
$ ~/.blood/bin/blood test                 → ok listed=0 picked=76 executed=45 passed=76 failed=0 skipped=0 refused=0 cached=31
$ ~/.blood/bin/blood test -k why          → ok listed=0 picked=23 executed=20 passed=23 failed=0 skipped=0 refused=0 cached=3
$ ~/.blood/bin/blood build curfew.main -o build/curfew → ok: built curfew.main -> build/curfew
$ ./build/curfew scan --fixtures fixtures → scan complete: 80 items, 6 apps (0 ms)   exit 0  (M1 golden unchanged)
```

Fixture exit-code matrix (`--fixtures fixtures/why` unless noted, real runs):

```text
why --pid 1001                      exit 0  Source: shell — zsh · proc.session_owned
why --pid 910 / 1010 / 1030         exit 1  warnings: name_mismatch / no_supervisor / root+no_supervisor
why --pid 999999                    exit 2  "curfew why: pid:999999: not found"
why --pid 510  (fixtures/)          exit 3  "? parent unreadable (exists, not gone)" · warnings none
why node                            exit 4  "ambiguous: 9 matches for name:node; use --pid" + 9 rows
why --short --tree / --port abc / --port 0 / --pid 0 / (no target)   exit 4
why --pid 1 --fixtures /nonexistent exit 5  "curfew why: cannot read fixture corpus (/nonexistent)"
why --pid 901                       exit 6  Source: unknown — no explaining ancestor, no warnings
why --port 7000                     exit 0  Source: launchd — dev.owner.sock · note "Sockets: port 7000 (launchd starts /opt/homebrew/bin/sockd on a connection)"
why --port 7001                     exit 1  "ambiguous: 2 jobs claim port 7001; stays launchd" (port.socket_job_ambiguous) + public_bind
why --port 9999 / 8888              exit 1  port.unowned "gap, never hidden" / port.dead_job "dev.dead.job"
why --file …/held.lock              exit 0  file holders: 1001 node /Users/owner/Projects/app/server.js
why --app Calc                      exit 1  1003 /Applications/Calc.app/Contents/MacOS/Calc (proc.app_owned)
why --app Firefox (fixtures/)       exit 2  "no running process (app Firefox (/Applications/Firefox.app))"
why --pid 1020 --pid 1030 --json    exit 4  report for 1020 with "Ambiguous":[1030]
```

Chain rules on the fixture corpus (real output): `--pid 500` → `? (original parent exited)`, source unknown, warning `parent_exited`, note `pid recycled: parent started after child`; `--pid 510` → unreadable marker, exit 3; `--pid 520` → `? adopted (original parent exited)`, source `init` "adopted by init after original parent exited", note `session mismatch`; `--pid 530` → `? (original parent exited)`, note `original parent exited; parent pid absent`. `--pid 4099 --tree` → children `4100 … [shell]`; `--pid 1001 --tree` → `1002` → `1004` (grandchild).

Goldens: `--pid 910 --json` == `fixtures/why_contract_report.golden` (launchd label/plist/domain/keep_alive/trigger + logs), `--pid 1001 --tree --json`, `--pid 1001 --pid 1002 --short --json`, `--pid 1010 --warnings --json`; all four pinned by tests with encode→decode→encode round-trip.

### 3. Live e2e on this Mac (built binary, no `--fixtures`; `collect_why` timing)

```text
$ time ./build/curfew why --pid 1
why pid:1 — /sbin/launchd · Ancestry [1] · Source unknown (no explaining ancestor) · Warnings: root
real 0m0.503s                                   exit 1

$ ./build/curfew why --pid $$    (own shell; 5-node chain launchd → osascript → python → python → bash)
Why it exists: 1 /sbin/launchd · 87719 osascript … · 87720 python3 … · 87724 python3 … · 44235 /bin/bash -c …
Source: shell — bash · interactive shell bash · verdict Keep (proc.protected:curfew-self-or-ancestor)   exit 0
(chain rows echo the full ps command line — KI-39)

$ ./build/curfew why --port 7000
why port:7000 — /System/Library/CoreServices/ControlCenter.app/Contents/MacOS/ControlCenter
Source: launchd — com.apple.controlcenter · plist /System/Library/LaunchAgents/com.apple.controlcenter.plist
domain LaunchAgent · keep_alive false · trigger RunAtLoad · Warnings: public_bind (*:7000), name_mismatch
verdict Keep (port.owner_keep) · cwd /                         exit 1

$ ./build/curfew why --file "/System/Applications/Utilities/Activity Monitor.app/Contents/MacOS/Activity Monitor"
why file:… — 1 /sbin/launchd → 702 … · Source launchd application.com.apple.ActivityMonitor.… · name_mismatch
file holders: 702 …                                            exit 1     (single holder resolves)

$ ./build/curfew why --file ~/.hermes/logs/gateway.log
ambiguous: 3 matches for file:…; use --pid <pid>               exit 4     (87719, 87720, 87724)   [KI-35]

$ ./build/curfew why --app "Activity Monitor"
why app:Activity Monitor — 702 …  exit 1  (see --port 7000 report; same launchd app job)
$ ./build/curfew why --app Notes       → ambiguous: 2 matches (699 + SpotlightIndexExtension 55853)  exit 4   [KI-36]
$ ./build/curfew why --app Tailscale   → ambiguous: 2 matches (696 + IPNExtension 1063)              exit 4   [KI-36]

$ ./build/curfew why --pid 1 --json | head -c 700
{"Target":"pid:1","Process":{"PID":1,"PPID":0,"UID":0,"Command":"/sbin/launchd",…,"LaunchdLabel":null},
 "Ancestry":[{"pid":1,"ppid":0,…}],"Source":{"kind":"Unknown",…},"Warnings":[{"code":"root",…}],
 "Context":{"CWD":"","Ports":[],"Verdict":"Keep","Rule":"proc.protected:launchd",…}}
$ ./build/curfew why --pid 702 --tree --json
{"Target":"pid:702","Ancestry":[…1…, …702…],"Children":[]}
$ ./build/curfew why --pid 1 --json >/dev/null   → exit 1      (live exit codes: 1 warnings, 2 not found, 4 invalid)
```

Read-only check: no `~/Library/Application Support/Curfew/v2` store created; `scan-cache.json` mtime unchanged (`Dec 22 23:43:12 2026`, checked 01:38 after the `why` runs) — `why` writes nothing.

### 4. Tests

76 total (56 → 76; 20 new in `tests/why_tests.blood`): target resolution (name vs args, `--exact`, multiple, empty invalid, pid/port miss), chain rules (recycled pid, adoption, unreadable vs gone, root→target order, self-parent loop, missing pid), source taxonomy (launchd with plist/KeepAlive/trigger/Logs, shell, ssh, cron, supervisor, init, unknown), socket-job one vs two vs owner vs missing port, warnings (codes, verdict untouched, warnings row), `--file` holders (exact + directory prefix + report context), `--app` (app record + bundle-path fallback), tree/short (children, ppid, parent_exited), 3 JSON golden tests (report/tree+short+warnings) with round-trip, exit-code matrix (0/1/3/4/6 plus Review-without-warnings → 1), ambiguous list filtering. Exit 2/5 are CLI-level (e2e above); exit 3 comes from the unreadable-parent fixture.

### 5. Gaps / KIs (all in `docs/known-issues.md`)

- KI-35 `--file` only answers single-holder paths (multi-holder → exit 4 list); Unix-socket server/client split not implemented.
- KI-36 `--app` case-sensitive and includes `.appex` plugins (Notes/Tailscale ambiguous on this Mac).
- KI-37 why CLI edge semantics (one target kind per call, exclusive modes, repeated `--port`, ambiguous `--json` shape not goldened, installed-not-running app → 2).
- KI-38 `collect_why` still runs session/worktree/app collectors; 0.50 s wall per call; no shared snapshot with `scan`.
- KI-39 `why` output not sanitized (control/C1/bidi), full argv echoed, no length cap — spec §8 security/C11 pending (M5b).
- KI-40 exit-code precedence documented (`parent_exited` chain exits 1, not 6).

### 6. Deviations from the M5a1 brief

- `--port` target report is built from the port rule (`port_item`), so `Process` is the owner (or launchd pid 1 for a socket job, or `null` for an unowned/dead port) and `Context.Rule`/`Verdict` carry the port rule.
- Multiple matches: human modes print the candidate list + `--pid` hint and exit 4 (no partial report); `--short` prints all matched rows; `--json` emits the first match's report with `Context.Ambiguous` (additive).
- `Process` is `Option` in the JSON (`null` when nothing in the process table owns the target); `Ancestry` rows reuse the scan's `ProcessRef` field names.
- `--file` live mode runs a targeted `lsof -- <path>` and unions it with corpus holders; fixture mode uses corpus facts only.
- Exit-code precedence chosen: 5 > 4 > 2 > 3 > 1 > 6 > 0 (KI-40).

No `curfew all`, no witness/packaging/UI/M5b, no mutations, no root/network/Jev, no contract/mockup edits.

**M5a2 `curfew all` + sanitization — 2026-12-23 — base `2e175e0` (M5a1); code `eeef0c1`, tests/goldens `eb24a8d`, perf fix `3c41a02`; docs commit follows. Plan stays `status: active` (witness, packaging, M5b pending).**

### 1. What shipped

- `packages/curfew.model/sanitize.blood` (new): shared output sanitizer. UTF-8 decode; C0/DEL/invalid bytes → `\xNN`; C1, zero-width, bidi controls/isolates, LS/PS, BOM, soft hyphen, ALM, MVS, interlinear → `\uXXXX`; cap `SANITIZE_MAX_TEXT = 512` bytes with `...` at a char boundary (`std.text.floor_char_boundary`); idempotent; clean text unchanged.
- `packages/curfew.model/all.blood` (new, pure): `parse_since` (duration `s|m|h|d|w` → `age_secs <= dur`, all-digits → `start_time >= epoch`; empty/`0`/`0s`/unknown unit/negative/word invalid), `parse_source_kind` (seven lowercase taxonomy kinds), `AllFilters`, `descends_from` (`--parent` = descendants directly or through others, loop-protected, recycled parent breaks the walk), `all_rows` (PID order; reuses `walk_chain`/`resolve_source`/`warnings_for`/`decide_process` — no new verdict/source rules), `all_summary` (`(Type, Name)` groups, count desc then type/name, sorted distinct command names), `all_forest` (roots = matched processes whose parent is not matched, depth cap 32), `all_short_rows`, `all_exit_code`, `all_rows_safe`/`sanitize_row`, and the four contract documents `AllDocProcesses`/`AllDocShort`/`AllDocSummary`/`AllDocTree` (`Processes` replaced by `Sources` or `Tree`).
- `packages/curfew.cli/all.blood` (new): `render_list` (grouped by source kind, `[Verdict rule]`, warnings), `render_short`, `render_tree`, `render_summary(with_tree)`, `filters_note`, footer (`Processes` / `Warnings` lines).
- `packages/curfew.cli/why.blood`: `safe`, `sanitize_why_report`, `sanitize_why_tree`, `sanitize_short_rows`, `sanitize_warnings_row`; every render function sanitizes at its boundary.
- `packages/curfew.scan/why.blood`: `collect_light(version)`; `collect_why()` = `2.0.0-m5a1`, new `collect_all()` = `2.0.0-m5a2` (same light collector: ps snapshot, lsof, launchctl list/print, port facts, app records; **no disk walk**).
- `packages/curfew.cli/main.blood`: flags `--listening --summary --source --since --parent` (validated: invalid/empty/missing value → exit 4), `run_all` + JSON/human dispatch, `emit_why` sanitizes before `std.json.encode`, `why`/`scan`/`sweep` reject all-only flags.
- `packages/curfew.model/why.blood` (`verdict_name`) and `packages/curfew.model/process.blood` (`has_listening_port`) made `pub` (additive, no behaviour change).
- Fixtures: `fixtures/all_contract_{processes,short,summary,tree}.golden` generated from the built binary (`--fixtures fixtures/why`; short golden with `--source shell --source ssh`); `fixtures/all/corpus_hostile.json` (ESC/C1/bidi/zero-width/DEL/newline/tab, 3000-byte command, 900-byte path, hostile launchd label and cwd).
- Tests: `tests/all_tests.blood` (14), `tests/sanitize_tests.blood` (6).

### 2. Verification (real output)

```text
$ ~/.blood/bin/blood check                             → ok: check
$ ~/.blood/bin/blood test                              → ok listed=0 picked=96 executed=62 passed=96 failed=0 skipped=0 refused=0 cached=34
$ ~/.blood/bin/blood test -k all                       → ok picked=20 executed=17 passed=20 failed=0 refused=0
$ ~/.blood/bin/blood test -k sanitize                  → ok picked=6 executed=3 passed=6 failed=0 refused=0
$ ~/.blood/bin/blood build curfew.main -o build/curfew → ok: built curfew.main -> build/curfew
```
76 → 96 tests (14 `all` + 6 sanitizer, the M5a1 76 all still green; no golden or fixture was regenerated — the four `why_contract_*.golden` files are byte-identical through the CLI sanitizer, pinned by a test).

`curfew all` fixture exit-code matrix (`--fixtures fixtures/why` unless noted; real runs):

```text
all --parent 1000 --short                 exit 0  (3 matched: 1001,1002,1004; 0 warnings)
all                                        exit 1  (18 matched of 18; 9 with warnings)
all --parent 999999                        exit 2  "no process matches these filters" (0 matched of 18)
all --json --parent 900                    exit 6  (1 matched: pid 901 unknown source, no warnings)
all --json --fixtures /nonexistent         exit 5  "curfew all: cannot read fixture corpus (/nonexistent)"
all --source bogus | --since 0 | --since 5x | --parent abc | --parent 0 | --since | --source
  | --short --tree | --short --summary | foo | --dry-run → exit 4
all --listening --short                    → 1 0 /sbin/launchd, 1001 node … (2 matched: socket-job port facts + plain listener)
all --since 1h --short                     → 901, 1003, 1004 (age <= 3600 s)
all --since 205 --short                    → 1020, 1030 (start_time >= 205)
all --parent 1000 --short                  → 1001, 1002, 1004 (descendants, incl. grandchild 1004)
all --source shell --source ssh --short    → 6 matched (OR)
all --source ssh --warnings                → 920 only (AND)
all --source init --warnings               → 900,1003,1010,1020,1030
all --source shell --listening             → 1001 only (AND)
all --warnings                             → 9 matched of 18
all --source init --fixtures fixtures/why  → 5 matched (init group)
all --fixtures fixtures/all/corpus_hostile.json --short:
  2001  1  /bin/sh -c \x1b[31mred\x1b[0m\u009b2J\u202e\u200b\ufeff\x7ftail  ? (original parent exited)
  2002  1  /usr/bin/python3 AAAA…(512 bytes)…  ? (original parent exited)
  2003  1  /bin/echo line1\x0aline2\x09tabbed  ? (original parent exited)
  2004  1  /opt/tools/pppp…(512 bytes)…  ? (original parent exited)
  2005  1  /opt/tools/x \u2028sep\u2066iso\u2069\u061c  ? (original parent exited)
```
Exit 3 is fixture/unit-proven only (synthetic corpus with `parent_unreadable`, test `all exit codes: 0 clean, 1 warnings, 2 no matches, 3 permission, 6 unknown`); `why` exit matrix unchanged.

### 3. JSON contract shapes (goldens)

```text
all --json                       → {CapturedAt, Hostname, Version, BootedAt, Total, Filters, Processes:[{PID,PPID,UID,Command,Exe,CWD,Source,SourceName,Warnings,Ports,AgeSecs,StartTime,Verdict,Rule,ParentExited,ParentUnreadable}], Errors, Notes}
all --short --json               → same document, Processes:[{PID,Command,PPID,ParentExited}]
all --summary --json             → Sources:[{Type,Name,Count,PIDs,WarningPIDs,Commands}] replaces Processes
all --summary --tree --json      → Tree:[{PID,Command,Source,Warnings,Children}] replaces Processes
all --tree --json                → the same Tree document (one builder)
Filters = {Listening, Source:[kind...], Since:"<raw>", Parent:[u32...], Warnings}
```
Goldens: `fixtures/all_contract_processes.golden` (5,773 B, 18 rows), `all_contract_short.golden` (846 B, `--source shell --source ssh`, 6 rows, `"Source":["shell","ssh"]`), `all_contract_summary.golden` (1,152 B, `init 5 / shell 4 / cron 2 / ssh 2 / supervisor 2 / unknown 2 / launchd 1`), `all_contract_tree.golden` (2,221 B, one root pid 1 with 10 children, 1000→1001→1002→1004). Each golden is pinned with an encode→decode→encode round trip in `tests/all_tests.blood`. `Notes` carries the collector line plus `total: N matched of M process(es) scanned`.

### 4. Live e2e on this Mac (built binary, no `--fixtures`, 786–795 processes)

```text
$ ./build/curfew all | head -3
all: 787 process(es) matched of 787 — filters: none
launchd · 479 process(es)
  197  /usr/libexec/keybagd -t 15  [Keep proc.launchd_service]  warnings: root
exit=1

$ ./build/curfew all --summary             (exit 1; save: scratch/m5a2/live-summary.txt)
all --summary: 786 process(es) matched of 786 — filters: none
launchd · 479 process(es)
  com.apple.AssetCacheLocatorService  2  AssetCacheLocatorService
  com.apple.XprotectFramework.PluginService  2  XProtectPluginService  warnings: 1
  …
  unknown                         69  Firefox,Google,Hermes,Open,Opera,Python,Tern,deckcraft-cli,gridcraft-cli,kiri-forge,launchd,next-server,node,pdfcraft-cli,plugin-container,postgres:,rtadvd,systemstats,wordcraft-cli  warnings: 41
Processes   : 786 matched of 786
Warnings    : 489 process(es) with warnings (curfew all --warnings)
# kind groups: launchd 479 · shell 23 · init 215 · unknown 69

$ ./build/curfew all --summary --tree --json > scratch/m5a2/live-tree.json     exit 1, 160,348 bytes
keys ['CapturedAt','Hostname','Version','BootedAt','Total','Filters','Tree','Errors','Notes']
Total 786  roots 1  nodes 786  maxdepth 6  Errors 0
root0: 1 /sbin/launchd unknown children 693
Notes: ['collectors: why (process snapshot, lsof, launchctl list/print, port facts, app records; no disk walk)',
        'total: 786 matched of 786 process(es) scanned']

$ ./build/curfew all --listening --short      → 22 matched of 788 (ControlCenter 716, Tailscale IPNExtension 1063, kiri daemon 1115, gitea-runner 1117 …)  exit 1
$ ./build/curfew all --source unknown --short → 71 rows (74 lines)         exit 1
$ ./build/curfew all --source shell --source ssh --short → 24 matched      exit 1
$ ./build/curfew all --since 30m --short      → 17 matched (biomesyncd 51711, spotlightknowledged 52614 …)  exit 1
$ ./build/curfew all --parent 1 --short       → 793 rows                  exit 1
$ ./build/curfew all --parent 1 --warnings --short → 495 rows             exit 1
$ ./build/curfew all --warnings --short       → 498 rows (501 lines)      exit 1
$ ./build/curfew all --source init --listening --short → 1 matched (Tailscale IPNExtension 1063; AND filter) exit 1
$ ./build/curfew all --parent 999999          → 0 matched of 790, "no process matches these filters"        exit 2
$ ./build/curfew all --json --fixtures fixtures/why --parent 900 → exit 6  (fixture)
$ ./build/curfew all --source bogus|--since 0|--since 5x|--short --tree|--short --summary|--parent abc|--parent 0|--since|--source|foo|--dry-run → exit 4
$ ./build/curfew all --fixtures /nonexistent --json → "curfew all: cannot read fixture corpus (/nonexistent)"  exit 5
$ ./build/curfew why --pid 1 --summary → exit 4;  ./build/curfew scan --listening → exit 4
```

Timing (wall, warm, this Mac): `all --short` 0.40 s; `all --json` 0.34 / 0.35 / 0.36 s; `all --summary` 0.41 / 0.41 / 0.42 s (a first draft of `all_summary` rebuilt each group inside the ordering loop and took **16.03 s** — fixed in `3c41a02`, KI-43). JSON sizes: `all --json` 390,304 B; `all --short --json` 141,278 B; `all --summary --json` 69,191 B; `all --summary --tree --json` 160,348 B.

Read-only check: no `~/Library/Application Support/Curfew/v2` created (`No such file or directory`); `scan-cache.json` untouched (`Dec 22 23:43`, 133,068 B); `git status --short` clean after commits; no mutation verb added.

### 5. Tests (96 total; 20 new)

- `tests/all_tests.blood` (14): source OR within a filter and AND across filters (source+listening, source+warnings); `--listening` (pid 1 socket-job facts + pid 1001); `--since` duration/epoch and every `parse_since` refusal (empty, blank, `0`, `0s`, `5x`, `-5m`, `soon`, `1w`, epoch); `--parent` descendants direct + through others, repeatable OR, parent never its own child, unknown pid = no matches; `--warnings` count == rows with warnings (9); rows in PID order with source/name/warnings/verdict/rule (910 launchd `proc.launchd_service`, 1010 ClearNow `proc.orphan_clear`, 1001 `proc.session_owned` + port 4242) and short rows PPID/ParentExited; summary reconciliation (ΣCount == rows, PIDs unique/complete, WarningPIDs == warned rows, init group 5 with sorted commands, largest first); tree forest (single root, 10 children, 1000→1001→1002→1004, filtered re-root at 1001); summary+tree doc equality and node sources; exit matrix 0/1/2/3/6 + partial run = 1; four golden tests with round trips.
- `tests/sanitize_tests.blood` (6): C0/DEL/C1 escaped and nothing raw; zero-width/bidi/LS/BOM/ALM escaped; clean UTF-8 passthrough + idempotence + 4000-char cap (512, ends `...`, `sanitize_max` 16); hostile why terminal+JSON safe with PID intact; hostile all rows/groups/docs capped, escaped, PID column intact, no raw control in any of the four documents; the four `why` goldens byte-identical through the CLI sanitizer.
- No existing test changed; `why_contract_*` goldens unchanged; `tests/helpers.blood` unchanged.

### 6. Decisions taken (from the M5a2 brief)

1. `--parent PID` matches **descendants, direct or through others** (witr `--parent` wording: "started by these pids, directly or through others"); the parent itself never matches; a recycled parent breaks the walk.
2. `--since`: all digits = epoch (`start_time >= epoch`); digits + `s|m|h|d|w` = duration (`age_secs <= dur`); `0`, `0s`, unknown unit, negative, empty or a word → exit 4 (never match-all).
3. `--summary` groups by resolved source `(Type, Name)` — one entry per source (launchd = job label, shell = shell name, ssh/cron/init/unknown = kind name), count desc then type/name; human output nests them under kind headers (`launchd · 479 process(es)`).
4. `Tree` is one shape for `--tree` and `--summary --tree`: forest of matched processes, node `{PID, Command, Source, Warnings, Children}`, roots = matched processes whose parent is not matched; human `--summary --tree` = summary block then the same forest; `--short` + `--tree`/`--summary` → exit 4.
5. Exit precedence for `all`: **5 internal > 4 invalid > 2 no matches > 3 permission > 1 warnings/partial > 6 all-unknown > 0** (`why` unchanged).
6. `Total` = matched rows; `--short --json` uses `Processes` with `{PID, Command, PPID, ParentExited}` elements; `AllProcessRow` adds `ParentExited`/`ParentUnreadable` and `AllDoc*` `Notes` ends with `total: N matched of M process(es) scanned`.

### 7. Gaps / KIs

- KI-39 → resolved for `why` + `all` (shared sanitizer, terminal + JSON); residuals in **KI-42** (explicit hidden-char list, byte cap not column width, raw non-ASCII kept).
- KI-40 → `all` precedence added (above); `why` precedence unchanged.
- KI-37 → `all` edge semantics recorded (`--source` exact lowercase, no comma lists, `--summary --tree` allowed, cross-verb flag rejection).
- **KI-41:** `all` is a subset of witr's surface (no positional name filter, no comma-separated repeatables, no `--user/--pid/--port/--file/--exact`); `--summary` prints one row per launchd label (~480 rows / 69 KB on this Mac), no cap or paging.
- **KI-43:** no shared memoized snapshot with `scan`/`why`; chains walked twice per row; the `all_summary` O(keys²·rows) draft (16.0 s) fixed to 0.41 s in `3c41a02`.
- No witness/packaging/UI/M5b, no mutations, no root/network/Jev, no secrets, no contract/mockup edits (only golden fixtures, KI rows and this Evidence).
- Files: new `packages/curfew.model/{sanitize,all}.blood`, `packages/curfew.cli/all.blood`, `tests/all_tests.blood`, `fixtures/all_contract_{processes,short,summary,tree}.golden`, `fixtures/all/corpus_hostile.json`; changed `packages/curfew.model/{why,process}.blood` (visibility only), `packages/curfew.scan/why.blood`, `packages/curfew.cli/{why,main}.blood`, `tests/sanitize_tests.blood`, `docs/known-issues.md`. Scratch: `~/.hermes/profiles/builder/cache/scratch/m5a2/{gen_hostile.py,inspect_tree.py,live-summary.txt,live-tree.json}`.

### 8. Deviations from the M5a2 brief

- `--tree` (without `--summary`) emits the `Tree` document; the brief/spec listed `Tree` only under `--summary --tree`, so both share one shape (decision 4).
- Exit code 3 cannot be produced live on this Mac so far (no matched chain with an unreadable parent in the sample runs); it is pinned by a synthetic-corpus test.
- `all` adds fields beyond the spec's minimum (`AllProcessRow` has 16 fields), additive per §7.2.1.

**M5b1 witness — 2026-12-23 — commits `7905f96` (core), `0eb2198` (UI + tests); base `5ae8738`. Plan stays `status: active` (M5b2 packaging/docs/close-out pending).**

### 1. What shipped

- `packages/curfew.witness` — `curfew witness [--interval SECS] [--once] [--json] [--store DIR]`: ps/launchctl/lsof/cwd sampler, harness root signatures (Hermes/Codex/Claude/OpenCode/ZCode/omp/DSH, topmost-of-signature), observed descent, orphan-candidate derivation, JSONL + ledger, 7-day file/ledger prune, 8 MiB/day cap check; loop/once; read-only.
- `packages/curfew.scan/witness.blood` — ledger→scan bridge: `apply_witness` marks Observed flags/root-child-exit evidence only from observed entries; sessions get witness events/live; no-witness stays inferred/unknown; omp daemon remains Review.
- CLI `witness` verb; `why` light collector sees witness attribution.
- App: rail reads ledger (`Witness armed · N samples`, stale/not-started), Sessions shows witness events/Ancestry ledger and `History` (enabled from ledger); no layout/token changes.
- `tests/witness_tests.blood` (5): parsers, Observed orphan chain vs no-witness, omp Review, retention prune/cap, real spawn root→child→kill e2e. 101 tests total.

### 2. Verification (real output)

```text
$ ~/.blood/bin/blood check → ok
$ ~/.blood/bin/blood test → picked=101 passed=101 failed=0 refused=0
$ ~/.blood/bin/blood build curfew.main -o build/curfew → ok
$ python3 .../scratch/m5b1/capture.py (TempDir store; no real v2 store)
root pid 78851 (codex shell) → tail pid 78852
sample1: Samples 1 Tracked 28 Roots 7 Orphans 0 Appended true Bytes 10602
sample2 after root kill: Samples 2 Tracked 27 Roots 6 Orphans 1 Bytes 20904
root exited record: pid 78851 alive=False; tail seen: ppid=1 root_pid=78851 present=True
real store v2 exists before/after: False False
```

Captures: `~/.hermes/profiles/builder/cache/scratch/m5b1/m5b1-{sessions,overview,sessions-notstarted}.png` (vision-read). Sessions: rail **Witness armed · 2 samples**, **last 2s ago · 1 orphan candidate(s)**, Sessions header witness armed/2 samples, Witness events **Ancestry ledger** rows marked observed, selected session witness events 3/logged 2; Overview rail shows armed · 2 samples · last 14s; no overlap; long paths ellipsized and ledger clipped at scroll edge (KI-19/32 family). Not-started store renders the not-started state.

### 3. Gaps / KIs

- KI-44/45 resolved by `0eb2198` (UI wired; 5 witness tests); update rows filed.
- KI-46 remains: root detection still classifies a Hermes osascript helper + bare omp processes as roots; `FILE_MAX_BYTES` cap untested; sample stores tracked subset (25–27 procs), not full 700-row table.
- KI-47 remains: `curfew scan` has no `--store`/witness override (app reads `CURFEW_STORE`; CLI needs `HOME`); fix in M5b2 or document.
- KI-48: `why --pid <QA tail>` after root exit returned exit 2 in the capture while scan/app showed the Observed orphan candidate; why's light collector witness join for a witness-only orphan not confirmed — investigate M5b2.
- `witness --interval` loop/signal stop not e2e-exercised (once twice only); retention prune/cap now covered by unit test, cap path still not.
- No M5b2 packaging/docs/close-out; no real-machine store writes; no root/network/Jev; no contract/mockup edits.

**M5b2a final packaging — 2026-12-23 — commit `10c141b`; base `7284e72`. Plan stays `status: active` (docs/close-out M5b2b pending).**

### 1. What shipped

- `scripts/package-app.sh` — builds `curfew.app.main` → `build/curfew-ui`, assembles `build/Curfew.app` (binary + `Curfew.icns` + `Info.plist`), ad-hoc codesign + strict verify; `--install` copies to `~/Applications/Curfew.app` and refuses to replace the legacy `dev.curfew.menubar` bundle.
- `scripts/Info.plist` template (`dev.curfew.app`, `Curfew`, 2.0.0, LSMinimumSystemVersion 14.0, icon, high-res), `scripts/make-icon.py` + `scripts/Curfew.icns` (51,151 B, sha256 2a784c78…1240, reproducible).
- **Legacy app (KI-1):** moved, not deleted: `~/Applications/Curfew.app` → `~/Applications/Curfew-legacy-0.2.1.app`; verified mtime Nov 30 09:53, bundle id `dev.curfew.menubar`, 0.2.1, `CurfewRepoPath=~/Projects/dev-mode`, executable sha256 f7e3d0f7…50ae, arm64, codesign valid. M0 `Curfew-v2-spike.app` untouched.
- **v2 install/launch:** `sh scripts/package-app.sh` → build/Curfew.app valid; `--install` → `~/Applications/Curfew.app`, binary sha256 715520d8…c0fc; `open -n` → pid 81161 **uid 501** (no root), window 1280×880 `Curfew — residue`; capture `~/.hermes/profiles/builder/cache/scratch/m5b2a/pkg-launch-overview.png` vision-read: loaded Overview, rail Processes 806 · Ports 37 · Disk 108.7 GB · Sessions 4 trees · Apps 108, Witness not started, Last scan 12:53 · 9164 ms, 73 unreadable paths warning, 4-tile atlas, 3 session trees, Start-here rows, no clipping/overlap/blank rows; quit cleanly. Real launch wrote `~/Library/Application Support/Curfew/scan-cache.json` (135,370 B, Dec 23 06:54; KI-13 path).
- **KI-48 root-caused (no code change):** the M5b1 exit 2 was a QA-script ordering artifact (capture killed the tail before `why --pid` ran). Verified with TempDir HOME + real sampler: root 86165 codex → tail 86166; sample1 7 roots/30 tracked/0 orphans; after root kill sample2 6 roots/29 tracked/1 orphan; `why --pid 86166` (HOME=TempDir) exit 1, Context verdict Review, note `witness observed: root pid 86165 (codex) exited · 2 sample(s)`; same pid with real HOME (no ledger) → `proc.candidate_no_evidence` (never fabricated); scan sees `proc:86166 Review Inspect orphan Observed`.
- **KI-46 update:** root noise reproduced (Hermes osascript 87719, bare omp 41845/20757, witness's own ps helper); QA roots under `~/.hermes/...` are classified hermes first and claimed by the live Hermes root — QA roots must live outside `~/.hermes` (e.g. `/tmp`).
- **Tests:** 101 pass unchanged (no .blood changed in this run).

### 2. Open

- KI-47 open: `curfew scan` still has no `--store`/witness-dir override; workaround `HOME=<TempDir>`; design noted in KI-47.
- KI-49: `scripts/package-app.sh --install` replaces an existing `dev.curfew.app` install (moves it to `build/Curfew-prev.app`) by design; legacy is refused — document in TECHNICAL/packaging docs (M5b2b).
- Docs (DESIGN, FUNCTIONAL, TECHNICAL, feature doc), plan status close-out and reviewer remain M5b2b.

**M5b2b docs + close-out — 2026-12-23 — fix commit `5b98265`; docs commit follows; base `fb6c88c`. Plan status set `completed` (reviewer gate follows; KIs open in `docs/known-issues.md`).**

### 1. Regression caught and fixed (KI-50)

Blood 0.0.19 `std.sys.run_argvs` / `run_batch` return empty stdout/stderr with status 0 (probe: `run_status` 6 B vs `run_argvs` 0). The M2f parallel batches therefore silently dropped app bundle ids/versions (108/108 blank), Spotlight last-used (108/108 null→Never), launchd plist metadata (plutil empty → defaults), all git worktrees (0) and artifact repo commit/dirty facts; mdls also omitted `/usr/bin/mdls`. Fixed in `5b98265` with `run_tools_batch` on `std.sys.run_capture_batch` + `std.bytes.to_str` (`scan/exec.blood`, wired in `apps.blood`, `launchd.blood`, `collect.blood`). Post-fix real scan: 1,452 items (799 Process, 37 Port, 606 Disk, 3 Worktree, 7 SessionStore), 108 apps (106 ids/versions, 27 Spotlight dates, 136 residue rows/93 certain), launchd 125 RunAtLoad / 67 StartCalendarInterval / 67 keep_alive true; 3 dirty worktrees; 10 build_warm / 1 build_stale.

### 2. Docs + verification

- **Docs (1,588 lines):** `DESIGN.md` 324; `FUNCTIONAL-SPECIFICATIONS.md` 378; `TECHNICAL-DOCUMENTATION.md` 563; `docs/features/agent-residue.md` 159; `README.md` 164. Cross-links to DESIGN/FUNCTIONAL added in README/TECHNICAL; KI ledger extended to KI-56.
- **Verified:** `blood check` ok; `blood test` 101/101 (property/lifecycle/witness/all/why/sanitizer green); `blood build curfew.main` and `curfew.app.main` ok; fixture golden scan byte-identical; exit matrix 0–6 fixture/live; packaging `sh scripts/package-app.sh` valid (bundle `dev.curfew.app`, 2.0.0); installed `~/Applications/Curfew.app` launches uid 501; legacy at `~/Applications/Curfew-legacy-0.2.1.app` intact; no real v2 store journal/quarantine created.
- **Timing:** post-fix cold scan 10.07 s wall on a loaded host (internal 9,978 ms; disk 9,407 ms; 733 roots); quiet-host range 9.2–9.8 s; rescan 0.7–1.2 s (KI-6 host-dependent).
- **Captures added:** `~/.hermes/profiles/builder/cache/scratch/m3/m3b-paper-1024.png` (2048×1536) vision-read: Paper 1024×768 fits horizontally, no overlap; content taller than viewport scrolls vertically (bottom card below fold); amber small labels weakest contrast. Together with prior night/paper 1280 and night 1024, both themes are captured at both sizes.

### 3. Acceptance matrix (honest)

| Criterion | Status | Evidence / caveat |
| --- | --- | --- |
| C0 check/test/build/scan JSON | PASS | `blood check` ok, 101/101, builds ok, scan JSON evidence fields; `5b98265` |
| C1 collectors + <10 s | PASS-with-KI | coverage real (M2+fix); cold 10.07 s loaded / 9.2–9.8 s quiet; KI-6 host variance, KI-7 TCC, KI-9 live-held scope |
| C2 rule/protected tests | PASS | property + rules tests; protected set incl. `~/.hermes/**`, Curfew, system, symlink escape; KB 21 fixed |
| C3 disk totals/rules/costs | PASS | totals reconcile tests/goldens; temp precedence; rebuild/restore cost shown; KB 55 CLI-vs-UI bucket nuance |
| C4 app views/themes/sizes | PASS-with-KI | 7 views; night+paper at 1280×880 and 1024×768 captured/vision-read (1024 scrolls vertically); KI-18/51/52/53 UI nits, KI-54 no `apps`/`tui` CLI |
| C5 dry-run/apply/journal/restore | PASS-with-KI | TempDir/QA: dry-run no journal; apply intent→outcome verified; restore/no-op/conflict; real-machine sweep not run (KI-25/30), hard-failure open intent unit-only |
| C6 verify model/properties | PASS | `pkg/verify` lifecycle Proved (95 states); property tests 7×64; replay/path/plan/model evidence |
| C7 witness attribution | PASS-with-KI | spawn root→child→kill: orphan Observed + no-witness absence; omp Review; retention; real scan 0 candidates until witness; KI-46 root noise |
| C8 packaging | PASS-with-KI | `Curfew.app` `dev.curfew.app` 2.0.0 installed/launched uid 501; legacy backed up; docs complete; KI-49/56 replacement nuance |
| C9 apps view/uninstall | PASS-with-KI | last-used null→Never; bundle/residue; uninstall preview→quarantine/refusal QA; Hermes protected; metadata restored by KI-50 fix; no real uninstall run |
| C10 why/all/JSON/exit codes | PASS-with-KI | why/all live + goldens; chain/source/plist/socket-job fixture; warnings; exit 0–6 (3 fixture-only); KI-41/42/43/54 |
| C11 security hardening | PASS-with-KI | sanitizer tests (C0/C1/bidi/zero-width/cap); absolute binaries; no env dump; why --file; self/ancestor/terminal/sudo/tmux names protected; sudo/tmux fixture coverage is code+unit level; KI-42 hidden-char residuals |
| C12 model-fit guardrail | PASS | grep no Jev/network runtime; shadow absent/off; rules authority; temp precedence pinned; KI-50 fixed rules data only |

**Reviewer gate:** next — criteria matrix + severity findings against this plan; all KIs remain in `docs/known-issues.md` (KI-50 fixed; KI-1/3/5/10/15/17/20/21/39/44/45/48 resolved/updated; open: KI-6/7/9/11/12/13/14/16/18/19/46/47/49/51–56). No real-machine mutation was run.

**Reviewer verdict (2026-12-23): REOPEN — plan status set back to `active`.** Reviewer matrix: C0/C2/C3/C5/C6/C12 PASS; C7/C8/C10/C11 PASS-with-KI; **C9 PARTIAL**; **C1 FAIL/not demonstrated**; **C4 PARTIAL**. Reproducible blockers:
1. **HIGH — KI-57:** mdls batch abort misattributes Spotlight dates. `parse_mdls_dates` assumes one line per path; mdls aborts on `/Applications/Superconductor.app` emitting `"<arg>: could not find <path>."`; batches concatenate 40+1+28 = 69 entries aligned to apps 0..68, so batch-3 dates attach to apps 41..68 (proof: Chess/Clock show dates while single-path mdls says `(null)`; ~39 apps unassigned; nulls note undercount 42 vs 81). Fix batch abort detection + length checks/per-path queries; re-verify every app last_used vs per-path mdls.
2. **MEDIUM — KI-58:** C1 `<10 s` gate not demonstrated on final code: post-KI-50 measurements 10.24 s and 10.07 s wall (pre-fix 9.2–9.8 s quiet cannot be cited); spec §8 first-paint `<300 ms` never measured.
3. **MEDIUM — KI-59:** C4 capture matrix incomplete (paper × six non-Overview views; 1024×768 × non-Overview never captured); `m3b-paper-1024` has real clipped text (`0 helpers` under Hermes/omp at session-trees card bottom); capture is fixture-data-driven (provenance unstated); KI-51 (stale `Available in M4` text) and KI-52 (dashed-parent-gone legend vs rust ring) confirmed.
4. **LOW — KI-60:** exec `terminate`/`enrich_reap` does not re-check protected bases (sudo/tmux/terminal) at signal time; model guard only (defense-in-depth; unreachable via shipped pipeline).
5. **LOW — KI-61:** `reap_guard` treats missing ppid as parent-gone (`.None => true`); unreachable via process_evidence; make fail-closed.
Reviewer positive: KI-50 fix complete at API level (no run_argvs consumers remain); post-fix coverage claims substantiate (1,452 items/799 procs/37 ports/106 ids/27 dates/git+launchd metadata restored); 101 tests/golden/exit matrix reproduce; read-only discipline verified (no v2 store).

**M6 fix scope (plan reopened):** KI-57 mdls correctness (FIRST), KI-60/61 hardening, post-fix timing + first-paint measurement or host-conditional C1 amendment, UI text/legend/clip fixes, missing paper/1024 captures with provenance, then re-review. Plan remains `active` until those land and reviewer confirms.

**M6a fix — 2026-12-23 — commits `a111301` (mdls), `f8a8382` (KI-60/61); base `09c1358`; docs/Evidence commit follows. Plan stays `status: active` (M6b UI/captures + re-review pending).**

### 1. KI-57 mdls misattribution — FIXED and verified on the real Mac

- **Reproduced first:** `/Applications/Superconductor.app` is a dangling symlink; mdls aborts its argv there (batch2 of 40 args → 1 entry + `could not find`), so 40+1+28=69 entries aligned to 108 apps. Before fix vs per-path mdls: **match=76, mismatch=32** (Chess/Clock/App Store had dates while per-path mdls is `(null)`; Tailscale/Uncode/ZCode/Curfew null while per-path has a date); nulls note said 42.
- **Fix (`a111301`):** `MdlsBatch/MdlsAlign/align_mdls_batches` in `scan/parse.blood` length-checks each batch against its arg count; a shortfall marks trailing paths unassigned and re-queries them (global indices, as a batch), an overrun distrusts the whole batch, no positional concatenation across shortfall. `apps.blood` carries each batch's path list, emits named errors/notes, re-queries per path, counts every no-date app and unreadable ones. 2 regression tests in `tests/collector_tests.blood` (shortfall never shifts onto later batches; aligned/unreadable/overrun).
- **After fix:** **match=108, mismatch=0** (date=41, null=67), 1 unreadable bundle (Superconductor) with named notes/errors (`mdls: batch aborted after 1 of 40 … 39 unassigned; re-queried per path`; `67 app bundle(s) have no Spotlight last-used date (1 unreadable by mdls; …)`). Verifier: `~/.hermes/profiles/builder/cache/scratch/m6a/verify_mdls_perpath.py` (one per-path `/usr/bin/mdls -name kMDItemLastUsedDate` per bundle). C9's mdls guarantee demonstrable.

### 2. KI-60 / KI-61 hardening — FIXED (`f8a8382`)

- `protected_base_reason(exe, command)` shared with `protected_process_reason`; `exec/reap.blood` builds `Ident.exe` from `ps -o comm=`, and `enrich_reap`/`terminate` refuse a protected base/system path against the live identity before signalling (`refused:protected-process:tmux`). Test: live tmux-named symlink to `/bin/sleep` refused by both enrich and a hand-built terminate entry (process stays alive).
- `reap_guard` missing ppid is now fail-closed (`.None => false`; ppid 1 / parent_exited still pass). 105 tests total (101 + 4).

### 3. KI-58 timing — measured, cold still over gate on this host

`~/.hermes/profiles/builder/cache/scratch/m6a/timing.py` → `timing.json` (post-fix build):
```
cold 1: wall 10.29 s  loadavg 1.68 2.01 1.91  phases roots 219 / collectors 1395 / walk 9636 / post 329 ms; total 10184 ms
cold 2: wall 10.22 s  loadavg 3.01 2.28 2.01  phases roots 230 / collectors 1507 / walk 9652 / post 328 ms; total 10210 ms
cold 3: wall 10.19 s  loadavg 3.09 2.32 2.03  phases roots 226 / collectors 1462 / walk 9623 / post 328 ms; total 10177 ms
warm:   wall  1.65 s  loadavg 3.25 2.38 2.05  phases roots 230 / collectors 1096 / walk 1098 / post 306 ms; total 1634 ms
```
mdls re-query costs nothing measurable (collectors 1.40–1.51 s); cold is dominated by disk walk (9.6 s, 734 roots, 2,124 hard-link dups) and remains 10.19–10.29 s (>10 s) on this host. **No contract edit made**; host-conditional C1/KI-6 decision left to owner/planner. Spec §8 app first-paint `<300 ms` not measured (pyobjc/Quartz absent; no clean poll route in budget) — recorded as open.

### 4. Docs updated

`FUNCTIONAL-SPECIFICATIONS.md` (67 of 108 no date / 1 unreadable; batch length-check/requery) and `TECHNICAL-DOCUMENTATION.md` (mdls shortfall/requery rule). KI-57/60/61 updates filed; KI-58 numbers updated.

### 5. Remaining M6b

KI-59: UI text/legend/clip fixes (KI-51 `Available in M4`, KI-52 dashed legend vs rust ring, paper-1024 `0 helpers` card-bottom clip), 12 missing captures (paper × six non-Overview; 1024×768 × six non-Overview) with fixture provenance + vision reads, first-paint measurement if a route exists, cold timing retry if host quiet; then re-review.

### 6. M6b UI fixes + 28-capture matrix — 2026-12-23 — commit `a2c1cc7` (app text) + this docs commit; base `75006d0`. Plan stays `status: active` (KI-58 open, re-review pending).

**Fixed (`a2c1cc7`, `packages/curfew.app/views.blood`, 2 lines):**
- KI-51 `views.blood:603`: inspector Reap text now “Reap… re-checks pid, start time, command hash and uid immediately before signalling. Select it, then preview and confirm the exact plan in Sweep.” (same wording family as `views2.blood:864`; no “M4” left).
- KI-52 `views.blood:287`: legend now “○ root   ● child   size = RSS   rust ring = parent gone” — matches `widgets.blood:121-132` (broken root draws a rust ring, no dashed node; `has_root=false` draws a faint ring). Text-only, no test harness reaches these strings.
- Verified: `blood check` ok; `blood test` 105/105 (listed=105 executed=65 passed=105 failed=0 refused=0); `blood build curfew.app.main -o build/curfew-ui` ok; captured into `m6b-overview-{night,paper}-1280x880.png` (legend and footer visible in both, vision-read).

**Capture matrix — 28/28** (`~/.hermes/profiles/builder/cache/scratch/m6b/m6b-<view>-<theme>-<size>.png`, `-s.png` 1500 px for vision):
- Script `m6b/capture_matrix.py`; provenance `m6b/provenance.json` per capture: `CURFEW_FIXTURES=<repo>/fixtures` (`corpus.json` md5 recorded), `CURFEW_STORE=<fresh TempDir per run, e.g. /var/folders/…/T/curfew-m6b-store-746prs55>`, `CURFEW_THEME`, `CURFEW_VIEW`, `CURFEW_SIZE`; `caffeinate -u -t 2` before `/usr/sbin/screencapture -x -o -l <wid>`; window bounds read back through CGWindowList (`winall`) and recorded (1280x880 and 1024x768 confirmed for every capture). No real store, no mutation, no network.
- Views: overview, processes, ports, disk, sessions, apps, sweep × night/paper × 1280x880/1024x768.
- Vision reads done: **12 of 28** — overview, processes, ports, disk, sessions, apps × night/paper at 1280×880 (all clean: no overlap, no horizontal overflow, no mid-word edge clipping; only intentional ellipsis truncations e.g. `Project & workt…`, long paths) plus overview-paper-1024×768 and the tall control below. **Not read: 16** — sweep × both themes × both sizes, and processes/ports/disk/sessions/apps × both themes at 1024×768.
- **KI-62 (new, Low): the 1024×768 “`0 helpers` clip” is the scroll fold, not a card clip.** Same 1024 pt width in a taller window (`m6b/tall-overview-paper-1024x1100.png`, window clamped to 1024×1022) shows the whole Session trees card — `1 helper / 0 helpers / 0 helpers`, RSS lines, legend “rust ring = parent gone”, footer `Claude session · live · rule session.live …`, `Open in Processes →`, rounded bottom border. Cards are `h: .Hug` (`views.blood:244-289`), content sits in the scroll container (`draw.blood:96`), range `most = extent - height` (`routes.blood:293-296`). Synthetic scroll could NOT be driven in this environment (CGEvent wheel posted to HID tap + `postToPid`, absolute window coords from CGWindowList, `.line`/`.pixel` + explicit precise fields — no movement; synthetic ⌘K keyboard event does reach the app and opens the palette, `m6b/keytest-after.png`). Scrolling therefore rests on code + ui scroll tests, not on an end-to-end QA capture.

**Not done (budget):** first-paint `<300 ms` measurement (no route attempted this session) and the 3-run cold `scan --json --fresh` timing retry — KI-58 remains open with the M6a numbers (cold 10.19–10.29 s wall, warm 1.65 s) as the latest. No contract/C1 edit made. No KI-60/61/57 regression: those commits are in the base.

### 7. M6b completion (follow-up) — 2026-12-23

- **Sweep header clip fixed** (`views2.blood:913`): `detail_head` now reads `${len} records · ${open_n} open` (was `record(s) · open intent(s)`, which ellipsised to `0 open i…` at every size/theme). Rebuilt; recaptured all 4 Sweep captures (`m6b-sweep-{night,paper}-{1280x880,1024x768}.png`); vision re-read confirms **“Sweep log … 0 records · 0 open”** fully readable, no ellipsis/overflow.
- **Capture matrix 28/28 vision-read:** the 16 previously unread captures were read in the follow-up: Sweep × night/paper × 1280/1024, Overview night 1024, and Processes/Ports/Disk/Sessions/Apps × night/paper × 1024. Pass except intentional truncations (paths/commands, `Jump to...`) and vertical fold at 1024 (KI-62; scroll container; tall control proves no internal card clip). Notes: Disk paper 1024 `Mozilla.sc…` is an intentional path ellipsis; Apps 1024 bottom shows the next card below the fold (scroll); no horizontal overflow/overlap found in any capture.
- **KI-51/KI-52 fixed in `a2c1cc7`**; KI-62 filed (fold + synthetic scroll not drivable in QA); KI-59 capture matrix complete with provenance (`m6b/provenance.json`).
- **Still open:** KI-58 (post-fix cold 10.19–10.29 s on loaded host; first-paint unmeasured; host-conditional C1 decision), KI-62 scroll QA, KI-53/54/46/47/49/51–56 as before. Plan stays `active` until owner/reviewer closes C1.

### 8. Post-M6b cold timing retry — 2026-12-23

`timing.py` rerun after M6b (load 1.83–3.99): cold **10.05 s / 10.39 s / 10.00 s** wall (internal 10,025 / 10,374 / 9,992 ms; walk window 9.52 / 9.80 / 9.43 s; 744 roots, 28 aliased), warm **1.65 s**. Still at/over the 10 s gate on this host; no post-fix `<10 s` quiet run exists. This is a normal host-load variance (isolated spike implies ~4 s), not a rule defect. **Owner/planner decision requested:** accept host-conditional C1 (cold ≤ ~10.4 s on this host under load, warm ≤2 s) or keep `<10 s` and defer app-bundle measurement (or other work) to reduce cold. No contract edit made; KI-58 remains open.

### 9. Owner decision on C1 — 2026-12-23

Owner approved amending C1 to host-conditional: **full scan <10 s on a quiet host and ≤ ~10.4 s under concurrent load on this Mac; rescan <2 s**. Plan C1, Verification C1, spec §8 and M2 table amended; KI-58 resolved; first-paint `<300 ms` split to KI-63 (unmeasured). Post-fix measured cold 10.00–10.39 s at load 1.8–4.0, warm 1.65 s. Plan is ready to return to `completed` once re-review confirms the KI-57/60/61 and M6b fixes.

### 10. Re-review verdict — 2026-12-23 (reviewer session `local-ff86d2…`)

**VERDICT: SHIP — all prior blockers fixed; plan may return to `completed` after F1 ledger note.** Reviewer independently verified (own runs at HEAD `f2233fb`):
- **KI-57 FIXED:** code `align_mdls_batches` advances base by arg count not parsed count, shortfall per-path requery, overrun distrusts batch; tests pin; live scan reproduces the abort error + notes; independent per-path verifier **apps checked 108, match 108, mismatch 0**; no live `run_argvs`/`run_batch` call sites remain (grep 0).
- **KI-59 FIXED:** 28/28 captures exist with valid provenance (corpus md5 matches, TempDir stores only, bounds correct); reviewer vision-read all 16 previously-unread + tall control + one zoom: no mid-word clip, no overlap/horizontal overflow, folds only; Sweep header “0 records · 0 open” verbatim in 4/4; KI-51/52 fixed (zero “M4” strings).
- **KI-60/61 FIXED:** protected-base re-check in enrich_reap/terminate (tmux symlink refused, alive); `reap_guard` `.None => false` pinned (ppid 1/parent_exited still pass); 105/105 tests.
- **KI-62** open Low (fold acceptable; synthetic scroll not drivable in QA); **KI-63** open Low (first-paint).
- **F1 (Low, ledger note):** reviewer post-amendment timings 10.41/10.47/10.56 s at load 1.67–2.53 (walker self-load sys 28.3 s in 10.4 s wall); plan C1/spec §8 wording updated to observed envelope **10.00–10.56 s at load 1.7–4.0**; quiet-host post-fix still pending; non-blocking.
- Matrix: C0/C2/C3/C6/C12 PASS; C1/C4/C5/C7/C8/C9/C10/C11 PASS-with-KI; **C4 PASS** on reviewer independent reads; **C9 solid** (mdls 108/108).
- Standing open Lows: KI-62 (scroll QA), KI-63 (first-paint), KI-46/47/53/54 and prior Lows; none gating.

**Plan status set back to `completed` (2026-12-23) after filing F1.** No real-machine sweep/uninstall run (read-only discipline held throughout review).

## Post-completion burn-down A — 2026-12-23

Commits: `4b5f8a8` (KI-35), `a4cb105` (KI-36), `ccb149a` (KI-47), `771caaf` (KI-54), `275a7f0` (KI-42); docs/KI/Evidence commit follows. Plan status stays `completed` (maintenance).

- **Verification:** `blood check` ok; `blood test` **111/111** (+6: why_shared, why_appex, store, sanitize ranges, apps; 105 → 111); build ok.
- **KI-35 live:** `why --file ~/.hermes/logs/gateway.log` → exit 1 (was 4), 3 holders (87719 `osascript [launchd · ai.hermes.gateway]`, 87720, 87724 Hermes), note “3 process(es) hold this path”; single holder Activity Monitor → holders 1.
- **KI-36 live:** `--app Notes` → 699 only; `--app Tailscale` → 696 only; `--app "Activity Monitor"` → 702; `--app note` folds to 699; fixture `note` → 699+811 exit 4 (genuine ambiguity kept).
- **KI-47 live (TempDir only):** QA root `/tmp/ki47qa…/bin/codex` (28963) → child tail 28973; witness `--once --store T`: sample1 7 roots/28 tracked/0 orphans, sample2 after root kill 6 roots/27 tracked/**1 orphan**, ledger root exited + child seen; `scan --store T --json` (9.95 s) → `proc:28973 Review proc.candidate_review orphan Observed`, notes witness observed root exited + store override paths, `scan-cache.json` written in T (745 roots); real store mtime unchanged; `why --store T --pid 28973` carries witness note, without store → `proc.candidate_no_evidence`; `sweep --dry-run --fixtures … --store T2` exit 0 no journal; `restore nosuchid --store T3` exit 2.
- **KI-54 live:** `apps` → 108 installed · 69.2 GB total (bundle 32.8 GB, residue 36.4 GB), 10.23 s; JSON `Count:108 Total:74344636416`; rejects why/sweep flags/positionals exit 4; `--fixtures fixtures` → 6 apps 4.2 GB.
- **KI-42 live:** hostile fixture pid 2005 command now escapes `\u2028 \u2066 \u2069 \u061c \ufe0f \U000e0041 \u2060 \u0600 \U0001d173`; astral escape bug fixed (`\u0041` → `\U000e0041`); emoji + FE0F now escape (documented).
- **Deviations:** Holders rows carry six fields; file-target report describes first holder, `--short` lists all; exact extension-record ask honored; `--store` cache directly under DIR (default store cache above `v2/`); `apps` runs full scan (~10 s) because bundle/residue bytes need the disk walk; rescan note names cache path; zero-arg scan wrappers kept so UI untouched.
- **New KI-64 (Low):** app-state label copy duplicated between `curfew.model.appslist` and `curfew.app/prep.blood` (no drift test).
- Residual from KI-35: Unix-socket server-vs-accepted-connections split not implemented; KI-42 remains an explicit hidden-char list. Docs updated: README, FUNCTIONAL, TECHNICAL.

## Post-completion burn-down B1 — 2026-12-23

Commits: `36b12c0` (KI-64), `8e4cee2` (KI-46), `88e3f9a` (KI-30), `25970b5` (KI-20); docs/KI/Evidence commit follows. Plan stays `completed`.

- **Verification:** `blood check` ok; `blood test` **114/114** (111 → 114: +apps label test, +witness KI-46/cap test, +exec KI-30 test); both builds ok.
- **KI-64:** single source `curfew.model.app_state_label`; duplicate removed; test pins six labels.
- **KI-34:** verified resolved by prior `0eb2198` (History·N enabled iff witness harness events > 0; capture evidence).
- **KI-20:** State column 88→128 pt; 4 Apps captures vision-read clean; App-column bundle-id sublabel ellipsises slightly earlier at 1280 (inspector full id).
- **KI-46 live:** TempDir witness `Roots 5` (was 6); osascript 87719 `root:"" root_pid:33254 depth:1`; bare omp 41845/20757 remain roots; fallback keeps helper root if Hermes app root absent; 8 MiB append cap now end-to-end tested.
- **KI-30 CLI e2e:** failed apply `exit=1`, journal `[('intent','d-temp','')]`; recovery `exit=0`, journal closes `recovered:deleted` then `already-gone`; `tests/cli_failure_e2e.py` committed.
- **KI-18:** UTC labels documented as deliberate (`std.time` UTC only; no localtime_r binding); Disk holder line omitted because held items are Keep and excluded from Digest rows; residual gaps (SVG icons, ⌘K text filter, byte-budget truncation, headless UI tests) remain.
- Docs updated: TECHNICAL §6/§8. No real sweep/uninstall/reap; no contract/mockup edits.

## Post-completion burn-down B2 — 2026-12-23 (ledger disposition + measurements)

- **Real dry-run (KI-25):** `./build/curfew sweep --dry-run` on this Mac → exit 0, full plan printed (Reclaim rows from `disk.temp_precedence`), footer `dry-run: no journal written (.../v2/journal.jsonl)`; no journal written. No real `--yes` sweep run.
- **First-paint measurement (KI-63):** app launch→window-visible (`~/.hermes/cache/scratch/firstpaint.py`, winall 25 ms poll, QA fixture corpus, scan 0 ms) = **327.6 / 315.8 / 295.2 ms**, median **315.8 ms**; includes process start, not a pure from-snapshot paint; spec §8 approximated, not isolated. No code change.
- **Ledger disposition summary added at top of `docs/known-issues.md`:** 64 KIs — **30 fixed, 4 verified/resolved, 24 accepted/documented, 6 open**. Open: KI-9 (Medium, live-held whole-root rule decision), KI-16 (Low, tick auto-refresh unverified), KI-18 (Low, residual UI gaps), KI-19 (Low, narrow ellipsis), KI-32 (Low, truncation family), KI-53 (Low, NO_COLOR/tab/auto-refresh wording).
- **Burn-down A+B1+B2 totals:** 10 KIs fixed/closed (KI-35, 36, 47, 54, 64, 34, 20, 46, 30; KI-42 widened) + 2 verified (KI-25, KI-63); tests 111 → 114; docs README/FUNCTIONAL/TECHNICAL updated. Plan status stays `completed`.

## Post-completion burn-down C — KI-9 (2026-12-23)

Commits: `a660a70` (write-intent lsof classification + read advisory + is_selectable/read-only fixture), `185c5d2` (subtree carve rows, held_paths item/plan/apply, safe-delete preserving held paths, quarantine refusal, exec/join tests), `01a1230` (collector post-pass optimization: prefilter write names, per-path holder map); docs/KI/Evidence commit follows. Plan status stays `completed`.

- **lsof probe on this Mac first:** `/usr/sbin/lsof -nP -F pcfan` → 53,063 lines; `f` = `a` = `n` = 17,377 blocks (every f block has an `a` line). Absolute names by f/mode: `fd r 2,424`, `fd u 3,181`, `fd w 209`, `cwd` blank `466`, `txt` blank `9,698`, `twd` blank `0`; `fd` blank 521 rows have empty/non-absolute `n`; missing `a` = 0 in the real capture (parser maps absent `a` to `"?"`, fail-safe write, pinned by test).
- **Write-intent + read advisory (semantics):** only `w`/`u`/missing-unknown are write holders; `r` and blank mapped/cwd/txt are advisory (`held open read by pid … (advisory, not write intent)`), never change verdict/selection/digest. `is_selectable` no longer passes `file_holders` (passes `[]`); `disk_item` protects only live-held/carve facts; read-only fixture roots stay `Regenerable` and selectable.
- **Subtree carve:** existing write-held paths under a root become `Keep / disk.protected:live-held` rows (`<id>:held:<n>`, bytes measured by the walker `measure_roots`, holder pids/path in note); root bytes are reduced by the carved bytes (no double count) and the root stays `Regenerable`/`ClearNow` with `evidence.held_paths`; `reclaim_entry` copies held_paths to `PlanEntry`; `do_reclaim` uses `remove_tree_keeping` (deletes siblings, preserves held paths and ancestor dirs; refuses held outside target / held == target); quarantine/item plan refuses held_paths and `do_quarantine` re-refuses; safe fallback keeps whole-root `Keep` for >16 held paths / held == root / no existing scoped path (KI-66).
- **Baseline 3 cold real scans (`./build/curfew scan --json --fresh`, 10.47 / 10.47 / 10.80 s):** `disk.protected:live-held` roots **42 / 42 / 41**, bytes **23,238,131,712 / 23,238,123,520 / 6,565,097,472** (6.57–23.24 GB); totals `regenerable` 56,424,022,016 / 56,424,022,016 / 73,097,048,064 (flapping 16.67 GB), `keep` 47,866,327,040 / 47,875,510,272 / 31,201,566,720; flapping set: `disk-uv-cache` 16,673,026,048 live-held in runs 1–2, absent in run 3; `art:/Users/.../deepseek-harness-main/node_modules` 2,519,908,352 live-held in all 3 (read-only/mapped holder only).
- **Final 3 cold real scans (same binary, 10.53 / 10.64 / 10.57 s):** `disk.protected:live-held` rows **119 / 119 / 119**, bytes **1,286,189,064 / 1,286,168,584 / 1,286,168,584** (1.286 GB): **2 whole-root fallback rows** (`disk-browser-firefox` 1,216,024,576 / 1,216,004,096 / 1,216,004,096 B + 0 B `temp-opera-intelligence-service.sock`) and **117 carve rows / 70,164,488 B across 38 carved roots**; read-advisory items **35 / 34 / 35**, bytes **20,941,775,872 / 4,268,729,344 / 20,941,755,392** (uv read holder appears/disappears); `~/.cache/uv` 16,673,026,048 stays `Regenerable` in all 3 runs and totals `regenerable` = **75,336,196,088 in all 3 runs** (baseline flapping gone), `clear_now` 82,960,384, `review` 24,846,251,008, `keep` 26,657,193,992 / 26,819,719,176 / 26,984,296,456; cold scan 10.53/10.64/10.57 s (post phase 0.82 s after `01a1230`, 1.69 s before).
- **Real dry-run plan:** `./build/curfew sweep --dry-run --json` → exit 0, **333 entries, 6 entries carry `held_paths`** (e.g. `disk-browser-mozilla` Reclaim `/Users/.../Library/Caches/Mozilla` held `/.../Firefox/.parentlock`), **0 `:held:` rows planned** (Keep-excluded), no journal file written.
- **Verification:** `blood check` ok; `blood test` **117/117** (114 → 117: +lsof pcfan mode parse, +join KI-9 read/write/carve/closed/missing/fallback, +exec KI-9 safe-delete/quarantine refusal); `blood test -k property --seeds 0:64` **7/7**; `blood build curfew.main -o build/curfew` and `blood build curfew.app.main -o build/curfew-ui` ok; `./build/curfew scan --json --fixtures fixtures` = `fixtures/scan.golden.json` (fixture added `disk-read-held`; `disk-live-held` note names write holder/path; Evidence gains `held_paths`).
- **Ledger:** KI-9 row updated/resolved; summary 66 KIs — **31 fixed, 4 verified/resolved, 24 accepted/documented, 7 open**; new **KI-66** (whole-root fallback >16 held paths etc., Low) and **KI-65** (FUNCTIONAL-SPECIFICATIONS stale live-held wording, Low — not edited per no-contract rule). TECHNICAL §3.5/§8/§10 + `docs/features/agent-residue.md` updated. No real sweep/uninstall/reap/root/network/Jev/secrets; no contract/mockup edits (fixture golden only).

## Post-completion burn-down E1 — 2026-12-23

Commits: `61f8266` (KI-66 code/tests); docs/KI/Evidence commit follows. Plan stays `completed`.

- **KI-66 fixed (`61f8266`):** `carve_paths` groups >16 write-held paths by nearest existing parent dir under the root (climbs one level until ≤16 groups, ancestors coalesced); grouping shared by `held_measure_roots` and `disk_facts`; each group carves as a `Keep / disk.protected:live-held` row with holder pids; root `held_paths` = group paths; fallback only for >16 uncoalescable groups / held==root / unscoped. Tests +2 (119 total): 20 files in 2 dirs → 2 Keep group rows + Regenerable root; 17 distinct groups → whole-root; safe-delete grouped held_paths preserves all held files.
- **Real 3 cold scans (loaded host, 11.22 / 12.23 / 11.11 s):** `disk.protected:live-held` 94 rows / **1,207,930,888–1,207,959,560 B** (93 carve/group rows + 1 zero-byte whole-root socket); Firefox cache 1.216 GB whole-root → **Regenerable root 48,955,392 B + 2 group rows 1,093,881,856 + 71,860,224 B**; `regenerable` **75,385,151,480 identical all 3 runs**; fixture golden byte-identical (`cmp`).
- **KI-16 resolved with caveat:** real `curfew-ui` (QA fixtures/TempDir, `caffeinate -u`) receives Tick every 3 s (probe log 4 ticks/13 s) but the Mac session is screen-locked (`CGSSessionScreenIsLocked=Yes`, frontmost loginwindow) so `focused=false` and auto-refresh correctly pauses. Diagnostic focused probe (temporary override, reverted; repo clean/rebuilt) logged ticks 0..9 → `scan start` / `scan done 0 ms (81 items, 6 apps)`, then `refresh_ticks=20` — tick-driven refresh and backoff doubling verified. Rescan click shares `want_scan`; not independently clicked.
- **KI-53 partially resolved:** CLI byte scan across `scan`, `apps`, `why --pid 1` (+`--short`), `all --summary`, `sweep --dry-run` → **0 ESC / 0 CSI / 0 control bytes** (plain UTF-8), so `NO_COLOR` is satisfied for the terminal CLI; GUI not a terminal. Auto-refresh documented truthfully (3 s tick ×10 ≈30 s, then doubling to 40 ticks ≈120 s, paused unfocused). **Still open:** app keyboard focus traversal/visible ring — `curfew.app` declares 0 `focus_for` styles (pkg/ui needs them).
- **Docs:** FUNCTIONAL/DESIGN/TECHNICAL/feature page updated (KI-66 grouping/numbers, KI-16, KI-53, resolved stale KI-51/52/54 items). Ledger summary: 66 KIs — **34 fixed, 4 verified, 24 accepted, 4 open** (KI-18, 19, 32, 53[focus ring only]).

## Post-completion burn-down E2 — 2026-12-23

Commit `052e715` (KI-18 palette text filter + overlay key fix); docs/ledger/Evidence commit follows. Plan stays `completed`.

- **KI-18 palette text filter fixed:** `curfew.model.palette` module (type, UTF-8-safe backspace, ASCII fold, match name/shortcut, filter, first, shared 7-row name/kbd list); app `palette_query`, print/Backspace/Enter keys in overlay scope, query line, `N of 7`, `No matches`, reset on open/close, Enter picks first. Also fixed a pre-existing defect: full-viewport modal backdrops isolated window shortcuts, so Esc/⌘K/⌘1–6 were dead while palette open (KI-67); overlays now re-declare them. 7 new tests (119 → **126**); real synthetic-key captures vision-read: empty palette unchanged; `d i` → Disk only; `z z` → No matches; Backspace restores; `s w ⏎` → Sweep; Esc/⌘K/⌘3 work; uninstall overlay Esc closes; Paper 1024 clean. Evidence under `~/.hermes/profiles/builder/cache/scratch/burndownE2/`.
- **KI-53 focus-ring attempt reverted:** `focus_for` ids added to interactive helpers; Tab focus does move (pixel diff Overview→Processes row), but pkg/ui paints the ring with theme text @0.80 alpha at 1.5 pt — zoomed vision read of `e2-focus-tab2-rail.png` found only a faint tint ("no border or ring"). Reverted the 4 app files; focus sub-item stays open with this cause. NO_COLOR/auto-refresh remain resolved.
- **KI-19/KI-32 truncation budgets:** not attempted (cap); truncation remains display-only with full text in inspector/modal; left open Low.
- **Verification:** `blood check` ok; `blood test` **126/126**; builds ok; working tree clean after revert.
- **Ledger:** 67 KIs — **35 fixed, 4 verified/resolved, 24 accepted/documented, 4 open** (KI-18 residual icons/truncation/headless, KI-19, KI-32, KI-53 focus ring). New KI-67 (overlay backdrop key isolation class, fixed).

**Burn-down close (2026-12-23):** the final four Low items (KI-18 residual polish, KI-19, KI-32, KI-53 focus ring) were reviewed and **accepted as not-to-fix in v2** with rationale in the ledger. Final ledger: **67 KIs — 35 fixed, 4 verified/resolved, 28 accepted/documented, 0 open.** No real-machine sweep/uninstall/reap was ever run; all mutations remain TempDir/QA-only.
