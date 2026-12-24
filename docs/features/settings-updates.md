# Settings, in-app updates, and configurable surfaces

Feature page for the 2.0.1 release, updated for **2.0.2** (plan: `docs/plans/2026-12-24-settings-and-updates.md`,
status completed; mockup + verdicts: `docs/plans/mockups/2026-12-24-settings-and-updates/`).

## What it is

- **Settings** is the 11th rail item (⌘,, palette row 11, `go_msg(.Settings)`) with seven
  section cards on one scrolling page: **Appearance**, **Background refresh**,
  **AI alternatives (Advisor)**, **Updates**, **Protection**, **Witness**, **About**.
- **Settings file**: `<store>/settings.json` (`store` = `~/Library/Application Support/Curfew/v2`
  by default, `CURFEW_STORE` / `--store DIR` override), schema v1, mode 0600, atomic
  write, no secrets. Missing/corrupt/unknown keys fall back to defaults with a visible
  note; unknown keys are ignored.
- **In-app updates** check **GitHub releases of `adelvillar1/curfew` only** (read-only;
  no selector, no Gitea endpoint/token/fallback anywhere in app or CLI). Gitea remains a
  private manual mirror: release artifacts are still published to both remotes.

## Settings schema v1 (`curfew.settings`)

```
{
  "Version": 1,
  "Theme": "night" | "paper",
  "Refresh": { "Auto": true, "IntervalSecs": 30 },            // 15–300, clamped
  "Advisor": { "Enabled": true,
               "URL": "https://opencode.ai/inference/go/openai/v1/chat/completions",
               "Model": "deepseek-v4.1-flash",
               "TtlDays": 7 },                                // 1–30, clamped
  "Updates": { "AutoCheck": false, "LastChecked": 0 },        // auto-check default off
  "Protection": { "ExtraPaths": [] },                         // ≤64 absolute paths, ≤1024 chars
  "Witness": { "Enabled": false }                             // 2.0.2, default off
}
```

- **Theme**: saved default for the next launch; the topbar toggle updates it too.
- **Background refresh**: auto-refresh toggle + base interval (15–300 s, 15 s steps);
  adaptive backoff (30→120 s) and the action-surface pause (Sweep/Disk and any open
  preview/modal/overlay; Rescan always works) are unchanged.
- **Protection extra paths**: must be absolute, no `..`, not a reserved system/store path
  (`/System`, `/usr`, `/Library`, `/etc`, `/bin`, `/sbin`, `/var`, `/private`, `/dev`,
  the store root, the home directory itself), length ≤1024, ≤64 entries, deduped.
  Honored by disk protection reasons, sweep selection, the apply guard, and uninstall
  bundle/residue guards. Changing the list invalidates an open Sweep preview.
- **Witness (2.0.2)**: `Witness.Enabled` defaults off. The Witness card's **Arm witness**
  button starts the in-app sampler; **Pause witness** stops it while keeping existing
  ledger files. While enabled and Curfew is open, the app runs one witness tick
  immediately on Arm and then every 5 app ticks (15 s), writing the same bounded JSONL
  ledger as `curfew witness` under `<store>/witness` (7-day retention, 8 MiB/day cap).
  The rail status and Sessions/Memory panels refresh from the ledger after each sample.
  Fixture/QA mode never samples or writes a ledger. The sampler does not run when the app
  is closed; a separate `curfew witness` process is still needed for sampling while Curfew
  is not open. The card shows the state chip (Not started / Armed · fresh sample / Stale),
  `witness_rail_title` + sub-line, a saved On/Off note, the last sample note, and a help
  line; the card sits below Protection and above About (page scrolls; 2.0.2 scrolled
  capture `as-built-witness-card-2.0.2.png`).
- **Reset settings to defaults** restores every field and states it keeps the Keychain
  API key unless cleared separately.

## Advisor configuration and key storage

- Effective config precedence: explicit `CURFEW_ADVISOR_*` env (URL/model/API key) >
  saved settings (enabled/URL/model/TTL) + Keychain key > plain env
  (`OPENCODE_GO_API_KEY`) > `~/.hermes/.env` > defaults.
