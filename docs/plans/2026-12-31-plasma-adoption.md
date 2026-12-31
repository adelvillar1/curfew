---
status: completed
created: 2026-12-31
updated: 2026-12-31
slug: plasma-adoption
---

# Plan: Curfew — adopt the new Plasma libraries

## Context

The library-first phase is complete and verified. Plasma now has the six libraries extracted
from / for Curfew, each tested standalone and tagged:

| Library | Tag / commit | Tests |
| --- | --- | --- |
| `store` | `v0.2.0` `e925b91` | 18/18 (`write_text_atomic_mode` 0600 / explicit mode) |
| `keyring` | `v0.1.0` `7fa79bb` | 16/16 (generic `KeyringSpec`, fake layer) |
| `macproc` | `v0.1.0` `e070026` | 11/11 (pure ps/lsof/launchctl parsers) |
| `fsmeta` | `v0.1.0` `093233a` | 6/6 (`getattrlistbulk` walker, FFI) |
| `net` | `v0.2.0` `a14c273` | 12/12 (POST/secret headers/atomic download) |
| `appupdate` | `v0.1.0` `0efb120` | 16/16 (generic `AppSpec` self-update) |

Plasma root: `a6421b1` (34 libraries; `CATALOG.md`, `workspace.blood`, `_smoke` updated).
Curfew is at `main` `6b3abed` — Blood 0.0.28, release 2.0.5 installed/verified, 301 tests,
11 views, clean tree. **Curfew has not been modified for Plasma yet**: no submodules, no
`plasma/*` workspace members, no source-less deps, no lockfile changes.

**Owner approval (2026-12-31): "Approved, delegate as needed"** — plan active; defaults: release decision still open at closeout, store scope settings first, viewcard/golden out. This plan is the Curfew-side adoption. The library phase plan
(`~/.hermes/plans/2026-12-31-plasma-libraries-first.md`) is completed. `viewcard` modal
widget adoption and `golden` image-diff adoption stay out of this plan (separate UI/diff
plan if desired).

## Goal

Switch Curfew’s duplicated implementations to the tested Plasma libraries, pinning each
library tag as a git submodule. Preserve observable behavior: same CLI JSON, same Settings/
updates UI, same 11 views, same safety rules (no key in argv/logs/cache; dry-run default;
QA hooks honored only with `CURFEW_FIXTURES` + `CURFEW_STORE`), same 0.0.28 build.

## Approach

### M0 — integration plumbing (no behavior change)

1. Add the six Plasma libraries as pinned git submodules under `plasma/<lib>` using
   `git -c protocol.file.allow=always submodule add file:///.../Projects/plasma/<lib>
   plasma/<lib>`; checkout the exact tags (`store v0.2.0`, `net v0.2.0`, `keyring v0.1.0`,
   `macproc v0.1.0`, `fsmeta v0.1.0`, `appupdate v0.1.0`); verify
   `git -C plasma/<lib> describe --tags --exact-match`.
2. Add `plasma/*` to `workspace.blood` (alongside existing packages/tests); ensure no
   source-less dep is added until its package consumes the library.
3. Update Curfew manifests only as required for consumption:
   - `curfew.settings` → `keyring`, `store` (source-less deps);
   - `curfew.witness` → `macproc`;
   - `curfew.scan` → `fsmeta` with `allow_ffi: true` + own `ffi` symbol `getattrlistbulk`
     (consumer grant recipe verified by the library task; root/app/tests `provide` its
     `fsmeta.Sys` where reached);
   - `curfew.updates` → `appupdate`, `net` (and `store` if needed);
   - `curfew.advise` → `net`;
   - `curfew.app`/`curfew.cli`/`tests` add `allow_ffi: true` on any Dep edge leading to
     `fsmeta`; keep 0.0.28 program-root `curfew.app.main` + app-hosted `curfew.main` wrapper
     intact.
4. Run `blood pkg lock` if any `.Blood` deps change (likely none for these six); commit
   `.gitmodules` + submodule pins + workspace/manifests; fresh-copy `blood check` must pass
   **before** any code replacement (this catches missing struct fields/permission edges).

### M1 — `keyring` adoption

Replace the real/fake Keychain implementation inside `packages/curfew.settings/keyring.blood`
with thin Curfew wrappers around Plasma `keyring`: construct `KeyringSpec { service:
"dev.curfew.app.advisor", account: "api-key" }`; keep Curfew’s public names/behavior used
by Settings/CLI/QA (`CURFEW_QA_KEYRING=fake`, `keyring_fake_seeded` fixture, key validation/
quoting/error messages, secret never in argv/logs/cache). Keep Curfew-specific QA fixture
seeded placeholder outside the library. Update tests; run `blood check`/`blood test`,
`settings_cli_e2e.py` 17/17, `advice_cli_e2e.py` 28/28, Settings UI capture unchanged.

