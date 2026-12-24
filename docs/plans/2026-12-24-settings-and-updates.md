---
status: completed
created: 2026-12-24
updated: 2026-12-24
slug: settings-and-updates
---

# Plan: Curfew — Settings page, in-app updates, and configurable surfaces

## Context

Curfew 2.0.0 is installed at `~/Applications/Curfew.app` (`dev.curfew.app`, arm64, build `4d92926`) and published on GitHub (`adelvillar1/curfew`, public) and Gitea (`synapticmomentum/curfew`, private). It has 10 views and 259 tests. There is **no Settings view and no config file**: the only way to change behaviour is environment variables or editing the app. Updates require the owner to notice a release, download a DMG from a remote, quit the app and replace the bundle manually. The owner asked:

> “let's create a plan to implement update through the app itself and for a settings page that includes the API key to do the AI recommendations, not sure what other surfaces are configurable but we should add them”

**Owner approval (2026-12-24):** approved with one scope change — **in-app updates use GitHub only**. Gitea (`synapticmomentum/curfew`) is the owner's private git instance and remains a manual release mirror; the app never queries Gitea, stores no Gitea credential, and has no source selector.

### Measured facts (this repo, 2026-12-24)

- **Store root:** `~/Library/Application Support/Curfew/v2` (`curfew.exec.STORE_REL`); no settings file exists there today.
- **AI advisor config today:** `curfew.advise.advise_cfg_from_env()` reads only env/`.env`: `CURFEW_ADVISOR_URL`, `CURFEW_ADVISOR_MODEL`, `CURFEW_ADVISOR_API_KEY` (override), else `OPENCODE_GO_API_KEY` from the environment or `~/.hermes/.env`; defaults `ADV_URL_DEFAULT = https://opencode.ai/inference/go/openai/v1/chat/completions`, `ADV_MODEL_DEFAULT = deepseek-v4.1-flash`, timeout 20 s; cache `<store>/advice`, TTL `ADV_TTL_SECS = 604800` (7 days). The key is passed only through a bounded `/usr/bin/python3` child’s environment; never printed/logged. UI has no key field; missing key shows an `unavailable:no-api-key` note.
- **Appearance:** `s.paper` is toggled by `ToggleTheme`/`CURFEW_THEME`; not persisted. Night/paper tokens are in `packages/curfew.app/tokens.blood`.
- **Refresh:** 3 s tick; `refresh_ticks = 10` (30 s, doubling to 40/120 s), paused on action surfaces by `auto_refresh_paused`; not configurable. Manual `Rescan` exists.
- **Protection:** `disk_protected_reason` / `path_is_safe` / `app_residue_safe` / `residue_refusal` use fixed sets (`~/.hermes`, Curfew store, `/System`, app bundles, `.git`, cwd, remote access); no user-extended protection list.
- **Updates:** none. Release assets today: `Curfew-2.0.0.dmg` only; checksum is in the release body, not an asset. GitHub (`adelvillar1/curfew`) is public and unauthenticated API reads work; Gitea is private (anonymous API 403) and is a **manual mirror only** — no in-app Gitea path. In-app update checks read GitHub Releases only.
- **UI shell:** 10-item rail (Overview, Processes, Memory, Ports, Disk, Sessions, Startup, MCP, Apps, Sweep), ⌘K palette has 10 destinations, capture matrix 40 views (10 × 2 themes × 2 sizes) + modal/state controls. Rail has ~16 pt bottom slack at 1024×768; adding an 11th row needs measured spacing.
- **Release baseline:** `v2.0.0` at `4d92926`; DMG 2,797,829 B sha256 `e496045d…2ee594`; MITNC-1.0 `LICENSE`; 259 tests green.

## Model-fit check

No new sys1 decision head is warranted. Version comparison, release/asset selection, checksum/signature/bundle verification, config validation and every guard are closed deterministic code rules; the existing AI advisor stays explicit-request, advisory-only and cannot authorize any action. No per-item classification/scoring decision is added by this plan.

## Approach

Add two pure packages (`curfew.settings` and `curfew.updates`), wire settings into the existing scan/advice/app layers, add an 11th **Settings** view and an update modal, and extend the release pipeline with checksum assets. Scanning stays local; the only network paths are the explicit/opted-in update check and the existing explicit AI advice request. Nothing installs silently and nothing runs as root.

**Surface commitments:** Settings is the 11th rail item and palette destination reached through named `go_msg(.Settings)`, with Appearance, Background refresh, AI alternatives (masked key, save/clear status, TTL, clear cache), Updates (default-off auto-check, check, Download & verify, Install & relaunch), Protection, About; toggles are labeled and a static mockup is vision-read before UI code. Capture coverage is 44 views (11 nav views × night/paper × 1024/1280) plus Settings/update state captures (key saved/cleared, check errors, available, verifying, ready, installing, done, failed, protection list), each read with typed `vision_analyze` verdicts and no clipping/overlap/contrast defect. CLI `curfew updates [--check] [--json]`, `curfew settings --json` (non-secret) and `curfew advise` reflect saved settings; DESIGN, FUNCTIONAL-SPECIFICATIONS, TECHNICAL-DOCUMENTATION, `docs/features/settings-updates.md`, README, release notes and the ledger are updated; release 2.0.1 publishes DMG + `.sha256` on both remotes, installed 2.0.0 detects 2.0.1, and existing 259+ tests stay green.

## Update and install design

1. **Check (no install):** `curfew.updates` fetches the latest **stable** release from **GitHub only** (`https://api.github.com/repos/adelvillar1/curfew/releases/latest`), compares `CFBundleShortVersionString` numerically (`major.minor.patch`), ignores drafts/prereleases, and returns `UpToDate`, `Available`, or a named error (offline, rate-limited/HTTP error, malformed release, no asset). Fetch via a bounded `/usr/bin/python3 -I -c` child using stdlib urllib (same containment pattern as `curfew.advise` client; no shell, no key in argv). No Gitea endpoint, token, source setting, or fallback exists. No request is made unless the user clicks **Check now** or enables the default-off daily auto-check.
2. **Assets:** a release is installable only when it carries `Curfew-<version>.dmg` **and** `Curfew-<version>.dmg.sha256` (two assets; never parse the body for checksums). Extend the release checklist/scripts and backfill the `.sha256` asset on the existing `v2.0.0` releases on both remotes. Release notes are shown sanitized (bounded length, scheme-less text).
3. **Download + verify (explicit):** download both assets to `<store>/updates/<version>/` with a size cap and timeout; compute SHA-256 with `/usr/bin/shasum -a 256` and require equality; mount the DMG read-only with `hdiutil` (`-nobrowse -readonly -mountpoint …`), require `Curfew.app` bundle id `dev.curfew.app` and `CFBundleShortVersionString == <version>`, run `codesign --verify --deep --strict`, stage a copy under `<store>/updates/staged/…`, detach. Any mismatch refuses (`checksum mismatch`, `bundle id mismatch`, `version mismatch`, `signature failed`) and leaves the installed app untouched. Ad-hoc signature is verified structurally and labelled “ad-hoc signed, not notarized” (no Developer ID claim).
4. **Install + relaunch (explicit confirm):** preview names current version/build → target version/build, target bundle path, asset sha256, release source (`GitHub · adelvillar1/curfew`), backup path and “previous app will be restored if the swap fails”. Target is the directory of the running bundle (so `~/Applications/Curfew.app` works; `/Applications/Curfew.app` works only if writable). Guards: current/target bundle id is `dev.curfew.app`; never touch `dev.curfew.menubar` or `Curfew-legacy-0.2.1.app`; refuse if the app is running from a read-only/translocated DMG or target is not writable; no root. Swap: copy staged app to a sibling temp dir, move old app to `<store>/updates/previous/Curfew-<old version>.app` (or sibling backup), rename new into place, verify id/version/codesign, `open -n` the new app, quit old; on any failure restore the previous bundle. Log `{ts, from, to, sha256, source: "github", result}` under `<store>/updates/update-log.jsonl` (no secrets). Never auto-install; no background install.