- The API key lives only in the injected keyring: macOS Keychain service
  `dev.curfew.app.advisor`, account `api-key` via `/usr/bin/security` (secret passed on
  stdin to `security -i`; never argv, never settings JSON, never notes/logs/output, never
  the advisor cache). Automated tests and QA use the in-memory fake keyring
  (`CURFEW_QA_KEYRING=fake`; `CURFEW_QA_KEYRING=saved` seeds a placeholder for the UI
  "key saved" state).
- Status labels: `Saved in Keychain`, `Using environment`, `Using ~/.hermes/.env`,
  `No key`; the field is a 12-dot mask with a temporary Show/Hide reveal, Save disabled
  while empty, Clear empties both Keychain and current input.
- TTL (days) bounds cached answers; `Clear advisor cache` empties `<store>/advice`. A
  disabled advisor returns `unavailable:disabled` with no request and no cache write.
- Network behaviour is unchanged: one explicit bounded `/usr/bin/python3 -I` request,
  redacted payload, strict schema, advisory only, cannot authorize any action.

## Update flow (GitHub only)

Endpoint constants (fixed, not configurable): `UPDATES_REPO = adelvillar1/curfew`,
`https://api.github.com/repos/adelvillar1/curfew/releases/latest`,
`https://github.com/adelvillar1/curfew/releases`, asset downloads only from
`https://github.com/adelvillar1/curfew/releases/download/`. No token is stored or sent.
`CURFEW_UPDATES_API_URL` is a test/stub-only endpoint override (localhost stubs), never a
settings field or UI selector.

1. **Check** (explicit Check now, or opt-in auto-check at most once per 24 h on launch):
   one metadata request through the bounded Python child (15 s timeout, 256 KiB cap, no
   retries). Numeric semver compare against the running version; drafts/pre-prereleases
   with a non-stable tag or the `prerelease`/`draft` flags are ignored; only a stable newer
   release with **both** `Curfew-<version>.dmg` and `Curfew-<version>.dmg.sha256` assets is
   offered. Named errors: `offline`, `timeout`, `rate_limited` (HTTP 403/429),
   `http_error`, `malformed`, `no_asset`. `LastChecked` is recorded on completion.
2. **Release notes** are bounded and scheme-less (URLs stripped; scheme matching iterates UTF-8 scalars so non-ASCII bodies cannot trap — KI-141) before display.
3. **Download & verify** (explicit): bounded download of the DMG + `.sha256` asset into
   `<store>/updates/<version>/`; SHA-256 must match the digest in the release asset, the
   DMG is mounted read-only with `hdiutil`, the bundle must be `dev.curfew.app` with the
   expected `CFBundleShortVersionString` and pass `codesign --verify --deep --strict`
   (ad-hoc signed; not notarized — checksum from GitHub + TLS is the integrity chain),
   then copied to `<store>/updates/staged/Curfew-<version>.app`. Any refusal
   (`checksum-mismatch`, `mount-failed`, `bundle-id-mismatch`, `version-mismatch`,
   `signature-failed`, `download-failed`, `no-sha-asset`) leaves the installed app
   untouched.
4. **Install & relaunch** (explicit confirmation): exact preview (current/target
   version + build, bundle id, path, SHA-256, source, backup path, rollback sentence), then
   the swap: backup the installed bundle to
   `<store>/updates/previous/Curfew-<old>.app`, swap in the staged bundle, verify the new
   bundle, re-open it with `/usr/bin/open -n <path>`, close the old window, append one
   non-secret line to `<store>/updates/update-log.jsonl`. A failed swap restores the
   backup (`swap-failed-restored`). Refused: legacy `dev.curfew.menubar` / non-`dev.curfew.app`
   bundles, `/Volumes/` or translocated (`/AppTranslocation/`) running locations, non-writable
   targets, missing stage. Never uses root. Nothing downloads or installs without a click.

## CLI

- `curfew settings [--json] [--store DIR]` — effective settings (non-secret):
  `Settings`, `SettingsPath`, `Store`, `KeyStatus`, `KeySource`, `AdvisorURL`,
  `AdvisorModel`, `AdvisorTTLSecs`, `Notes`. Exit 0; 4 for unrelated flags.