### M2 — `store` adoption

Use `store` for Curfew’s settings/app-support path helpers and the `settings.json` atomic
write: replace the local `settings_path`/`write_atomic`+`chmod_600` path with
`store.join`/`store.support_dir` where semantics match and `store.write_text_atomic_mode(…,
0o600)` for settings. Verify mode stays `0600`, missing-parent behavior, atomic replace,
error handling and settings JSON compatibility; keep any Curfew-specific store-root layout
(`/v2`) call-site-owned. Tests + `settings_cli_e2e.py`; no settings file shape change.

### M3 — `macproc` adoption

Replace the generic parser bodies in `packages/curfew.witness/parse.blood` with calls to
Plasma `macproc` (`split_ws`, `num`, `num32`, `basename`, `etime_secs`, `parse_ps_w`,
`parse_lsof_cwd`, `parse_lsof_listen_w`, `parse_launchctl_w`, `clean_cmd`, `cmd_matches`,
`date_key`, `is_day_file`, `day_file_name`). Keep Curfew-only policy in Curfew:
`prompt_cwd`/`probe_cwd`, `harness_of`, `hermes_gateway_helper`, `hermes_canonical_main`,
`fold_gateway_roots`, `RootLink`, witness/session semantics. Keep Curfew type aliases or
convert at the boundary; tests/fixtures prove byte-identical parsed rows/ports/labels and
witness output. Run witness tests + `blood check`/`blood test`.

### M4 — `fsmeta` adoption

Switch `packages/curfew.scan/bulk.blood` (and the `__walk` worker paths) to Plasma `fsmeta`
for metadata walking: map `WalkOpts` (shallow/max_depth/buffer/excludes/max_errs) to Curfew
scan policy at the call site; keep Curfew allocated-size policy, residue classification,
disk view models and cache rules app-side. Retire or shrink the local `getattrlistbulk`
FFI service once unused; ensure root/app/tests `provide fsmeta.Sys` where needed and the
`ffi` symbol grant remains correct. Verify fixture scans and `blood check`/`blood test`,
plus disk/sweep CLI JSON and the affected UI captures.

### M5 — `net` adoption

Replace the Python child network paths in `curfew.updates/client.blood` and
`curfew.advise/client.blood` with Plasma `net` v0.2.0:
- release metadata GET/JSON via `net.get`/`request`; asset download via `net.download`
  (redirect-aware, bounded, atomic);
- advisor POST via `net.request`/`post_json` with the API-key header supplied through the
  secret-safe 0600 file mechanism — never argv/logs/cache;
- preserve classification/retry/error mapping and CLI JSON; keep no-Gitea/no-token rules.
Update tests (`updates_cli_e2e.py` 21/21, `advice_cli_e2e.py` 28/28) and add/adjust
security assertions that secrets are absent from argv/output; run `blood check`/`blood
test`. No real network in tests; local fixtures only.

### M6 — `appupdate` adoption

Replace the generic machinery in `curfew.updates/{updates,install}.blood` with Plasma
`appupdate`: construct `AppSpec` for Curfew (`dev.curfew.app`, repo `adelvillar1/curfew`,
`Curfew-<version>.dmg` + `.sha256`, GitHub release API base, store paths/timeouts/caps).
Keep Curfew-side update state/UI/Settings/modal/rail notice/Witness glue and its
`UpdateCheck` CLI JSON schema; map library results back to the existing app model. Use
`net`+`store` through the library; preserve explicit-only update flow, preview, backup/
rollback and failure messages. Verify `updates_cli_e2e.py` 21/21, `settings_cli_e2e.py`
17/17, `blood check`/`blood test`, Settings/update/rail-toast UI captures unchanged, and
run a non-destructive update-check against fixtures. Do not install over the live 2.0.5 app
during QA.

### M7 — closeout

Fresh copy of the whole Curfew workspace (submodule dirs copied as plain files) → root
`blood check`, `blood test` (all tests executed, 0 failed), CLI e2e scripts, UI capture
matrix for affected views/states; verify all submodule pins match tags and no stray
Plasma edits live inside Curfew’s submodule clones (canonical repos are `~/Projects/plasma`).
Update README/TECHNICAL/KI/plan Evidence, `curfew-maintenance`/`blood-lang` skills, and decide
release (owner decision below). Curfew must keep its 0.0.28 root entries and no regression in
installed 2.0.5 behavior.