## Settings surfaces

All config lives in `<store>/settings.json` (schema `Version: 1`, atomic write, mode 0600; no secrets inside) with an injected keyring for the one secret. Precedence for advisor values: explicit env overrides (`CURFEW_ADVISOR_*`, used by tests/stubs) > saved settings > existing env/`.hermes/.env` key fallback > built-in defaults. `curfew.settings` is pure (defaults, parse, validate/clamp, effective-config merge); keyring and file I/O sit behind injectable layers so tests never touch the real Keychain.

- **Appearance:** default theme (`night` | `paper`). Topbar toggle updates the saved default; next launch uses it. QA `CURFEW_THEME` still overrides for captures.
- **Background refresh:** `AutoRefresh` (default on) and base interval seconds (default 30, clamp 15–300; existing adaptive backoff and `auto_refresh_paused` action-surface pause stay; manual Rescan always works; changing interval resets `focus_ticks`).
- **AI alternatives (advisor):** `Enabled` (default on), provider URL (default current OpenAI-compatible endpoint), model (default `deepseek-v4.1-flash`), cache TTL days (default 7, clamp 1–30), **API key** (masked field with Save/Clear; stored only in macOS Keychain service `dev.curfew.app.advisor`, account `api-key`, via `/usr/bin/security` with the key passed without argv exposure; status shows `Saved in Keychain` / `Using environment` / `Using ~/.hermes/.env` / `No key`; key never rendered after save, never logged), effective-config status line, **Clear advisor cache** button (`<store>/advice`). Existing invariants unchanged: explicit request only, redacted payload, strict schema, advisory-only, cannot authorize restart/install.
- **Updates:** fixed release channel **GitHub (`adelvillar1/curfew`)**, shown read-only (no source selector; Gitea is never queried), `Check automatically` (default **off**; when on, at most once per 24 h on launch, toggleable), `Last checked` timestamp, current version/build, **Check now**, available-release card (version, release source `GitHub`, notes excerpt, asset name/size, checksum state, signature label) and **Download & verify** → **Install & relaunch…**; update modal preview + confirm; `Open release page` opens the GitHub release (existing open helper; no network beyond browser).
- **Protection:** extra protected paths list (absolute, no `..`, cannot be `/`, `/System`, `/usr`, `/Applications`, `/Library/Application Support/Curfew`, or `~/.hermes`; add/remove; deduped; typed path). They are treated as **Keep / never swept / never quarantined / never uninstalled** by `disk_protected_reason`, `path_is_safe`, `app_residue_safe`, `residue_refusal` and the plan/apply guards; shown in Settings with why. Changing the list invalidates any open Sweep preview (selection signature includes protection revision).
- **About:** app version + build, store/config paths, GitHub release link and MITNC-1.0 license link, **Reset settings to defaults** (keeps the Keychain key unless separately cleared; confirm).
- **Reset/validation:** invalid values clamp or fall back to defaults and are reported; unknown keys are preserved/ignored safely; settings load failures fall back to defaults with a visible note (never crash), and `--store` QA keeps everything under the TempDir.

## UI shape

Add **Settings** as the 11th rail item after Sweep (`ViewKind.Settings`, `go_msg(.Settings)`, palette 11 destinations). The view is one scrolling page using the existing night/paper tokens: section cards (Appearance, Background refresh, AI alternatives, Updates, Protection, About) with two-column field rows on wide and stacked rows at 1024×768; toggles are labeled, not color-only; the API key field is masked with a Show/Hide temporary reveal; buttons use the existing btn/disabled patterns; update states are a status card + modal (`Update available`, `Downloading`, `Verifying`, `Ready to install`, `Installing`, `Done`, `Failed`). Rail spacing must be measured so 11 rows + footer fit at 1024×768 without overlap; capture matrix extends 40 → **44 views** (11 × 2 themes × 2 sizes) plus Settings/update-modal state captures. A static mockup (`docs/plans/mockups/2026-12-24-settings-and-updates/`) is produced and vision-read before UI code (M0).

## Milestones

- **M0 — Plan surface + mockup + pure models:** settings schema/defaults/validation/merge and keyring interface in `curfew.settings`; release/version/assets/update-plan/refusal rules in `curfew.updates`; fixtures + tests; Settings/update static mockup (night/paper, 1024/1280) and vision read. No UI wiring yet.
- **M1 — Config persistence + advisor + protection wiring:** atomic 0600 settings file; Keychain keyring via `security` without argv exposure; advisor effective config (URL/model/key/TTL, clear cache); theme + refresh settings; extra protected paths in `ScanContext` and disk/uninstall/restart guards; CLI `curfew settings --json` (non-secret) and `curfew advise` honoring saved settings; tests (fake keyring, TempDir).
- **M2 — Update check + release pipeline:** GitHub release client through bounded Python child (no Gitea client); semver + stable filter + asset selection; `curfew updates [--json] [--check]`; localhost stub + fixtures; `scripts/make-dmg.sh`/release checklist emits and uploads `Curfew-<v>.dmg.sha256`; backfill `.sha256` asset on existing `v2.0.0` GitHub + Gitea releases; tests.
- **M3 — Download/verify/install:** bounded download; SHA-256; mount/read-only; bundle id/version/codesign verification; staging; exact preview + confirm; swap/backup/rollback/relaunch with injected filesystem/runner; update log; fake-app TempDir e2e; refusal tests; no real app replaced or network used in tests.
- **M4 — Settings view + update modal:** 11th nav/view + palette + shortcuts; six section cards; masked key; toggles/fields; update check/result/download/verify/install states; QA fixture hooks (read-only); 44-view capture matrix + Settings/update state captures; rail fit measured; vision reviewer clean.
- **M5 — Docs, ledger, reviewer, package/install:** DESIGN/FUNCTIONAL/TECHNICAL/feature page/README/release notes; ledger KI rows/Evidence; fresh reviewer matrix; package + install; legacy untouched.
- **M6 — Release 2.0.1:** bump app version to 2.0.1; build DMG + `.sha256`; publish release with both assets to GitHub and Gitea; verify installed 2.0.0 detects 2.0.1; owner-approved real self-update verification (backup/rollback proven) or recorded KI; final Evidence.

## Acceptance criteria