- `curfew updates [--check] [--json] [--store DIR]` — without `--check` prints current
  version/build + saved preferences (`State: not_checked`, no request). With `--check`
  performs one GitHub metadata check and persists `LastChecked`. JSON fields: `Checked`,
  `State` (`not_checked` | `ok_up_to_date` | `ok_available` | `error`), `Error`, `Current`,
  `Build`, `Available`, `Version`, `ReleaseName`, `ReleaseURL`, `Notes`, `AssetName`,
  `AssetSize`, `ShaName`, `HttpStatus`, `Source` ("github"), `AutoCheck`, `LastChecked`.
  Exit 0 = check completed or not checked; 1 = check failed with a named error; 4 =
  invalid flags. `--check` is rejected on other verbs.
- `curfew advise`/`scan`/`sweep`/`startup`/`restart`/`restore` honor saved settings (URL,
  model, TTL, theme is UI-only, extra protected paths).

## Privacy and security boundaries

- Scanning stays local; the **only** two network paths are the explicit/opted-in GitHub
  release check and the explicit advisor request. No telemetry, no other sockets.
- Key never in argv, settings JSON, logs, output, cache or update log; update log lines
  contain timestamp, from/to version, sha256, source and result only.
- No silent install, no auto-download, no root, no Developer ID/notarization claim.
- QA/automated runs use TempDir `CURFEW_STORE`, fake keyring, fixtures/localhost stubs;
  they never touch the real store, real Keychain, real network, `/usr/bin/sfltool`, or the
  installed app.

## QA flags (UI/capture only)

`CURFEW_VIEW=settings`; `CURFEW_QA_UPDATE=available|available-card|uptodate|checkerror|downloading|verifying|ready|installing|done|failed`
(pure fixture states: no request/download/install; install stays disabled in fixture
mode); `CURFEW_QA_APP_PATH` (fake installed bundle for capture); `CURFEW_QA_KEYRING=fake|saved`;
`CURFEW_UPDATES_API_URL` (localhost stub for CLI/tests only).

## Release assets

Both remotes carry `Curfew-<version>.dmg` **and** `Curfew-<version>.dmg.sha256`
(`<sha256>  Curfew-<version>.dmg`, writable with `shasum -a 256 -c`).
`scripts/make-dmg.sh` writes and self-checks the checksum; `scripts/publish-release.sh`
uploads both assets to GitHub (`adelvillar1/curfew`) and Gitea (private mirror) and
verifies each remote by downloading both files and comparing SHA-256. The `v2.0.0`
release has the `.sha256` asset backfilled on both remotes.

## Residual limits (documented)

- GitHub's unauthenticated API rate limit (60/h) can refuse checks; the UI shows
  `rate_limited` and auto-check is default-off/daily.
- Ad-hoc signing means checksum integrity, not publisher identity.
- Real self-update swap of the installed 2.0.1 build is for the owner/orchestrator to
  exercise; automated proof is the TempDir fake-app e2e (download → verify → mount →
  stage → preview → swap → rollback) plus the real 2.0.0 → 2.0.1 CLI detection check.
- Settings `Last checked` uses UTC (`fmt_day`/`fmt_hm`), consistent with other labels.


## Rail update notice (2.0.3)

`update_notice_visible(s)` is true only when a completed GitHub release check found a newer
stable release and `update_check.error == ""` (never for up-to-date, checking, offline or
errored states). When true, the left rail draws a bottom notification card above the
witness footer: accent dot + `Update available` + `v<version> · Settings` + `→` (text, not
colour-only). The whole row clicks `OpenUpdateNotice` (`settings_open_update_notice`):
switch to Settings, clear field focus/palette, and open the Updates modal (or queue the
Ready preview if a verified staged copy already exists). It never starts a request or
install by itself; the normal Check now / default-off auto-check drives detection. QA
capture: `CURFEW_QA_UPDATE=available-card` (`as-built-rail-update-toast-2.0.3-*.png`).