## Milestones

| Milestone | Deliverable | Exit gate |
| --- | --- | --- |
| **M0** | Submodules pinned + `plasma/*` workspace + manifests/grants | Fresh-copy `blood check` ok before code changes; pins exact tags; no behavior change |
| **M1** | `keyring` adopted | `blood test` green; settings/advice e2e pass; no key in argv; fake/keychain behavior unchanged |
| **M2** | `store` adopted | Settings write/read + 0600 mode tests pass; settings e2e; no JSON change |
| **M3** | `macproc` adopted | Parser/witness tests prove identical rows; Curfew harness policy stays app-side |
| **M4** | `fsmeta` adopted | Fixture walk/disk tests + CLI JSON; FFI grant/fresh-copy link ok |
| **M5** | `net` adopted | Updates/advice e2e green; secret-argv checks; no Python child on these paths |
| **M6** | `appupdate` adopted | Updates/settings e2e + update-check fixtures + UI captures; no live app replacement |
| **M7** | Closeout | Fresh-copy check/test/e2e/captures; docs/KI/skills/Evidence; release decision executed or recorded |

## Acceptance criteria

- [x] A0 — Six Plasma libraries are pinned as git submodules under `plasma/<lib>` at the exact tags (`store v0.2.0`, `net v0.2.0`, `keyring/macproc/fsmeta/appupdate v0.1.0`); `.gitmodules`, `workspace.blood` (`plasma/*`), and manifests/grants committed; fresh-copy `blood check` passes before behavioral edits.
- [x] A1 — `curfew.settings` keyring implementation is a thin wrapper over Plasma `keyring`; no duplicate `security` argv/stdin implementation remains in Curfew; QA fake path and secret-handling rules preserved; settings/advice e2e pass.
- [x] A2 — Settings path/atomic write uses Plasma `store` (0600 via `write_text_atomic_mode` or equivalent); no local duplicate atomic-write/chmod implementation for that path; tests prove mode and JSON compatibility.
- [x] A3 — `curfew.witness` generic parsers delegate to Plasma `macproc`; Curfew harness/witness-specific functions remain local; witness/parser tests pass unchanged.
- [x] A4 — Disk metadata walking uses Plasma `fsmeta`; Curfew scan policy/classification stays app-side; FFI grant/link verified fresh; scan/disk tests and CLI JSON pass.
- [x] A5 — Updates/advice HTTP uses Plasma `net` v0.2.0 with secret headers/body never in argv/logs/cache; updates/advice e2e pass; no external network in tests.
- [x] A6 — Self-update engine uses Plasma `appupdate` with a Curfew `AppSpec`; Curfew UI/settings/update state and CLI JSON preserved; updates/settings e2e and update UI states pass; no live-app modification in QA.
- [x] A7 — Fresh whole-workspace copy: `blood check` ok, `blood test` all executed 0 failed, CLI e2e scripts green, affected UI captures vision-read PASS; 0.0.28 root entries intact; no duplicate legacy code remains where replaced.
- [x] A8 — Docs (`README.md`, `TECHNICAL-DOCUMENTATION.md`, `docs/known-issues.md`), skills (`curfew-maintenance`, `blood-lang`/`plasma-libraries` as needed) and plan Evidence updated; release decision recorded/executed per owner; library plan remains completed; no edits to canonical `~/Projects/plasma` from Curfew submodule clones.
- [x] A9 — Rollback: tags `v2.0.5`/`v2.0.4`, prior lockfile and v0.0.19/v0.0.28 toolchains remain; submodule pins can be reverted; no destructive change to installed app until owner approves a release.

## Verification

- Per milestone: `~/.blood/bin/blood check`; `BLOOD_NO_VERDICT_CACHE=1 ~/.blood/bin/blood test` (report executed count, 0 failed); relevant CLI e2e scripts (`tests/updates_cli_e2e.py`, `tests/settings_cli_e2e.py`, `tests/advice_cli_e2e.py`) against the built CLI; captures for affected views/states (QA temp store/fixtures only).
- Fresh-copy gate: rsync Curfew excluding `.git`/`build`/`.blood` (submodule dirs copy as plain files), `blood check` + `blood test` + CLI smoke; verify `git submodule status` pins and `git -C plasma/<lib> describe --tags --exact-match`.
- Secret checks: grep built CLI/tests/argv builders for key/token; `net` tests prove secret absent from argv; no key written to settings/logs/cache.
- UI checks: Settings/witness/update/rail-toast captures re-read after relevant changes; no visual regressions vs 2.0.5 baseline except intended none.
- Rollback: `git tag`/`git checkout v2.0.5`; previous `package.lock` in git; `~/.blood/toolchains/v0.0.19`; stored previous app bundle.