- [x] C0 `curfew.settings` defines schema v1 (theme, refresh, advisor non-secret fields, updates, protection paths), defaults matching current behaviour, validation/clamp, effective-config precedence, atomic 0600 load/save, and unknown-key/parse-failure fallbacks; pure tests cover every branch and never write outside TempDir.
- [x] C1 API key is stored/read/cleared only through the injected keyring (real implementation: macOS Keychain `dev.curfew.app.advisor`/`api-key`; key never in settings JSON, logs, output, argv, or cache); UI/status reports `Saved in Keychain` / `Using environment` / `Using ~/.hermes/.env` / `No key`; all automated tests use a fake keyring and no real key.
- [x] C2 Advisor honors saved URL/model/TTL and key precedence (explicit `CURFEW_ADVISOR_*` env > saved settings > env/`.hermes/.env` > defaults), cache TTL is enforced and Clear cache empties `<store>/advice`; app and CLI `advise` agree; explicit-only, redacted payload, strict schema, advisory-only and cannot-authorize invariants are unchanged.
- [x] C3 Configurable surfaces work: default theme persists; auto-refresh toggle + clamped base interval work with backoff/action-surface pause preserved; extra protected paths validate and are honored by disk selection/sweep, uninstall residue safety and apply guards; update preferences persist; reset restores defaults and states what it keeps.
- [x] C4 Update check queries **GitHub only** (`adelvillar1/curfew` releases), compares numeric semver against the running version, ignores drafts/prereleases, selects the stable newer release, and returns named offline/HTTP/malformed/no-asset errors; no request runs unless Check now or enabled auto-check; no Gitea request/token/source exists; tests use localhost stub + fixtures; CLI `curfew updates [--check] [--json]` works with documented exit codes.
- [x] C5 Release verification requires both `Curfew-<version>.dmg` and `Curfew-<version>.dmg.sha256`, rejects checksum mismatch, wrong bundle id, wrong version or failed `codesign --verify --deep --strict`, and leaves the installed app untouched on any refusal; release pipeline/checklist produces and uploads both assets; `v2.0.0` releases have the `.sha256` asset backfilled on both remotes.
- [x] C6 Update install is explicit preview → confirm with a backup and rollback path, swaps only `dev.curfew.app` at the running bundle location, refuses legacy `dev.curfew.menubar`/non-Curfew/read-only targets, never uses root, logs non-secret result, relaunches the new version, and is proven with a fake-app TempDir e2e + refusal tests (no real app replaced in automated tests).
- [x] C7 Settings view is the 11th rail item and palette destination (named `go_msg(.Settings)`); it has Appearance, Background refresh, AI alternatives (masked key + status/save/clear + TTL + clear cache), Updates (GitHub-only read-only channel, auto-check off default, check/status/available/notes, Download & verify, Install & relaunch), Protection, About; toggles are labeled; no clipping/overlap/contrast defect; settings mockup exists and is vision-read before UI code.
- [x] C8 Capture matrix is 44 views (11 × night/paper × 1024/1280) plus Settings/update state captures (key saved/cleared, check errors, available, verifying, ready, installing, done, failed, protection list), all read with typed vision verdicts; rail fits 11 rows + footer at 1024×768.
- [x] C9 Privacy/security: scanning stays local; the only network paths are explicit/opted-in update check and explicit advisor request; no telemetry; key never logged/shown; no silent install; no root; QA/automated runs use fixtures/TempDir/fake keyring and make no real network, Keychain or self-replace call; docs state these boundaries.
- [x] C10 CLI/docs/release: `curfew updates`, `curfew settings --json` (non-secret), and `curfew advise` reflect saved settings; DESIGN/FUNCTIONAL/TECHNICAL/`docs/features/settings-updates.md`/README/release notes updated; ledger/Evidence recorded; reviewer SHIP; 2.0.1 DMG + `.sha256` published on both remotes; installed 2.0.0 detects 2.0.1; existing 259+ tests green; package/install verified with legacy untouched.

## Verification

- **C0/C1/C2/C3:** `blood test -k settings`, `-k updates`, `-k advice`; TempDir store + fake keyring; round-trip settings JSON; clamp table; precedence table; key-absence assertions in file/logs/argv; extra-protected-path tests at `disk_protected_reason`, `path_is_safe`, `app_residue_safe`, `residue_refusal`, `plan_uninstall`, sweep preview invalidation; theme/refresh state tests.
- **C4/C5:** localhost stub serving GitHub release JSON + asset bytes (assert no Gitea request exists); semver table; error-state table; checksum corruption, wrong bundle id/version, bad signature fixtures; release-asset listing on both remotes (`gh release view`, Gitea API); assert `Curfew-2.0.0.dmg.sha256` present and matching.
- **C6:** fake `dev.curfew.app` bundles in TempDir with injected fs/runner: happy swap + relaunch, rollback on failure, refusal for legacy/non-Curfew/read-only; log line checks; no real `~/Applications/Curfew.app` touched by tests; manual/live install check only at M6 after explicit owner approval.
- **C7/C8:** build app; capture matrix script 11 views × 2 themes × 2 sizes (44) + state controls; sequential `vision_analyze` reads with typed verdicts; measure rail/footer bounds at 1024×768; verify palette `11 of 11`, `Settings` nav and key button wiring by `ui_wiring_tests`.
- **C9/C10:** source scan for secret-bearing logs/settings fields; network-off tests (no request without action); `blood check && blood test` ×2; reviewer C0–C12 matrix; `scripts/make-dmg.sh`; publish 2.0.1 to GitHub + Gitea; `gh release view` / Gitea API asset + checksum verification; installed version/build/codesign/legacy check.

## Files to be touched

- **New pure packages:** `packages/curfew.settings/{package.blood,settings.blood,keyring.blood}`, `packages/curfew.updates/{package.blood,updates.blood,client.blood,install.blood}`.
- **Advisor/model/exec:** `packages/curfew.advise/{client.blood,advisor.blood}`, `packages/curfew.model/{disk.blood,types.blood}`, `packages/curfew.exec/{plan.blood,apply.blood,fsops.blood}`, `packages/curfew.scan` context builders.
- **CLI:** `packages/curfew.cli/{main.blood,advise.blood,updates.blood,settings.blood}`, `packages/curfew.cli/package.blood`.
- **App:** `packages/curfew.app/{state.blood,views2.blood,views4.blood,draw.blood,modals.blood,load.blood,main.blood,tokens.blood,prep.blood}`, `packages/curfew.app/package.blood`.
- **Tests/fixtures:** `tests/{settings_tests,updates_tests,advice_tests,ui_wiring_tests,exec_tests,apps_tests}.blood`, `fixtures/settings/*`, `fixtures/updates/*`, goldens.
- **Scripts/docs:** `scripts/make-dmg.sh` (sha asset), `scripts/package-app.sh` (version 2.0.1 at M6), `docs/plans/mockups/2026-12-24-settings-and-updates/*`, `docs/features/settings-updates.md`, `DESIGN.md`, `FUNCTIONAL-SPECIFICATIONS.md`, `TECHNICAL-DOCUMENTATION.md`, `README.md`, `docs/releases/v2.0.1.md`, `docs/known-issues.md`, `docs/plans/2026-12-24-settings-and-updates.md`.

## Out of scope