## Files to be touched

- **New:** `.gitmodules`, `plasma/{store,net,keyring,macproc,fsmeta,appupdate}/` (submodule pins),
  `docs/releases/v2.0.6.md` only if released.
- **Changed:** `workspace.blood`, `package.lock` (only if lock changes), package manifests
  (`packages/curfew.{settings,updates,advise,scan,witness,app,cli}/package.blood`,
  `tests/package.blood`, root `package.blood` as grants require), the source files being
  switched (`keyring.blood`, `settings.blood`, `witness/parse.blood`, `scan/bulk.blood`,
  `updates/{updates,install,client}.blood`, `advise/client.blood`, wiring/main providers),
  tests/fixtures, README/TECHNICAL/known-issues, plan Evidence.
- **Not touched:** `viewcard`/`golden` integration, UI redesign, advisor prompt logic,
  scan/residue taxonomy, license, canonical Plasma library repos.

## Out of scope

- New features or UI redesign; `viewcard` modal/widget adoption and `golden` diff adoption.
- Pushing/editing canonical Plasma libraries from inside Curfew submodule clones (any
  needed library fix is a new library release + pin bump in a separate step).
- Releasing/installing a new app version unless the owner approves the release decision.
- Skies Above adoption.

## Linked artifacts

- `~/.hermes/plans/2026-12-31-plasma-libraries-first.md` — completed library-phase plan and
  Evidence (tags/commits/tests/limitations).
- `~/Projects/plasma/CATALOG.md` and library READMEs (contracts/limits/Consumers).
- `plasma-libraries` skill — submodule/source-less-dep/fresh-copy rules, FFI grant recipes,
  no tag moves; `curfew-maintenance` + `blood-lang` skills.

## Owner decisions (open — plan draft)

1. **Release:** bump/publish **2.0.6** after adoption verification, or keep the adoption
   local and defer a release until a feature change.
2. **`store` scope:** settings path/atomic write only (recommended M2 scope), or also move
   scan/witness/updates path helpers in this plan.
3. **`viewcard`/`golden`:** keep out of scope (recommended) or add a separate UI/diff plan
   after adoption.

## Risks

- **Behavior drift in updates/advisor:** the network clients are security-sensitive; switch
  only after the library tests prove secret headers/body never enter argv, and keep local
  fixture e2e green at each step.
- **FFI grant regressions:** adding `fsmeta` requires `allow_ffi` on every consuming edge,
  own `ffi` symbols, and root/app/test `provide fsmeta.Sys`; use the verified recipe and
  fresh-copy check.
- **Submodule pin hygiene:** never commit changes inside `curfew/plasma/<lib>`; canonical
  repos remain `~/Projects/plasma/<lib>`; verify pins after every step.
- **UI regression:** updates/settings/witness code changes can alter captures; re-capture
  affected states and vision-read; no redesign.
- **No live app mutation:** QA update tests use fixtures/temp store; do not run an actual
  swap/install against `~/Applications/Curfew.app` during this plan.

## Dependencies

- Curfew `main` at `6b3abed` (0.0.28; 2.0.5 installed); Blood 0.0.28 compiler; Plasma repos
  at the six tags; local temporary QA store/fixtures. No external network in tests.

## Evidence — completed 2026-12-31

- **M0 — integration:** six submodules pinned under `plasma/` at exact tags: `store v0.2.0` `e925b91`, `net v0.2.1` `684b624` (bumped during M5 when the timeout flag was needed; v0.2.0 tag untouched), `keyring v0.1.0` `7fa79bb`, `macproc v0.1.0` `e070026`, `fsmeta v0.1.0` `093233a`, `appupdate v0.1.0` `0efb120`. `.gitmodules`, `workspace.blood` (`plasma/*`), source-less deps and `allow_ffi` edges added; fresh `blood check` ok before behavioral edits; commit `a73eebd`. `fsmeta.Sys` grants wired through root/app/CLI/tests (ffi symbol `getattrlistbulk`; tests ffi `["getcwd","getattrlistbulk"]`). Plasma root `a6421b1` + `2e9acbc` (CATALOG 34 libs, net v0.2.1 row).
- **M1 — keyring:** `packages/curfew.settings/keyring.blood` is a thin wrapper over Plasma `keyring` (`KeyringSpec { dev.curfew.app.advisor, api-key }`; fake/seeded QA layers kept as Curfew value handle; no local `/usr/bin/security` argv/stdin implementation remains). Commit `16b8f36`; `blood check` ok, 301 tests, settings e2e 17/17, advice e2e 28/28.
- **M2 — store:** `settings_path`/`settings_load` use `store.join`/`store.exists`/`store.read_text`; `settings_save` uses `store.write_text_atomic_mode(..., 0o600u32)`; local `chmod_600` removed; 0600 via `std.sys.AtomicFile` creation mode. Commit `2c18222`; check + 301 tests + settings e2e 17/17.
- **M3 — macproc:** `curfew.witness/parse.blood` delegates generic parsers to Plasma `macproc` (split_ws/num/num32/basename/etime/ps/lsof/launchctl/clean_cmd/date_key/is_day_file/day_file_name/cmd_matches); Curfew `prompt_cwd`/`probe_cwd`/`harness_of`/Hermes gateway/canonical/fold/RootLink policy stays local; 301 tests green. Commit `0643865`.
- **M4 — fsmeta:** `curfew.scan/bulk.blood` is a thin wrapper over `fsmeta.walk_root` (BulkOut/WalkLink/WalkMsg kept; `curfew.scan.Sys` extern service removed; all provides now `fsmeta.Sys`; scan package retains ffi symbols/dep). Commit `c328f93`; 301/301 tests fresh executed; check ok.
- **M5 — net:** `curfew.updates/client.blood` and `curfew.advise/client.blood` use Plasma `net` v0.2.1: GET/BodyRequest/request/post/download; Authorization/header values and body written to 0600 files and passed via `--header @file`/`--data-binary @file` never argv; advisor Python child removed; network error mapping preserves offline/http-<status>/response-too-large/timeout. Added `net` v0.2.1 (canonical repo tag moved before consumer pin; `timed_out` on Response/DownloadResponse detects curl exit 28) so timeout/offline remains distinct; net tests 12/12. Curfew `advice_tests` source-safety updated to forbid Python child and require net.Header/Authorization; 301 tests green; CLI e2e updates 21/21, settings 17/17, advice 28/28. Commit `fb399cc`.
- **M6 — appupdate:** `curfew.updates/{updates,install,client}.blood` now wrap Plasma `appupdate` v0.1.0 via `app_spec(store_root)`; Curfew constants/types/UpdateCheck JSON/legacy refusal wording/UI state preserved; `updates.blood` ~−700 lines duplicate machinery; tests use localhost stubs only. Commit `bede2c2`; 301/301 tests, e2e 21/21 + 17/17 + 28/28; app update UI captures PASS. Accepted limits: XML-only Info.plist; oversized actual download -> download-failed; legacy `Request.headers` inline argv only for old GET callers; fsmeta macOS-only (KI-146).
- **M7 — closeout:** version 2.0.6; fresh whole-workspace copy `/Users/alejandrodelvillar/.hermes/cache/scratch/curfew-adoption-fresh-20261231/curfew`: `blood check` ok, `blood test tests` **301/301 executed 0 failed**, CLI e2e 21/21 + 17/17 + 28/28. 2.0.6 state captures (rail toast, Settings update-ready modal after 9 s settle, tall Witness) in `docs/plans/mockups/2026-12-31-plasma-adoption/`; vision PASS (QA fixture version 2.0.1 is pinned; no UI redesign). Build `a50dbbd`, app binary 5,551,440 B sha256 `42f5c065a9f67d695b52695c186958ba40b521af52245de66f2e87320168b86d`, DMG 3,028,958 B sha256 `01349600490b2898cf2f88be949049e01eb1946dd8411930513d96f347aa6cdf`; tag `v2.0.6`; docs `3fe6099`; published GitHub + Gitea release **id 146** and both re-downloaded/sha-matched. Installed app verified **2.0.6 (`a50dbbd`)** via the 2.0.5 in-app updater (codesign OK; binary sha `42f5c065…68b86d`; `updates --check --json` → `ok_up_to_date`; previous 2.0.5 at store previous). Terminal install prompts timed out earlier, so the owner used Settings → Updates. Rollback: v2.0.5 tag/`94ee514`, previous app bundle at store previous, v0.0.19/v0.0.28 toolchains.
- **Criteria:** A0–A9 ticked above; plan completed; KI-146 fixed (ledger 146 rows / 57 fixed / 0 open); skills updated.