- In-app Gitea checks, Gitea tokens/credentials, or an update-source selector — Gitea is private and remains a manual release mirror (GitHub Releases is the only in-app update channel).
- Developer ID signing / notarization; the app remains ad-hoc signed and the updater verifies structure + checksum, not a notarized publisher identity.
- Silent/background installation or automatic relaunch without an explicit confirmation; automatic update downloads before the user clicks.
- CLI self-replacement/self-update (the CLI is built from source; only the app bundle self-updates), beta/prerelease channels, delta updates, proxies/custom CAs, Windows/Linux.
- Witness daemon interval, quarantine auto-purge/retention, notification center, custom scan roots, login-item auto-start, CLI key setter (key entry is UI-only so it never lands in shell history/argv).
- Reworking existing advisor prompt/schema or any sweep/uninstall/restart safety semantics beyond honoring extra protected paths.

## Linked artifacts

- `docs/features/settings-updates.md` — new feature page: schema, precedence, key storage, update flow/verification, settings surfaces, privacy boundaries.
- `DESIGN.md` — Settings view/rail 11-item layout, token usage, update modal states/copy.
- `FUNCTIONAL-SPECIFICATIONS.md` — § Settings/config surfaces, updates/install rules, advisor config precedence/key source, protection list, QA flags, CLI `updates`/`settings`.
- `TECHNICAL-DOCUMENTATION.md` — packages `curfew.settings`/`curfew.updates`, store layout (`settings.json`, `updates/`, update log), Keychain service, network boundary, update client/verification/install swap, release assets + pipeline, nav/view/capture counts 11/44.
- `README.md` — settings/updates section, release asset list (`.sha256`), network boundary wording, test count.
- `docs/releases/v2.0.1.md` — release notes for the feature release; release checklist includes DMG + `.sha256`.
- `docs/known-issues.md` — new KI rows for anything found/left; ledger counts reconciled.
- `docs/plans/2026-12-24-settings-and-updates.md` — this plan's Evidence at close (inside Verification per convention).

## Owner decisions (resolved 2026-12-24)

1. **In-app update source: GitHub only — resolved.** Owner: “in-app update only using github, gitea is my private git instance.” The app checks `adelvillar1/curfew` GitHub Releases only; no Gitea endpoint, token, selector, or fallback. Release artifacts are still published to both remotes for manual Gitea users; the app reads GitHub only.
2. **Auto-check default: off — accepted.** Check now always works; daily auto-check is opt-in in Settings.
3. **Update trust model: SHA-256 + bundle/version + strict codesign, ad-hoc accepted — accepted.** No Developer ID/notarization; checksum from the trusted GitHub release plus TLS is the integrity chain; notarization out of scope.
4. **Extra protected paths: include — accepted.** Settings has the Protection section; guards reuse existing protections.

## Risks

- **Self-replacement while running:** swapping a bundle from the running process can fail on permissions/translocation; preview/backup/rollback + explicit refusal states must be tested with fake apps; no test may touch the real installed app.
- **Keychain access via `security`:** Keychain prompts/locked keychain can fail; keep keyring injectable and show clear error/status; never fall back to plaintext settings.
- **GitHub API dependency:** unauthenticated GitHub API has a low rate limit and can be unavailable; Check now surfaces a clear rate-limit/offline error, auto-check is default-off and at most daily, and nothing is downloaded/installed without an explicit action. No token is stored.
- **Ad-hoc trust:** checksum protects integrity but not publisher identity; release channel trust must be stated in docs/release notes.
- **Rail fit:** adding the 11th item could squeeze the footer at 1024×768; measure and adjust spacing before capture; otherwise overflow would fail C8.
- **Network boundary drift:** auto-check is opt-in and only release metadata; review/tests assert no request without explicit action/opt-in; docs must update “no network at run time” wording to name the two explicit paths.
- **Settings corruption/races:** atomic 0600 write + defaults fallback + unknown-key preservation; tests cover parse failure and concurrent-ish reload; `--store` QA isolation.

## Dependencies

- Builds on the completed `docs/plans/2026-12-23-memory-relief.md` (advisor, memory, restart) and `docs/plans/2026-12-23-startup-mcp-visibility.md`; current release `v2.0.0` at `4d92926` and both remotes are live.


## Evidence

All commands run in `/Users/alejandrodelvillar/Projects/curfew` on 2026-12-24 (CST) by Builder. Toolchain `~/.blood/bin/blood` (blood 0.0.19 #54f5e63e). Every automated run used TempDir `CURFEW_STORE` / fake keyring / fixtures or localhost stubs; no real network, Keychain, `/usr/bin/sfltool`, or installed-app replacement happened in tests.

### M0 — pure models + mockup (commit 28cacdf)

- `curfew.settings`: schema v1, validation/clamp, effective advisor precedence, keyring interface (+ fake), atomic 0600 file layer. `curfew.updates`: semver, release JSON, asset selection, checksum parse, preview/refusal, log. `workspace.blood` members 11.
- Mockup `docs/plans/mockups/2026-12-24-settings-and-updates/` produced and vision-read before UI code (10 PNG: settings night/paper × 1280×880/1024×768, update available/preview/installing/done/failed/error). Defects found in mockup and fixed before UI: 1024 rail footer below viewport (grid row/pinned footer), clipped Provider URL, ambiguous bare-dot toggles, stray rollback note in done/failed/error; re-read PASS.
- `~/.blood/bin/blood check` → `ok: check`.

### M1 — settings persistence, advisor, protection, CLI (commit e86680e)

- `tests/settings_tests.blood` 10/10; `settings_cli_e2e.py` 17/17; `advice_cli_e2e.py` 28/28.
- `blood test` → `ok listed=0 picked=283 executed=189 passed=283 failed=0` (94 cached).
- Manual: `settings --json --store $TMP` exit 0; secret not in output; `/etc` ignored with note "ignored protected path '/etc': reserved system or store path"; duplicate `/Users/x/keep/` dedupes to `/Users/x/keep`; `settings --dry-run` exit 4 "curfew settings: inventory flags do not apply".
- Key handling: Keychain service `dev.curfew.app.advisor`, account `api-key`, `/usr/bin/security` via stdin; `CURFEW_QA_KEYRING=fake` for tests.

### M2 — GitHub-only update check + release pipeline (commit b405647)

- `curfew updates --check --json --store $TMP` against localhost stub: ok/uptodate/missing_asset/prerelease/draft/malformed/rate_limited/server_error/offline named errors; exit 0/1/4 matrix; `--check` rejected on other verbs; `updates` rejects inventory flags.
- `tests/updates_client_tests.blood` (localhost stub, source scan asserting no Gitea endpoint/token/source) + `updates_cli_e2e.py` 21/21 PASS.
- `scripts/make-dmg.sh` now writes basename `.sha256` + self-check (`shasum -a 256 -c`); new `scripts/publish-release.sh` (GitHub + Gitea upload, download verify).
- v2.0.0 backfill done on both remotes: GitHub `v2.0.0` asset `Curfew-2.0.0.dmg.sha256` 83 B; Gitea release 138 asset 4 `Curfew-2.0.0.dmg.sha256` 83 B. Downloaded both: `e496045d69a6e68d1754615ddb60c8f232071700dcd92e66f53ef1d2212ee594  Curfew-2.0.0.dmg` and `shasum -a 256 -c` → `Curfew-2.0.0.dmg: OK`.

### M3 — download/verify/mount/stage/swap/rollback (commit 42d8e82)

- `tests/updates_install_tests.blood` 3/3: `verify_app` refusals (unreadable, wrong id, wrong version, bad signature), `dir_writable`, full fake-app TempDir e2e (real UDZO DMG built in TempDir, localhost asset stub → checksum → read-only mount → bundle id/version/codesign → stage → preview → swap with `LAUNCH_RECORD` → backup 2.0.0 → installed 2.0.1 verified → update log round-trip), injected swap failure restores 2.0.0, non-Ok/missing-stage/legacy refusals.
- `blood test` → 289 passed / 0 failed. `mount | grep -i curfewtest` empty after the run; `~/Applications/Curfew.app` not touched by tests.

### M4 — Settings view + update modal (commit 5252876)

- `blood check` ok; `blood test` → `ok listed=0 picked=296 executed=199 passed=296 failed=0` (97 cached).
- `blood build curfew.app.main -o build/curfew-ui` → ok (5,547,910 B). Palette 11 destinations (`Settings ⌘,`), rail 11th row `n10` with row padding 5.5 pt so 11 rows + footer fit at 1024×768.
- Captures under `~/.hermes/profiles/builder/cache/scratch/m4s/`: 44-view matrix (11 × night/paper × 1280×880/1024×768) + 24 Settings/update states + scrolled-About capture (69 PNG, `provenance.json`, `real_store_touched: false`). Sequential vision reads: direct reads (settings night 1280, settings paper 1024, settings key-saved 1280, protection list 1280, available 1280/1024, checkerror, ready 1280/1024, installing, done, failed, downloading, verifying, uptodate, overview night 1024, overview paper 1280, tall settings, scrolled About) + contact sheets for the 40 unchanged view captures and 8 state variants; verdicts in `docs/plans/mockups/2026-12-24-settings-and-updates/verdicts-2026-12-24.md` (typed PASS/FAIL per capture).
- Defects found by vision and fixed before commit: modal scrim never painted on any overlay (KI-134 — root fix in all 9 backdrops + guard test); raw epoch `Last checked` (KI-135 — `fmt_day · fmt_hm`); key placeholder wrap + real `~/.hermes/.env` read in captures (clean fixture HOME + shorter placeholders).
- `m4-state-settings-scrolled-about-night-1280x880.png` (CGEvent scroll-wheel probe) shows the About card complete (version 2.0.0 build 4d92926, store/config/updates paths, GitHub release page + Reset settings to defaults, MITNC-1.0); page scrolls.

### M5 — docs, ledger, package surface (commit 9430cad)

- Docs updated: `DESIGN.md` (§5 Settings + Settings/update modal; 11-item nav/palette/⌘,; 44-view matrix + m4s set; two network paths), `FUNCTIONAL-SPECIFICATIONS.md` (§4.11; §5 Settings; CLI verbs/JSON/exit codes; QA overrides; 11-destination keyboard; KI highlights), `TECHNICAL-DOCUMENTATION.md` (packages/deps, store additions, network boundary, 11-view shell, tests 296), `README.md` (11 views, two network paths, settings/updates CLI, store entries, 296 tests), new `docs/features/settings-updates.md`, new `docs/releases/v2.0.1.md`.
- KI ledger `docs/known-issues.md`: KI-134 fixed, KI-135 fixed, KI-136..KI-140 Low accepted/documented, totals **141 rows (KI-1..KI-141) — 52 fixed, 5 verified, 67 accepted, 17 table-only, 0 open** after M6/KI-141.
- Reviewer profile is not runnable from the Builder session: no reviewer SHIP was recorded and this plan stays `status: active` (handoff notes below).
- Package/install build with version bump happens at M6 (below); legacy untouched verified there.

### M6 — release 2.0.1 (commits ce779da, 818ee9b + docs commit)

- Version bump: `scripts/package-app.sh` VERSION 2.0.0→2.0.1, `scripts/make-dmg.sh` VERSION 2.0.0→2.0.1 (`curfew.updates.APP_VERSION` already 2.0.1).
- `sh scripts/make-dmg.sh` (after KI-141 fix, build `818ee9b`): `make-dmg: built build/Curfew-2.0.1.dmg`, volume `Curfew 2.0.1`, app `dev.curfew.app 2.0.1 (818ee9b)`, size **2,939,494 bytes**, sha256 **`cb1d69f16c97bd3f8e95484014ae93d966f005b59c272e5f02163817a50a8bce`**; `Curfew-2.0.1.dmg.sha256` 83 B (`<sha>  Curfew-2.0.1.dmg`) with script self-check `shasum -c` OK; `codesign --verify --deep --strict build/Curfew.app` OK (ad-hoc).
- KI-141 found here: the real release body (em dash) trapped `utf8_boundary` in `notes_strip_schemes` (`blood trap: utf8_boundary … at packages/curfew.updates/updates.blood:196`, exit 101). Fixed by iterating UTF-8 scalars for scheme matching; fixture body now non-ASCII + URL; regression test added; `blood test` 297/297. DMG rebuilt after the fix.
- Assets uploaded to **draft** releases on both remotes (draft = no tag created, because the Builder commits must not be pushed from this profile):
  - GitHub release id 496648555 `tag_name v2.0.1`, `draft: true`, assets `Curfew-2.0.1.dmg` 2,939,494 B + `Curfew-2.0.1.dmg.sha256` 83 B; downloaded both via API → sha `cb1d69f1…50a8bce`, `Curfew-2.0.1.dmg: OK`. Remote tags remain `v2.0.0` only.
  - Gitea release id 140 `tag_name v2.0.1`, `draft: true`, assets 7 (`Curfew-2.0.1.dmg` 2,939,494 B) + 8 (`Curfew-2.0.1.dmg.sha256` 83 B); downloaded both → same sha, `shasum -c` OK. Gitea tags remain `v2.0.0` only.
- Installed 2.0.0 detection (`build/curfew updates --check --json --store $TMP` reading the installed `~/Applications/Curfew.app` Info.plist, `CURFEW_UPDATES_API_URL` pointing at a localhost static feed built from the real 2.0.1 release metadata with `draft:false` and canonical asset URLs): `Checked: True`, `State: ok_available`, `Error: ""`, `Current: 2.0.0`, `Build: 4d92926`, `Available: True`, `Version: 2.0.1`, `AssetName: Curfew-2.0.1.dmg`, `AssetSize: 2939494`, `ShaName: Curfew-2.0.1.dmg.sha256`, `Source: github`, `HttpStatus: 200`, notes scheme-free with em dash preserved; exit 0.
- `sh scripts/package-app.sh --install`: installed `~/Applications/Curfew.app` → `dev.curfew.app`, `2.0.1`, build `818ee9b`, `codesign --verify --deep --strict` OK, binary sha256 `8cf5757c6d79c39fa97f59736a9c4ac549b993045c0e129fbb4760c6a3a7446d`. Legacy `~/Applications/Curfew-legacy-0.2.1.app` untouched before/after (`dev.curfew.menubar`, `0.2.1`, mtime `Nov 30 09:53:11 2026`, binary sha256 `f7e3d0f760336748e0e9984a3ad971f5f6df0062ad07474398b7d7642dc050ae`). Previous v2 build moved aside to `build/Curfew-prev.app`.
- Final `blood check` ok; `blood test` → `ok listed=0 picked=297 executed=204 passed=297 failed=0` (93 cached).

### Deviations / handoff notes (for Steward and the orchestrator)

- **Additional app files (additive):** Settings/update wiring lives in new `packages/curfew.app/{settings,updates_ui,views_settings}.blood` (did not put it inside the plan-listed `views2/views4/modals`); `curfew.cli/updates.blood` holds the CLI update renderer; `packages/curfew.settings` depends on `curfew.model` only (not pure-zero-dep as the table suggests).
- **Root fix beyond the plan:** all 9 modal/overlay backdrops now paint `p.scrim` (KI-134); this also dims pre-existing Startup/MCP/restart/palette/restore overlays that previously rendered undimmed.
- **QA/test hooks added:** `CURFEW_QA_KEYRING=fake|saved`, `CURFEW_QA_UPDATE`, `CURFEW_QA_APP_PATH`, `CURFEW_UPDATES_API_URL` (test/stub only), `CURFEW_VIEW=settings`; documented in §2.3/§8.4 and `docs/features/settings-updates.md`.
- **Release is a draft on both remotes, not published:** the Builder instruction is "do not push; the orchestrator will push". Draft releases carry both verified assets and `tag_name v2.0.1`, but no `v2.0.1` tag exists yet (creating it now would point at stale remote `main`). Orchestrator: push `main` with these commits, then publish the GitHub draft (`gh release edit v2.0.1 --repo adelvillar1/curfew --draft=false --verify-tag` or the web UI — publishing creates tag `v2.0.1` at the pushed head) and publish Gitea release 140 (set draft false; create tag `v2.0.1` at the pushed head if Gitea asks), then re-run `build/curfew updates --check --json` against real GitHub to see `ok_available 2.0.1`.
- **`curfew updates --check` after publish:** re-verify from the installed 2.0.1 app: it should report `ok_up_to_date`; the installed 2.0.0 variant was verified against the exact 2.0.1 release metadata via the localhost feed because `/releases/latest` does not expose drafts and no tag/publish was possible without pushing.
- **Real self-update swap not performed by Builder (KI-140):** install/swap/rollback are proven by the TempDir fake-app e2e; the installed app was updated with `scripts/package-app.sh --install` (normal install path), not through the in-app Download & verify → Install & relaunch flow. Owner/orchestrator should exercise the real in-app flow once after publishing.
- **Reviewer SHIP not recorded:** no reviewer profile run was available to Builder; plan remains `status: active`. Acceptance checkboxes C0–C10 are left for the reviewer/orchestrator; M0–M6 evidence above is the builder's proof.
- **Test count:** 297 (was 259 at plan start), not 296: the KI-141 regression test was added after the M4/M5 counts.
- **Build/machine facts:** screen height 1280×1024 clamps tall captures to 1280×1022; About card is verified by scroll capture (KI-136). `~/Applications/Curfew.app` is now 2.0.1 (`818ee9b`).

## Evidence — version correction to 2.0.1 (orchestrator, 2026-12-24)

Owner correction: “didn't I ask this to be 2.0.1”. Release version corrected from 2.1.0 to **2.0.1** everywhere: `curfew.updates.APP_VERSION`, `scripts/package-app.sh`, `scripts/make-dmg.sh`, tests/fixtures/goldens (`fixtures/updates/Curfew-2.0.1.dmg.bin`, `Curfew-2.0.1.dmg.sha256`, `release_2.0.1.json`), docs, mockup HTML, and `docs/releases/v2.0.1.md` (renamed from `v2.1.0.md`). Superseded `v2.1.0` local tag and draft releases were deleted (GitHub draft 496648555, Gitea draft 140); `v2.0.1` tag (`30490d6`, deref `a66d8d9`) pushed to both remotes.

Rebuilt at `a66d8d9`: `Curfew-2.0.1.dmg` **2,939,508 B**, sha256 **`41eb84b82d9810a52665f3d04d78502359c03295169d69d868f4e890ab2b34b2`**; `Curfew-2.0.1.dmg.sha256` 83 B; app `dev.curfew.app 2.0.1 (a66d8d9)`, binary sha256 `520675443b24e758b35ac6dfe8fb3f097c9feded12c537578e86eaf5006d2f4a`, icon `a13dbd06…f5ec92886`; `codesign --verify --deep --strict` OK (ad-hoc). `blood check` ok; `blood test` 297/297.

The M6 Evidence above records the superseded 2.1.0 draft build (`818ee9b`, sha `cb1d69f1…50a8bce`); it is retained as history. Current artifacts are the `a66d8d9` 2.0.1 build.


**Published + installed:** GitHub release `https://github.com/adelvillar1/curfew/releases/tag/v2.0.1` and Gitea release id 141, both with `Curfew-2.0.1.dmg` 2,939,508 B + `.sha256` (shasum-checked); `publish-release.sh` failed its first Gitea call (`curl -K -`) and was fixed (KI-142) before the successful run, which re-downloaded and sha-verified both remotes. Installed from the release DMG: `~/Applications/Curfew.app` **2.0.1 (`a66d8d9`)**, binary sha `520675443b24e758b35ac6dfe8fb3f097c9feded12c537578e86eaf5006d2f4a`, `codesign --verify --deep --strict` ok; previous installed 2.1.0 build kept at `build/Curfew-installed-2.1.0-prev.app`; legacy untouched. Live `curfew updates --check --json` → `State: ok_up_to_date`, `Current: 2.0.1`, `Version: 2.0.1`, `Source: github`; `blood check` ok, 297/297 tests.


## Evidence — 2.0.2: arm/pause witness from Settings (owner request, 2026-12-24)

Owner: “I should be able to start/arm this from the settings, this will be 2.0.2 but don't update the local app so that I can test the in-app update.”

- **Schema:** `WitnessSettings { Enabled: bool = false }` added as `"Witness":{"Enabled":false}` in `settings.json` schema v1 (`curfew.settings`), defaults/validate preserved; old settings without `Witness` load with it off. `settings_toggle_witness` flips the saved value; enabling queues one immediate sample and `.Tick` runs a sample every 5 ticks (15 s) while enabled and Curfew is open, independent of auto-refresh pause; `drive()` calls `do_witness_sample` (refused/cleared in fixture/QA mode), which calls `curfew.witness.run_once_at` into `<store>/witness` and refreshes `s.witness`/`s.witness_events`; `settings_reset_now` clears the flag.
- **UI:** seventh Settings card **WITNESS** between Protection and About in `views_settings.blood`: `Arm witness` / `Pause witness` button wired to `SettingsToggleWitness`, state chip (Not started / Armed · fresh sample / Stale), `witness_rail_title` + sub, saved On/Off note, sample note, help text. Tests `settings ui: seven section cards…` (now includes WITNESS + SettingsToggleWitness) and `settings ui: witness arm toggle persists, queues one sample, and pauses cleanly`; `tests/settings_tests.blood` covers default false, encode, validation, legacy parse. `blood check` ok; `blood test` **298/298**.
- **Sampling probe:** TempDir store with `settings.json` `{"Version":1,"Witness":{"Enabled":true}}`, temp HOME, built `build/curfew-ui`: `witness/20261224.jsonl` 11,566 B + `witness/ledger.json` 12,205 B written; log `scan done 3323 ms (1272 items, 98 apps)`; real `~/Library/Application Support/Curfew` untouched. No fixture/QA writes.
- **Visual:** recaptured Settings 11 views × 2 themes × 2 sizes (Settings only); tall capture shows the Witness card below the visible fold before scrolling (page scrolls; same KI-136 pattern); scrolled 1280×880 capture `docs/plans/mockups/2026-12-24-settings-and-updates/as-built-witness-card-2.0.2.png` vision-read PASS: Witness card complete (Arm witness, Not started chip/title/sub, saved Off line, help text), About complete below, no clipping/overlap/truncation.
- **Release:** version bump `2.0.2` in `curfew.updates.APP_VERSION`, `scripts/package-app.sh`, `scripts/make-dmg.sh`; commit `895e6a3`; `sh scripts/make-dmg.sh` → `Curfew-2.0.2.dmg` **3,005,455 B** sha256 **`3910e7a68cc2a37b94999871c9ff73b08ee801cf878e90d205be65adfa45dfe1`**; `Curfew-2.0.2.dmg.sha256` 83 B; app `dev.curfew.app 2.0.2 (895e6a3)`, binary sha256 `8a495ee2ebc675861f0dfd8632c9050343d0ac7593150965ce217f23fe37d226`, codesign strict OK (ad-hoc). Tag `v2.0.2` (`ce0b29d`, deref `895e6a3`) pushed to both remotes; `scripts/publish-release.sh 2.0.2 --notes-file docs/releases/v2.0.2.md` → GitHub release `https://github.com/adelvillar1/curfew/releases/tag/v2.0.2`, Gitea release id 142, DMG + `.sha256` uploaded, both remotes re-downloaded and sha-matched; docs commit `0803de1`; `git ls-remote` both tags deref `895e6a3`.
- **Local app intentionally NOT updated:** `~/Applications/Curfew.app` remains **2.0.1 (`a66d8d9`)**, verified after publication (`CFBundleShortVersionString 2.0.1`, `CFBundleVersion a66d8d9`); live `./build/curfew updates --check --json` reports `Checked:true, State:ok_available, Current:2.0.1, Build:a66d8d9, Available:true, Version:2.0.2, AssetName:Curfew-2.0.2.dmg, AssetSize:3005455, ShaName:Curfew-2.0.2.dmg.sha256, Source:github` so the owner can test Settings → Updates → Download & verify → Install & relaunch. Real self-update swap remains for the owner (KI-140).
- **Docs:** `docs/releases/v2.0.2.md`, README, DESIGN, FUNCTIONAL-SPECIFICATIONS §4.11, TECHNICAL-DOCUMENTATION, `docs/features/settings-updates.md`, mockup README + as-built capture; ledger unchanged 142 rows / 0 open (no new KI; 298 tests).


## Evidence — 2.0.2 download-feedback fix (owner report, 2026-12-24)

Owner: “the download and verify button on the in-app update doesn't seem to be doing anything.”

- **Diagnosis (real installed 2.0.1):** the click did run. The real store had `updates/2.0.2/Curfew-2.0.2.dmg` + `.dmg.sha256` and `updates/staged/Curfew-2.0.2.app` (staged plist 2.0.2) from the owner's click. Root cause: `do_update_download` succeeded (`update_busy=4`, `update_verify.ok=true`) but never requested the install preview; `update_modal_overlay` renders Ready only when `busy == 4 && pv.ok`, so the open modal stayed on the "Update available" branch with another Download & verify button — the click appeared ignored (the ready card behind the modal was hidden). Builder's fixture `ready` state set both verify and preview, so tests missed the live transition.
- **Fix (`4ab0899`):** on successful verify, `do_update_download` now calls `settings_install_ask(mut s)`; the drive loop builds `do_update_preview` and the modal advances to **Ready to install 2.0.2** with the explicit `Install & relaunch` confirm. Regression test `settings ui: successful download queues the install preview (2.0.2 download-feedback fix)` asserts the call and `want_update_preview/busy=4/modal_open`; `blood check` ok; `blood test` **299/299**.
- **Live download proof:** temporary Blood probe against real GitHub (`updates_check_live("", "2.0.1")` → `download_verify` in TempDir): `ck_state=ok_available ver=2.0.2 vr_ok=true vr_err= vr_ver=2.0.2 sig=ad-hoc signed, not notarized`; probe file removed afterwards. No install/swap run.
- **Rebuild / re-publish:** rebuilt DMG at `4ab0899`: `Curfew-2.0.2.dmg` **3,005,368 B**, sha256 **`e45b3767aedfaca1c933f4c0b25155fdc44763104d0d4a16153c259a3ca440f9`**; app `dev.curfew.app 2.0.2 (4ab0899)`, binary sha256 `5c908a15f5108e6ee91f4bce9852982b02a420bd0247270323ba3fc7788fa89a`; tag `v2.0.2` moved from `895e6a3` to `4ab0899` and force-pushed to both remotes; `scripts/publish-release.sh 2.0.2 --notes-file docs/releases/v2.0.2.md` replaced both assets (GitHub + Gitea release 142), re-downloaded and sha-matched both.
- **Local app left at 2.0.1 (`a66d8d9`) per owner request.** Its Download & verify has the old stuck-modal behavior; the owner can still finish by dismissing the modal (`Not now`) and using the Ready to install card's `Install & relaunch…` (or, cleanly, quit/reopen 2.0.1, Check now, Download & verify the replaced `4ab0899` asset, dismiss modal, then Ready card → Install & relaunch). The installed 2.0.2 build (`4ab0899`) has the fixed modal flow. Old staged `2.0.2` cache in the real store was removed so a stale pre-fix build cannot be installed; live `updates --check` from 2.0.1 now reports 2.0.2 asset size 3,005,368 B / sha256 `e45b3767…` (the fixed build).
- **Ledger:** KI-143 added (High fixed) — 143 rows, 54 fixed, 5 verified, 67 accepted, 17 table-only, 0 open; README test count 299.


## Evidence — local patched 2.0.1 for the update test (owner chicken-and-egg point, 2026-12-24)

Owner: “kind of a bit chicken and the egg problem if 2.0.1 that is running locally is not fixed how can I update to the fixed 2.0.2.”

- **Local 2.0.1 patch (not a release; branch pushed to both remotes at owner request):** branch `local/2.0.1-update-fix` based on tag `v2.0.1` (`a66d8d9`) with only the one-line KI-143 fix (`settings_install_ask(mut s)` after a successful verify) plus comment; commit `be81c07`. `blood check` ok. Built and installed with `scripts/package-app.sh --install` from a temporary worktree: `~/Applications/Curfew.app` reports **2.0.1 (`be81c07`)**, `dev.curfew.app`, codesign strict OK, binary sha256 `1f1ef0ea0da9255f817687777c12499fd779ca57c00642482036b2daa722f140` (icon unchanged `a13dbd06…`). Original installed 2.0.1 bundle backed up at `build/Curfew-installed-original-2.0.1.app`.
- **Why:** the installed 2.0.1 binary cannot otherwise advance past the stuck Update available modal; patching the same version keeps the local app at 2.0.1 while making Download & verify advance to Ready to install → Install & relaunch for the 2.0.2 update test. 2.0.2 (`4ab0899`) remains the target release and still has the fix.
- **State:** old running app quit via Apple Events and the patched 2.0.1 relaunched (pid 42954); stale staged 2.0.2 cache cleared; `./build/curfew updates --check --json` reads the installed app: `State:ok_available, Current:2.0.1, Build:be81c07, Available:true, Version:2.0.2, AssetName:Curfew-2.0.2.dmg, AssetSize:3005368, ShaName:Curfew-2.0.2.dmg.sha256, Source:github`. The local patch branch was later pushed to both remotes at owner request (`be81c07`; see closure note).


## Closure — owner acceptance (2026-12-24)

Owner: “it's working now and the witness is also working. I think we can close the any remaining open plans.”

- **Owner verification:** in-app update from the local patched 2.0.1 (`be81c07`) to **2.0.2 (`4ab0899`)** completed through the app; Witness arm/pause works from Settings. Independent checks at closure: `~/Applications/Curfew.app` is **2.0.2 (`4ab0899`)**, `codesign --verify --deep --strict` OK, `./build/curfew updates --check --json` → `State: ok_up_to_date`, Current 2.0.2, Version 2.0.2; `~/Library/Application Support/Curfew/v2/witness/20261224.jsonl` (39,388 B) + `ledger.json` (10,119 B) exist.
- **Plan closed:** status **completed**; acceptance C0–C10 checked. Reviewer profile SHIP was not run (Builder could not run it); the owner's acceptance is the closure sign-off and no SHIP is claimed/faked. All remaining open plans in `docs/plans/` are now `completed` (curfew-rewrite, memory-relief, startup-mcp-visibility, settings-and-updates).
- **Final state:** released 2.0.2 (`v2.0.2` tag at `4ab0899`; DMG 3,005,368 B sha256 `e45b3767aedfaca1c933f4c0b25155fdc44763104d0d4a16153c259a3ca440f9`; assets on GitHub + Gitea release 142); 299 tests; KI ledger **143 rows — 54 fixed, 5 verified, 67 accepted, 17 table-only, 0 open**. Local patch branch `local/2.0.1-update-fix` (`be81c07`) was pushed to GitHub and Gitea at owner request; original 2.0.1 bundle backup remains at `build/Curfew-installed-original-2.0.1.app`.


## Post-close feature — 2.0.3 rail update notice (2026-12-24)

Owner: “one more thing to add to curfew, a toast or notification on the left side rail that there is a new version of the app available.”

- **Behavior:** `update_notice_visible(s)` = `update_check.available && update_check.error == ""`; when true the left rail renders a bottom notification card above the witness footer (accent dot, `Update available`, `v<version> · Settings`, `→`; never colour-only). Hidden for up-to-date/checking/offline/errored checks. Clicking sends `OpenUpdateNotice` → `settings_open_update_notice`: switches to Settings, clears focus/palette, opens the Updates modal (or queues the Ready preview when a verified staged copy exists). No request or install is started by the notice itself. `settings_update_close` also resets busy 4 so a later notice click opens cleanly.
- **Layout:** brand gap 20→12 pt and nav gap 2→1 pt so 11 nav rows + conditional notice + four-line witness footer fit at 1024×768. Vision reads: `as-built-rail-update-toast-2.0.3-{night,paper}-1280x880.png` and `...-night-1024x768.png` — complete card, no overlap/clipping; 1024 rail fits all rows + notice + footer.
- **Tests:** `settings_ui_tests` notice visibility/error-state, click transition (Settings+modal; staged copy queues preview), source guard; `blood check` ok; `blood test` **300/300**; `updates_cli_e2e.py` 21/21.
- **Release:** version 2.0.3 in `curfew.updates.APP_VERSION`, `scripts/package-app.sh`, `scripts/make-dmg.sh`; build commit `2ee4788`; DMG `Curfew-2.0.3.dmg` **3,005,577 B** sha256 `7c8dc6e16ea2e295f834db7947e9cf0381d039f639c9a7d95be17a632809bc0e`; `.sha256` 83 B; app `dev.curfew.app 2.0.3 (2ee4788)`, binary sha `b8ec04870f63893f71d39df2595cdd3cc13c34d70c24acc1a821aed9abd6447a`. Tag `v2.0.3` at `2ee4788`; published GitHub + Gitea release id 143 (both assets re-downloaded and sha-matched); installed from DMG (`~/Applications/Curfew.app` 2.0.3 `2ee4788`, codesign ok, `updates --check` → `ok_up_to_date`); previous 2.0.2 bundle backed up at `build/Curfew-installed-2.0.2.app`. Live notice will appear on the next newer release (2.0.4+); QA `CURFEW_QA_UPDATE=available-card` captures prove the rendered card.


## Post-close fix — 2.0.4 one crescent icon everywhere (2026-12-24)

Owner: “the app icon shown on the Applications folder is the old curfew app icon but on the ribbon is the new one, we need to only use the new one everywhere.”

- **Cause:** installed `Curfew.icns` was already the new crescent (`a13dbd06…`), but `scripts/Info.plist` had `CFBundleIconFile = Curfew` (bare name); a stale old-icon build copy `build/pkgcheck/Curfew.app` (same `dev.curfew.app` id, old treemap icns `2a784c78…`) was still on disk and registered with LaunchServices/Spotlight; Finder/IconServices cached the in-place replacement.
- **Fix:** Info.plist now `CFBundleIconFile = Curfew.icns`; removed `build/pkgcheck` (and `build/CurfewM3.app`); all remaining bundle `.icns` files hash `a13dbd06…f5ec92886`; added Info.plist assertion to `ui_wiring_tests`; flushed LaunchServices/IconServices/Finder/Dock caches after install.
- **Release:** version 2.0.4 in `curfew.updates.APP_VERSION`, `scripts/package-app.sh`, `scripts/make-dmg.sh`; build commit `b11b08b`; DMG `Curfew-2.0.4.dmg` **3,005,589 B** sha256 `1ee85d78c2c0f23782921dc15a384e856843ddeebdd1405836a9b50f2bd81a37`; binary sha `0772ca6bd322a7fbb2c3d8008a5ddd7373a15a10519c7e4fc3d2e4c129e65e73`; 300 tests; release notes `docs/releases/v2.0.4.md`; KI-144.


### 2.0.4 icon follow-up — Spotlight old icon
Owner clarification: “the spotlight view of the apps shows the old icon.” Finder/Dock/NSWorkspace already returned the new crescent; Spotlight uses the user IconServices agent cache. `iconservicesagent` (PID 25120, started Dec 21 — before the icon change) held `$(getconf DARWIN_USER_CACHE_DIR)/com.apple.iconservices/store.index`; the earlier `~/Library/Caches/com.apple.iconservices.store` path did not exist. Killed `iconservicesagent` and removed `$DARWIN_USER_CACHE_DIR/com.apple.iconservices` + `com.apple.iconservicesagent`; Spotlight will rebuild from the installed `Curfew.icns` (new) on next open. README/release notes/KI-144/curfew-maintenance updated with the real cache path.
