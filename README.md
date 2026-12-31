# Curfew

![Curfew — control your unruly mac](docs/images/social-preview.png)

**Control your unruly mac.**

Curfew is a native macOS (arm64, macOS 14+) system observatory and safe cleaner for what
coding-agent sessions, background services and runaway apps leave behind. Version 2 is a
**clean-slate Blood 0.0.28 rewrite** — one native window app (`Curfew.app`, 11 views) and one
CLI (`curfew`) with JSON output and stable exit codes, no Swift/AppKit, no root, no network at
build time and exactly two explicit network paths at run time (the on-demand AI advice request
and the explicit/opted-in GitHub release check).

It covers:

- **Agent residue** — orphan/leftover processes, listening ports, launchd jobs, disk residue
  (caches, build artifacts, worktrees, session stores) and installed apps with last-used date,
  residue and uninstall.
- **Startup visibility** — user LaunchAgents, `/Library` agents/daemons, login items,
  unregistered loaded labels and Apple hidden jobs, with rules-only verdicts (`Protected`,
  `Retired app`, `Restart loop`, `Orphaned`, `Admin required`, `Disabled`, `App-managed`,
  `Normal`) and reversible user-domain actions.
- **MCP servers** — running MCP processes plus which harnesses use them (Hermes, Codex,
  Claude, OpenCode, ZCode, omp, DSH where readable), shared-server grouping, review queue,
  and quarantined uninstall/restore with config backups.
- **Memory relief** — pressure state with rule reasons, app/process/service memory snapshot,
  memory atlas, 24 h witness history and growth flags, graceful restart of an app or user
  launchd service (**no force-kill/SIGKILL**), and an explicit on-demand **AI alternatives
  advisor** (redacted payload, cached, advisory-only — it can never install or authorize a
  restart).
- **Witness ledger** — rolling ancestry and memory samples for causal attribution; arm or
  pause the in-app sampler from **Settings → Witness** (2.0.2) or run `curfew witness`.

The native window has **11 views**: Overview, Processes, **Memory**, Ports, Disk, Sessions,
**Startup**, **MCP**, Apps, Sweep, **Settings**. Every verdict, eligibility, attribution,
source, memory flag and warning comes from code rules; nothing is guessed and no action runs
without an explicit preview and confirmation. There are **two explicit network paths**: (1)
`curfew advise <app>` / the Memory inspector button — one redacted payload to the owner's
configured provider, advisory only; (2) the Settings **Updates** check / `curfew updates
--check` — a read-only GitHub Releases metadata check for `adelvillar1/curfew` (no Gitea, no
selector, no token), with downloads and installs only after explicit clicks. No telemetry.
`~/.hermes/**` runtime and cache are protected and never counted or swept. Curfew never runs
as root.

### Current release — 2.0.6

- **Tag:** `v2.0.6` at `a50dbbd`; published on GitHub and Gitea (release id 146) with `Curfew-2.0.6.dmg`
  **3,028,958 B**, SHA-256
  `01349600490b2898cf2f88be949049e01eb1946dd8411930513d96f347aa6cdf`, and
  `Curfew-2.0.6.dmg.sha256`. Ad-hoc signed, not notarized (right-click → Open on first
  launch).
- **Plasma library adoption (2.0.6):** six Plasma libraries pinned as git submodules under
  `plasma/` and wired in: `store` v0.2.0 (settings 0600 atomic write), `keyring` v0.1.0
  (generic KeyringSpec wrapper), `macproc` v0.1.0 (witness parsers), `fsmeta` v0.1.0
  (getattrlistbulk disk walk), `net` v0.2.1 (updates/advisor HTTP with 0600 secret
  header/body files + `timed_out`), `appupdate` v0.1.0 (generic AppSpec update engine).
  301 tests, CLI e2e 21/21 + 17/17 + 28/28, fresh-copy check/test, affected UI states
  vision PASS; no UI redesign, JSON shapes or key/secret rules changed.
- **Blood 0.0.28 toolchain (2.0.5):** package.lock → ui/abi/ui.*/verify v0.0.28 (`color`,
  `gpu`, `motion` added); root `package.blood` program manifest + app-hosted `curfew.main`
  CLI root wrapper; FFI `allow_ffi` edges; `ui.Size` rewrite; 12 `.pid()` notes audited as
  `Process.pid()` (no `UnixPeer` callers); 301 tests; CLI e2e 21/21 + 17/17 + 28/28; 44-cell
  UI matrix recaptured on 0.0.28 (2.07–5.47% pixel text delta, vision PASS).
- **Settings → Witness (2.0.2):** seventh Settings card; `Arm witness` enables
  `Witness.Enabled` (persisted, default off), takes one sample immediately and then samples
  every 15 s while Curfew is open; `Pause witness` stops new samples and keeps existing
  files. Same bounded ledger as `curfew witness`; updates the rail status, Sessions ancestry
  events and Memory history. Runs only while Curfew is open (run `curfew witness` separately
  for closed-app sampling).
- **In-app updater (GitHub only):** Settings → Updates → Check now → Download & verify →
  Ready to install preview → Install & relaunch; requires DMG + `.sha256` assets, checksum,
  read-only mount, bundle id/version and strict codesign; backup + rollback; non-secret
  update log. No Gitea endpoint/token/selector/fallback exists in the app or CLI; Gitea is a
  private manual mirror.
- **One crescent icon everywhere (2.0.4):** `CFBundleIconFile` now names `Curfew.icns`
  explicitly; the stale old-icon `build/pkgcheck` copy is removed; every remaining bundle's
  `Curfew.icns` is the new crescent (`a13dbd06…f5ec92886`); Finder/Dock/IconServices caches
  refreshed so Applications, Dock, rail and DMG all show the same blue crescent + white dot.
- **Rail update notice (2.0.3):** after a completed GitHub check finds a newer stable
  release, a bottom-left rail notification card shows accent dot + **Update available** +
  `v<version> · Settings` + `→` (hidden for up-to-date/checking/errored checks). Clicking it
  opens Settings → Updates modal (or the Ready preview if a verified staged copy exists);
  it never starts a request or install by itself.
- **2.0.2 fix (KI-143):** successful Download & verify now builds the install preview
  immediately, so the modal advances to **Ready to install** instead of staying on “Update
  available”.
- **2.0.1 test branch:** `local/2.0.1-update-fix` (`be81c07`, pushed to both remotes) is
  2.0.1 plus the KI-143 modal fix, kept for testing the 2.0.1 → 2.0.2 in-app update; it is
  not a release.
- **Verified:** 301 tests; KI ledger 146 rows (57 fixed, 5 verified, 67 accepted, 17
  table-only, 0 open); owner verified the 2.0.1 → 2.0.2 in-app update and Witness arm/pause.

### What's new in v2 (Blood-based rewrite)

- Rebuilt from scratch in **Blood 0.0.28** (`~/.blood/bin/blood`; upgraded from 0.0.19 on 2026-12-30; `~/.blood/toolchains/v0.0.19` kept for rollback), replacing the v1 SwiftUI
  menubar app. The v2 bundle is `~/Applications/Curfew.app`, `dev.curfew.app` **2.0.4**;
  if a legacy v1 bundle (`dev.curfew.menubar`, e.g. `Curfew-legacy-0.2.1.app`) exists on a
  host, the installer/updater never replaces it.
- **11-view native observatory** with drill-down inspectors, Startup/MCP inventories, Memory
  view, restart previews, the AI alternatives card and a **Settings** page (appearance,
  refresh, advisor key/URL/model/TTL, GitHub-only in-app updates, extra protected paths,
  **Witness arm/pause (2.0.2)**, about/reset).
- **In-app updates from GitHub Releases** (2.0.1, fixed 2.0.2 KI-143): default-off daily check, checksum + bundle
  id/version + `codesign --verify --deep --strict`, read-only mount, staged install with
  backup/rollback and a non-secret update log — nothing downloads or installs without your
  click; the app is ad-hoc signed and not notarized.
- **Safe actions everywhere:** dry-run default, preview + confirm, journal intent→outcome,
  quarantine/restore, no deletion, no root, Hermes/Curfew self protection, graceful restart
  only.
- **Witness from Settings** (2.0.2): `Arm witness` starts the in-app sampler (one sample
  immediately, then every 15 s while Curfew is open; same bounded ledger as `curfew witness`);
  `Pause witness` stops new samples and keeps existing files. Sampling stops when Curfew
  closes; `curfew witness` remains the way to sample while the app is closed.
- **Tested and audited:** **301 tests**, 9 action goldens, property/lifecycle models, the
  M4 Settings/updates matrix (44 views + 24 states; 2.0.2 Witness card and 2.0.3 rail toast captures) and
  the M5 66-capture set vision-read clean, KI ledger through KI-145 with 0 open defects;
  all plans are **completed** (settings-and-updates closed with owner acceptance; reviewer
  SHIP waived rather than claimed).
- Brand: **CURFEW — control your unruly mac** (rail top padding clears the macOS traffic
  lights; KI-125 fixed in M5e).

### Screens

| Memory | Startup | MCP |
| --- | --- | --- |
| <img src="docs/plans/mockups/2026-12-23-memory-relief/memory-night.png" width="260" alt="Memory view"> | <img src="docs/plans/mockups/2026-12-23-memory-relief/startup-night.png" width="260" alt="Startup view"> | <img src="docs/plans/mockups/2026-12-23-memory-relief/mcp-night.png" width="260" alt="MCP view"> |

![Settings — Witness card](docs/plans/mockups/2026-12-24-settings-and-updates/as-built-witness-card-2.0.2.png)

The Settings/updates release is documented in `docs/features/settings-updates.md` and its
plan/Evidence at `docs/plans/2026-12-24-settings-and-updates.md`. The memory relief work
(Memory view, restart app/service, AI alternatives advisor) is documented in `docs/features/memory-restart-advisor.md`; its plan and Evidence are in
`docs/plans/2026-12-23-memory-relief.md`. Startup/MCP are in `docs/features/startup-mcp.md`
and `docs/plans/2026-12-23-startup-mcp-visibility.md`; the Blood rewrite is in
`docs/plans/2026-12-22-curfew-rewrite.md`.

See `TECHNICAL-DOCUMENTATION.md` for the design, `docs/features/agent-residue.md` for the
residue model, and `docs/known-issues.md` for accepted limitations (0 open defects).

## Requirements

- macOS arm64, macOS 14 or later.
- **Blood 0.0.28** (`~/.blood/bin/blood`; verified `blood 0.0.28 (#43475fb3, store vintage
  #b6a0044a)`). No other compiler, no third-party C; system tools (`/bin/ps`,
  `/usr/sbin/lsof`, `/bin/launchctl`, `/usr/bin/plutil`, `/usr/bin/mdls`, `/usr/bin/git`,
  `/usr/bin/du`) are used by absolute path.
- No root; no network at build time. At run time the only network paths are the explicit AI
  advice request and the explicit/opted-in GitHub release check (no telemetry). Store packages
  (`ui`, `ui.app`, `ui.tokens`, `verify`) are pinned in `package.lock`.

## Build, test, run

```sh
BLOOD="$HOME/.blood/bin/blood"

# check + tests (301 tests; target the tests member — plasma/* submodules are workspace members too)
"$BLOOD" check
"$BLOOD" test tests
"$BLOOD" test tests -k property --seeds 0:64   # seeded property tests (path safety, totals, plan/journal)
"$BLOOD" test tests -k lifecycle               # pkg/verify sweep lifecycle model

# CLI binary
"$BLOOD" build curfew.main -o build/curfew
./build/curfew scan
./build/curfew scan --json > build/scan.json
./build/curfew --help

# app binary (window)
"$BLOOD" build curfew.app.main -o build/curfew-ui
```

Package, sign and install the app (ad-hoc signed, no root, no notarization):

```sh
sh scripts/package-app.sh --install     # builds build/Curfew.app and installs ~/Applications/Curfew.app
open -n ~/Applications/Curfew.app
```

`scripts/package-app.sh` builds the app entry, assembles the bundle (binary, `Curfew.icns`,
`Info.plist`), runs `codesign --force --deep --sign -` and verifies it, then copies to
`~/Applications/Curfew.app`. It **refuses** (exit 73) to replace the legacy v1 menubar app
(`dev.curfew.menubar`) or any non-`dev.curfew.app` bundle without `--force`; an existing v2
bundle is moved aside to `build/Curfew-prev.app` instead of deleted (KI-1). Options: `--out
DIR`, `--no-build`, `--force`. The installed v2 bundle is now **2.0.6 (`a50dbbd`)**; previous 2.0.5 remains at
`~/Library/Application Support/Curfew/v2/updates/previous/Curfew-2.0.5.app` and older bundles
in `build/` for rollback. `scripts/make-icon.py build/Curfew.iconset scripts/Curfew.icns`
regenerates `scripts/Curfew.icns` from the same crescent+dot geometry as the in-app rail logo
(`paint_logo`), and `scripts/Info.plist` names it explicitly (`CFBundleIconFile = Curfew.icns`).
Only the new crescent icon is used anywhere: all bundle copies share SHA-256 `a13dbd06…f5ec92886`
and the stale old-icon `build/pkgcheck` copy was removed (KI-144). If Finder or Spotlight ever shows a stale
icon after an in-place replacement, unregister/refresh with `lsregister -f -R ~/Applications/Curfew.app`,
remove the **user IconServices cache** (`$(getconf DARWIN_USER_CACHE_DIR)/com.apple.iconservices/store.index`),
kill the user `iconservicesagent` (`killall -9 iconservicesagent`), and restart Finder/Dock.
Spotlight resolves app icons through that user `iconservicesagent` cache (the old icon was
still in `store.index` from before the icon change); deleting `~/Library/Caches/com.apple.iconservices.store`
does nothing because that path does not exist — the real cache is under `getconf DARWIN_USER_CACHE_DIR`.

**Blood 0.0.28 workspace layout:** the workspace root has the program-root `package.blood`
(`entry: curfew.app.main`, FFI symbols) and the app member hosts both program entries:
`curfew.app.main` (the window) and `curfew.main` (`packages/curfew.app/cli_root.blood`, a thin
root wrapper that calls `curfew.cli.cli_main()`). This is required by 0.0.28's rule that a
non-root member `main` cannot carry `needs`; the CLI package is a library (`curfew.cli`) with
no `entry`. Build both from the root:

```sh
~/.blood/bin/blood build curfew.main -o build/curfew
~/.blood/bin/blood build curfew.app.main -o build/curfew-ui
```

Cut a distributable DMG (builds + signs the app, stages it with an `/Applications` symlink,
mounts the image read-only to verify it, writes the `.sha256`):

```sh
sh scripts/make-dmg.sh                  # build/Curfew-2.0.6.dmg (+ .sha256)
```

Releases: [GitHub](https://github.com/adelvillar1/curfew/releases) ·
[Gitea](https://gitea-gitea.opsh.io/synapticmomentum/curfew/releases) — see
`docs/releases/v2.0.6.md` (and `v2.0.5.md`, `v2.0.4.md`, `v2.0.3.md`, `v2.0.2.md`, `v2.0.1.md`, `v2.0.0.md`) for install notes (ad-hoc signed,
not notarized: right-click → Open on first launch). `scripts/publish-release.sh <version>
--notes-file docs/releases/v<version>.md` uploads the DMG + `.sha256` to both remotes and
re-downloads/verifies them; the app updater reads **GitHub only**.

## CLI quick reference

```
curfew scan [--json] [--fixtures DIR] [--fresh] [--store DIR]
curfew why [name] [--pid N]... [--port N]... [--file PATH]... [--app NAME]... [--exact]
           [--short|--tree|--warnings] [--json] [--fixtures DIR] [--store DIR]
curfew apps [--json] [--fixtures DIR] [--fresh] [--store DIR]
curfew memory [--json] [--top N] [--fixtures DIR] [--store DIR]
curfew startup [--json] [--user|--system|--login|--review|--running] [--fixtures DIR] [--store DIR]
curfew startup disable|enable|quarantine <label> [--dry-run|--yes] [--json] [--store DIR]
curfew startup login-remove <name> [--dry-run|--yes] [--json] [--store DIR]
curfew startup restore <journal-id|qid> [--dry-run|--yes] [--json] [--store DIR]
curfew mcp [--json] [--running|--review|--idle] [--fixtures DIR] [--store DIR]
curfew mcp uninstall <server> [--from harness]... [--all] [--stop] [--quarantine-install]
                            [--dry-run|--yes] [--json] [--store DIR]
curfew mcp restore <qid|mcp:uninstall:<qid>> [--dry-run|--yes] [--json] [--store DIR]
curfew restart app <bundle|name|path> [--dry-run|--yes] [--json] [--store DIR]
curfew restart service <label> [--dry-run|--yes] [--json] [--store DIR]
curfew advise <app> [--json] [--refresh] [--store DIR]
curfew all [--listening] [--source launchd|shell|ssh|cron|supervisor|init|unknown]...
           [--since 1h|30m|2d|EPOCH] [--parent PID]... [--warnings]
           [--summary] [--short|--tree] [--json] [--fixtures DIR] [--store DIR]
curfew sweep [--dry-run|--yes] [--json] [--fixtures DIR] [--id ID]... [--app NAME]... [--store DIR]
curfew restore <id> [--json] [--store DIR]
curfew witness [--interval SECS] [--once] [--json] [--store DIR]
```

- `scan` — read-only scan (processes, ports, launchd, disk, worktrees, sessions, apps,
  witness). `--fresh` forces a full disk walk (otherwise a root unchanged in its own mtime
  inside a 120 s TTL is reused from `~/Library/Application Support/Curfew/scan-cache.json`,
  KI-13). Exit 0 complete, 1 incomplete, 4 usage, 5 fixture corpus unreadable.
- `why` — "why does this exist?": ancestry chain, source, launchd metadata, warnings, file
  holders. `--file PATH` lists **every** holder (`Holders`: pid, process, command, source,
  verdict) and is never ambiguous — the report describes the first holder and the exit code
  is that holder's normal rules (0/1/3/6). `--app NAME` matches case-insensitively and skips
  `.appex` extension helpers unless the target names one. Exit precedence 5 > 4 > 2 > 3 > 1 > 6 > 0 (KI-40).
- `apps` — installed apps: name, bundle id, version, last-used label (Spotlight date, or `Active <date>` from app-data activity; otherwise `No usage data` — never guessed), bundle
  /residue/total bytes, state and running/protected flags; `--json` =
  `{Apps, Count, Total, BundleBytes, ResidueBytes, Errors, Notes}`. Runs the same scan as
  `curfew scan` (bytes come from the disk walk). Exit 0 complete, 1 incomplete, 4 usage.
- `startup` — read-only startup inventory: user LaunchAgents, `/Library/LaunchAgents`,
  `/Library/LaunchDaemons`, System Events login items, unregistered loaded labels; Apple
  `/System` jobs counted and hidden. Filters `--user|--system|--login|--review|--running`.
  `--json` = `StartupDoc` (`fixtures/startup_contract.golden`). Exit 0 clean, 1 review items
  or collector errors, 2 no matches, 4 usage/unknown filter, 5 fixture dir missing.
- `startup disable|enable|quarantine <label>` / `login-remove <name>` / `restore <id>` —
  **dry-run by default**: prints the exact plan (commands, warnings, notes, reversibility) and
  writes nothing; `--yes` applies under the journal (intent → act → verify → outcome). User
  agents only; Apple/Hermes/Curfew self/ancestor, `/Library` (`Admin required`), unregistered
  labels and symlink escapes refuse before any command runs. Exit 0 dry-run/ok, 1 failed,
  2 not-found, 3 Apple-event/permission denied, 4 refusal/conflict/invalid, 5 journal
  unreadable, 6 unregistered (inspect only).
- `mcp` — read-only MCP server inventory with harness attribution (configured + observed
  parent), config entries per harness, review queue, install source; `--json` = `McpDoc`
  (`fixtures/mcp_contract.golden`). Filters `--running|--review|--idle`. `Configured idle` is
  never called unused. Exit 0 clean, 1 review items or collector errors, 2 no matches,
  4 usage/unknown filter, 5 fixture dir missing.
- `mcp uninstall <server> [--from harness]... [--all] [--stop] [--quarantine-install]` —
  **dry-run by default**; the preview names the selected config entries, backup paths (0600
  in a 0700 quarantine dir), the pids that will get SIGTERM (identity re-checked, no SIGKILL,
  no harness restart), the shared-harness warning and the install-dir opt-in. `--yes` applies:
  whole-file config backup → guarded entry removal (Hermes YAML, Codex TOML, OpenCode/Claude/
  omp/ZCode JSON) → re-parse + validate → SIGTERM → ≤5 s wait → journal outcome. A shared
  server with no selector refuses `refused:select-harness` (exit 4). `mcp restore <qid>`
  verifies each config hash before writing and is a no-op the second time. Exit 0
  preview/applied/verified/already-restored, 1 partial/failed, 2 not-found, 3 permission,
  4 other refusal/conflict, 5 journal/quarantine IO.
- `memory` — read-only memory snapshot: total RAM / page size, pressure state
  (`green`/`amber`/`red` + the rule reason), swap (used/total/free), `vm_stat` bytes,
  per-app summed RSS/procs/oldest with `mem.*` review flags and a restart path
  (`app:<bundle>` / `service:<label>` / none), top processes and launchd user-service
  rows. `--top N` is `1..200` (default 10) and caps `Apps`, `Processes` and `Services`
  rows; totals/exit verdict cover the full capture. `History` reads the witness memory
  samples from the last 24 h (`<store>/witness`, or `<DIR>/witness_samples.jsonl` with
  `--fixtures DIR`): `Available`/`Ready`/`Samples`/`SpanSecs`/`LatestAgeSecs`/`Note`;
  `mem.growing` requires ≥ 3 observations over ≥ 1800 s and never appears without
  history. App totals are **summed RSS** (shared pages counted per process — not
  physical memory). Exit 0 green, no flag, no collector error; 1 amber/red, any `mem.*`
  flag in the full set, or a collector error; 2 no processes captured; 4 usage;
  5 fixture dir missing. JSON = `MemoryDoc` (`fixtures/memory_contract.golden`,
  `fixtures/memory_history_contract.golden`). Writes nothing.
- `restart app <bundle|name|path>` / `restart service <label>` — **dry-run by default**
  (prints the exact plan, writes no journal; `--yes` applies): preview → journal
  intent → act → verify → journal outcome. **App:** preview names bundle id, path,
  version, PIDs, process count, summed RSS, oldest age, the unsaved-work warning and
  the exact commands; apply runs `osascript … quit`, polls up to 8 s for every old PID
  to leave, then `open -a "<bundle path>"` and polls up to 10 s for a new PID, then a
  best-effort RSS sample after 3 s. **Service:** `launchctl kickstart -k
  gui/<uid>/<label>` for a running user-domain job, polled up to 8 s. **Graceful only:
  no SIGKILL, no force-kill fallback** — if the app/service is still running the
  outcome is `refused:still-running` and it is left alone; an Automation/Apple Events
  denial is `refused:apple-event-denied` (app untouched); an open/quit/kickstart
  failure or no new PID is `failed:*` (never claimed as restarted). Guards run before
  any command: Curfew self, its ancestor chain, `/System/Applications` & Apple UI apps
  (`refused:protected-system` / `protected-apple`), `com.apple.*` / `ai.hermes.*` /
  `com.nousresearch.hermes*` / `dev.curfew.*` (`refused:protected-hermes` /
  `protected-curfew-self`), app-managed `application.*` jobs (`refused:app-managed`),
  bundles without a readable CFBundleIdentifier (`refused:no-bundle-id`), missing or
  non-running targets (`refused:not-found` / `not-running` / `identity-mismatch`),
  ambiguous matches, root targets and path escapes. A Hermes **app** is allowed only
  when it is not an ancestor of Curfew and always carries the warning that quitting
  ends the Hermes session and that `ai.hermes.gateway` is never restarted; in normal
  agent-launched Curfew it is an ancestor (`refused:protected-ancestor`). Not
  reversible: `QID: ""`, `Reversible: false`, no restore entry. Exit 0 dry-run preview
  or verified apply, 1 `failed:*`, 2 `refused:not-found`, 3 `refused:apple-event-denied`
  / `refused:permission-denied`, 4 any other refusal (incl. `--dry-run --yes`),
  5 `refused:snapshot-unavailable` / journal failures. JSON = `RestartActionDoc`
  (`fixtures/restart_{app_preview,service_preview,refused}.golden`).
- `advise <app> [--json] [--refresh] [--store DIR]` — the **explicit, on-demand** AI
  alternatives request (one of the two network paths; never called by a scan, witness tick,
  restart, app launch or timer). It honors saved settings URL/model/TTL and key precedence
  (explicit `CURFEW_ADVISOR_*` env > saved settings + Keychain key > env/`~/.hermes/.env`). Sends one redacted payload —
  app name, bundle id, version, arch, memory stats/flags, top process **names** + RSS,
  RAM, macOS major version and installed app names + bundle ids — to the owner's
  configured OpenAI-compatible provider (`OPENCODE_GO_API_KEY` from the environment or
  `~/.hermes/.env`; default model `deepseek-v4.1-flash`, override
  `CURFEW_ADVISOR_MODEL`; 20 s cap). **Never sent:** paths, usernames, hostname,
  command lines, environment, files, config or secrets. The reply is strict JSON,
  re-validated; `Installed`/`System` kinds are re-derived from this Mac, never trusted
  from the model. Results are cached for 7 days under `<store>/advice/<sha256>.json`
  (`--refresh` bypasses and rewrites); errors never write a cache entry. Output is
  `{App, BundleID, GeneratedAt, Model, Cached, Alternatives[{Name, Kind, Installed,
  Why, Tradeoff, Confidence}], Note, Error}`; human lines say `AI suggestion ·
  advisory, not a benchmark` and `no install action, no settings change, no restart:
  suggestions are narrative only and rules stay authoritative`. No install button, no
  URL, no command, no restart authority — rules stay authoritative. Missing key or
  offline/timeout/HTTP error → `unavailable:*` (no alternatives fabricated); bad reply
  → `error:bad-shape`; exit 0 answer (fresh or cached), 2 target not a running app
  (nothing sent), 4 usage/ambiguous target, 5 provider failure. Transport is a bounded
  `/usr/bin/python3` stdlib-urllib child (KI-121: a host without Command Line Tools
  degrades to `unavailable`; the key is passed only in the child's environment, the
  payload only on stdin, and neither is ever printed, cached or journalled).
- `all` — filter/group all processes by source, warnings, age, parent, listening; `--summary`,
  `--tree`, `--short`, `--json`. Exit precedence 5 > 4 > 2 > 3 > 1 > 6 > 0.
- `sweep` — dry-run by default (prints the plan, writes nothing). `--yes` applies with
  journal-before-act: reap guard-approved orphans (identity re-checked at signal time),
  reclaim Clear-now/Regenerable items, quarantine explicit `--id` Review items, uninstall
  explicit `--app` (bundle + certain residue → quarantine). Exit 0 ok, 1 failed/incomplete,
  4 refusal/invalid, 5 journal unreadable.
- `restore <id>` — returns every path of a quarantine entry; second restore is a no-op;
  occupied destination is a conflict. Exit 2 not found, 4 conflict/refused, 5 unreadable
  journal.
- `witness` — read-only rolling ancestry sampler, one sample per tick (default 15 s),
  JSONL under `~/Library/Application Support/Curfew/v2/witness/`. `--once` one tick;
  `--json` requires `--once`.
- `settings [--json] [--store DIR]` — effective settings (non-secret): theme, refresh,
  advisor enabled/URL/model/TTL, key status + source, updates, extra protected paths, notes.
- `updates [--check] [--json] [--store DIR]` — GitHub-only release check (`adelvillar1/curfew`).
  Without `--check`: current version/build + saved preferences, no request. With `--check`:
  one metadata request, `LastChecked` recorded; exit 0 checked/not-checked, 1 named error,
  4 invalid flags; JSON `UpdatesDoc`; no token, no Gitea.

`--fixtures DIR` runs against a fixture corpus for tests/goldens. `--store DIR` overrides the
store root (journal/quarantine/witness) for tests/QA (KI-27); on `scan`/`why`/`all`/`apps` it
also points the witness ledger at `<DIR>/witness` (what `curfew witness --store DIR` writes)
and the rescan cache at `<DIR>/scan-cache.json`, so a QA TempDir never touches the real store
(KI-47); `memory --store DIR` reads history from `<DIR>/witness`, `restart --store DIR`
selects the journal root, and `advise --store DIR` the advice cache (`<DIR>/advice/`).
`--env` is intentionally not
supported. `why`/`all`/`witness` reject mutation flags; `scan`/`sweep` reject query flags
(exit 4). `restart` rejects every inventory/selection flag and `advise` rejects every
inventory/mutation flag (exit 4); `memory` accepts only its own `--top`.

## $HOME store

- `~/Library/Application Support/Curfew/v2/journal.jsonl` — append-only intent/outcome log
  (paths/pids only, never file contents). Startup, MCP and restart actions journal here too
  (`startup:<verb>:<target>`, `mcp:uninstall:<qid>`, `mcp:restore:<qid>`,
  `restart:app:<bundle>`, `restart:service:<label>`).
- `~/Library/Application Support/Curfew/v2/quarantine/<date>/<qid>/` — moved payload +
  `manifest.json` (+ `restored` marker after restore).
- `~/Library/Application Support/Curfew/v2/mcp-quarantine/<date>/<qid>/` — MCP config backups
  (whole files, 0600, in 0700 dirs) + optional moved install dir + `mcp.json` + `restored`
  marker. Deliberately separate from the sweep `quarantine/` tree so `curfew restore <qid>`
  cannot touch an MCP entry.
- `~/Library/Application Support/Curfew/v2/witness/` — `YYYYMMDD.jsonl` samples and
  `ledger.json` (7-day rolling retention, 8 MiB/day cap). Since memory M1 each tick appends
  the ancestry sample plus one `kind:"memory"` record (top 12 apps / top 12 processes by
  RSS, `free_pct`, swap, `capture_ms`; no paths/commands) to the same day file; readers
  filter by `kind` (KI-105).
- `~/Library/Application Support/Curfew/v2/advice/<sha256>.json` — advisor cache entries
  (7-day TTL, bucketed key; model output + `GeneratedAt`/`Model`; errors are never cached).
  Written only by an explicit `curfew advise` / card request; contains no key or payload.
- `~/Library/Application Support/Curfew/v2/settings.json` — settings schema v1 (0600, atomic,
  no secrets; theme, refresh, advisor URL/model/TTL/enabled, updates preference + last
  checked, extra protected paths, `Witness.Enabled`).
- `~/Library/Application Support/Curfew/v2/updates/` — downloaded DMG + `.sha256`,
  `staged/`, `previous/` backup, `update-log.jsonl` (non-secret result lines).
- `~/Library/Application Support/Curfew/scan-cache.json` — rescan cache written after a
  complete scan.

## Repository layout

```
workspace.blood, package.lock
packages/curfew.model    pure rules: source taxonomy, why-chain, process/port/disk/app
                         verdicts, warnings, totals, why/all documents, sanitizer,
                         startup (verdict precedence, fields), mcp (status precedence,
                         attribution), memory (pressure/formula constants, thresholds,
                         mem.* flags, history/trend rules, view/atlas helpers),
                         palette (11-item nav + ⌘K entries)
packages/curfew.scan     read-only collectors: ps/lsof/launchctl/plutil/mdls/git/du, bulk
                         getattrlistbulk walker, rescan cache, apps, sessions, worktrees,
                         witness bridge, light why/all collector, startup (plists/launchctl/
                         login items), mcp (processes/ancestry/config readers), mcp_edit
                         (YAML/TOML/JSON entry adapters), memory (sysctl/memory_pressure/
                         vm_stat/ps/launchctl collector + parsers) and mem_history (24 h
                         witness memory reader)
packages/curfew.memory   pure memory facts/rules: pressure state + reasons, mem.* flags,
                         growth over history, History contract, atlas/view helpers
packages/curfew.exec     plan, journal, fsops, reap, quarantine, apply/restore, driver,
                         startup_actions (disable/enable/quarantine/login-remove/restore),
                         mcp_actions (uninstall/restore, config quarantine, SIGTERM stop),
                         restart (guards, preview plan, graceful quit/open + kickstart,
                         verify, journal)
packages/curfew.settings settings schema v1: defaults, validation/clamp, effective advisor
                         precedence, extra protection path rules, atomic 0600 file layer,
                         injected keyring (Keychain via /usr/bin/security, fake for tests)
packages/curfew.updates  GitHub-only update model: semver, release JSON, asset selection,
                         checksum, preview/refusal, log, bounded python3 metadata/download
                         client, mount + verify + stage + swap/backup/rollback
packages/curfew.advise   explicit AI alternatives advisor: redacted payload, strict reply
                         schema, installed/system tagging, cache TTL, bounded python3
                         stdlib-urllib transport (one of the two network paths)
packages/curfew.witness  rolling ancestry + bounded memory sampler, ledger (pure ledger)
packages/curfew.cli      CLI verbs, JSON contract, sanitized renderers (memory, restart,
                         advise)
packages/curfew.app      pkg/ui window, 11 views (incl. Memory, Settings), inspectors,
                         Startup/MCP/restart/update modals, AI alternatives card, settings
                         view, QA overrides
tests/                   34 *.blood files (32 *_tests.blood + helpers/package), 301 tests
                         (rules, disk, apps, collector, exec, mcp, mcp_exec, startup,
                         startup_exec, startup_mcp_view, memory, memory_view, tile_label,
                         restart, advice, palette, settings, settings_ui, updates,
                         updates_client, updates_install, action_golden, property, lifecycle,
                         why, all, sanitize, witness, golden, ui_wiring) + cli_failure_e2e.py,
                         advice_cli_e2e.py, settings_cli_e2e.py, updates_cli_e2e.py
fixtures/                corpora + golden JSON contracts (scan, why, all, apps, startup,
                         mcp, action docs, memory + memory history, advice stub/responses
                         + advice contract, restart preview/refused)
scripts/                 package-app.sh, make-dmg.sh, publish-release.sh, Info.plist, Curfew.icns, make-icon.py
docs/                    plans/ (rewrite, memory-relief, startup-mcp-visibility,
                         settings-and-updates — all completed, mockups), releases/,
                         features/ (incl. settings-updates.md), known-issues.md
spike/                   M0 probes (reference only)
```

## Safety model (summary)

- **Preview is the contract.** Every action (sweep, app uninstall, restore, startup
  disable/enable/quarantine/login-remove/restore, MCP uninstall/restore, restart app/service)
  prints the exact plan first and acts only on that plan after explicit confirmation; the CLI
  is dry-run by default (`--yes` applies) and the app opens a modal whose confirm button
  applies only the previewed doc. A changed selection invalidates the preview. A restart is
  **not reversible**: `QID` is empty and `Reversible` is false — there is no restore entry.
- **Journal before act.** `intent` is appended before anything moves, `outcome` + `verified`
  after; an unreadable journal stops the action (`journal-unreadable`). Restart actions
  journal the same way (`restart:app:<bundle>` / `restart:service:<label>`); a guard refusal
  runs no command and writes no journal line; a dry-run writes nothing.
- **Nothing is deleted.** Files are moved to a dated quarantine with a manifest and are
  restorable; an occupied restore destination is a conflict, never an overwrite. A restart
  only quits and reopens, or kickstarts a user job — it deletes and uninstalls nothing.
- **Graceful restarts only, guarded.** Restart app uses `osascript quit` (Apple Events) and
  polls 8 s, then `open -a` and polls 10 s; restart service uses `launchctl kickstart -k` on a
  user-domain job. There is **no SIGKILL and no force-kill fallback**: if the target is still
  running the outcome is `refused:still-running` and nothing further happens; an
  Automation/TCC denial is `refused:apple-event-denied` and the app is untouched. Guards run
  before any command: Curfew itself, its ancestor chain, `/System/Applications` and Apple UI
  apps (`com.apple.*`), Hermes (`ai.hermes.*` / `com.nousresearch.hermes*`), app-managed
  `application.*` jobs, bundles without a readable bundle id, standalone processes, and
  non-running/unknown/ambiguous/root targets. Hermes is protected in normal use (Curfew runs
  under an agent in its ancestor chain → `refused:protected-ancestor`); the Memory view marks
  it `Protected` and offers no button.
- **Rules-only, with two explicit network paths.** `/Library` jobs and Apple jobs are
  inspect only; `~/.hermes` runtime/cache and the Curfew store are protected; Startup/MCP/
  Memory verdicts, pressure states, flags and restart guards come from code rules — no
  model output can authorize an action. The two network paths are: (1) the explicit,
  on-demand `curfew advise <app>` / Memory inspector button — one redacted payload to the
  owner's configured provider, **advisory** only, no install button/settings change/restart
  authority, never called by a scan, witness tick, restart or timer; missing key/offline/
  provider error → `unavailable` (nothing fabricated); and (2) the Settings **Updates**
  check / `curfew updates --check` — GitHub Releases metadata for `adelvillar1/curfew` only
  when the user clicks Check now or opts into the default-off daily check; asset downloads
  and install happen only after explicit clicks. No telemetry, no Gitea requests/tokens.
- **Secrets never leave.** MCP config readers emit names, command paths, redacted args and URL
  hosts only; backups are 0600 in 0700 dirs and are never printed. The advisor never sends
  paths, usernames, hostname, command lines, environment, files, config or secrets; its API
  key is passed only through the transport child's environment and is never printed, cached,
  journalled or logged.

## Docs

- `DESIGN.md` — cool graphite/cobalt design system, night/paper tokens, layout, **11 views**
  (incl. Memory, Startup, MCP and Settings) + restart, advice, update and Settings/Witness
  cards, states, a11y, capture matrix (11-view shell: 44 views + Settings/update states,
  each vision-read).
- `FUNCTIONAL-SPECIFICATIONS.md` — install/first run, scan/verdict rules, Startup/MCP rules
  and actions/guards, memory facts/rules/history, restart app/service actions/guards,
  AI-alternatives advisor, view behavior, sweep/restore/witness, CLI, states, limits.
- `TECHNICAL-DOCUMENTATION.md` — toolchain, packages, collectors, rules, journal/execution,
  Startup/MCP exec layers, memory model/collector/witness history, restart exec layer,
  advisor/transport/cache, witness, CLI/JSON contract, exit codes, UI/packaging, tests.
- `docs/features/agent-residue.md` — problem, use cases, views, rules, evidence, scope.
- `docs/features/startup-mcp.md` — Startup + MCP guide: what the views show, reading
  verdicts/status, the safe actions and refusals, BTM/login items gap, privacy, limits.
- `docs/features/memory-restart-advisor.md` — Memory view, restart app/service and the
  AI-alternatives advisor: pressure state, metrics, atlas, history/flags, preview and
  graceful restart, refusals, privacy, advisor request/cache/states, limits.
- `docs/plans/2026-12-22-curfew-rewrite-spec.md` — product/architecture/UI specification.
- `docs/plans/2026-12-22-curfew-rewrite.md` — plan with per-milestone Evidence (M0–M5b2a).
- `docs/plans/2026-12-23-startup-mcp-visibility.md` — Startup/MCP plan with Evidence
  (N0–N4, N5a) and the recorded model-fit review.
- `docs/plans/2026-12-23-memory-relief.md` — Memory view, restart app/service and
  AI-alternatives advisor plan, **completed 2026-12-24** (Evidence M0–M5e: reviewer
  SHIP, 40/40 views + 26/26 controls audited, M5e owner fix + repackage, `~/Applications/Curfew.app` installed).
- `docs/images/social-preview.png` — 1280×640 repo hero / social preview: new crescent
  icon, current 11-view UI (2.0.4, sanitized studio host), updated copy; `docs/images/README.md`
  records dimensions, hash and regeneration notes.
- `docs/features/settings-updates.md` — Settings page (seven cards incl. Witness), config
  schema/precedence, Keychain key storage, GitHub-only updater flow, protection paths,
  release pipeline and privacy boundaries.
- `docs/plans/2026-12-24-settings-and-updates.md` — Settings, in-app updates and Witness
  plan, **completed 2026-12-24** (Evidence M0–M6, 2.0.2 rebuild and download-feedback fix
  KI-143, owner acceptance; reviewer SHIP waived).
- `docs/releases/v2.0.6.md`, `v2.0.5.md`, `v2.0.4.md`, `v2.0.3.md`, `v2.0.2.md`, `v2.0.1.md`, `v2.0.0.md` — release notes and asset checksums.
- `docs/known-issues.md` — KI ledger (**146 rows through KI-146; 57 fixed, 5 verified,
  67 accepted, 17 table-only, 0 open**).
- `docs/plans/mockups/2026-12-22-curfew-rewrite/`,
  `docs/plans/mockups/2026-12-23-memory-relief/` and
  `docs/plans/mockups/2026-12-24-settings-and-updates/` — approved mockup/tokens/PNGs and
  the 2.0.2 as-built Witness card capture and 2.0.3 rail-toast captures (night/paper 1280×880, night 1024×768).

## QA / test-store caveat

The app honours capture/QA environment overrides: `CURFEW_THEME=paper`,
`CURFEW_VIEW=overview|processes|memory|ports|disk|sessions|startup|mcp|apps|sweep|settings`,
`CURFEW_DRILL=<bucket>`, `CURFEW_SIZE=<W>x<H>`, plus `CURFEW_FIXTURES` (fixture corpus +
`fixtures/startup` + `fixtures/mcp` + `fixtures/memory`), `CURFEW_STORE` (store root),
`CURFEW_STARTUP_FIXTURES`, `CURFEW_MCP_FIXTURES`, `CURFEW_MEMORY_FIXTURES`,
`CURFEW_MEMORY_HISTORY` (`none` or a whitelisted `fixtures/memory/history/<case>.jsonl`
case), `CURFEW_ADVICE_FIXTURES` and `CURFEW_QA_MCP_HOME` (a seeded TempDir home so MCP previews never read the host `$HOME`/`/Applications`), `CURFEW_QA_PREVIEW` (from any view: lands on Sweep with the exact preview built), `CURFEW_QA_LIVE_PREVIEW` (read-only live QA: after the first real scan, run PreviewSweep on the real selection and build the preview; no apply flags are honoured outside fixture mode) and `CURFEW_QA_DISK_INSPECT` (opens the Disk `Inspected path` overlay). The `CURFEW_QA_*` scripted flags
(`SELECT`, `PREVIEW`, `APPLY`, `UNINSTALL`, `UNINSTALL_CONFIRM`, `RESTORE`,
`RESTORE_CONFIRM`, `LIVE_REAP`, `TARGET`, `MODAL` = `startup-disable|startup-enable|
startup-quarantine|startup-login-remove|mcp-uninstall`, `FROM`, `INSTALL_QUARANTINE`,
`STOP`, `MEM_APP`, `MEM_PROC`, `RESTART` = `app:<bundle id>|service:<label>`, `ADVICE` =
`fixture|cached|none|error|loading`, `UPDATE` = `available|available-card|uptodate|checkerror|
downloading|verifying|ready|installing|done|failed`, `APP_PATH`, `KEYRING` = `fake|saved`)
are honored **only when both `CURFEW_FIXTURES` and
`CURFEW_STORE` are set** (KI-31); they drive the same messages as clicks. Without those
variables the app reads the real Mac and the real store — it does not preselect or apply
anything by itself. In fixture mode the Startup/MCP modals are preview-only (apply disabled,
no `launchctl`, `System Events`, config write or signal), the Memory restart modal is
preview-only (`Preview only`, no `osascript`/`open`/`launchctl`/kickstart, protected targets
show `Protected` with no confirm), and the advice card renders fixture states without any
network request. No real-machine `sweep --yes`, app uninstall, restore, startup action, MCP
uninstall, app/service restart or paid advisor call has been run; all mutation/restart/advice
evidence is fixtures, a TempDir `--store`, injected simulators, one TempDir dummy Cocoa app
and the localhost stub (KI-25, KI-113, KI-121, N1/N3/M3/M4 Evidence). The fixture corpus is
static after apply (file truth is in the TempDir). App UI logic is covered by source/wiring
tests (`ui_wiring_tests`, `settings_ui_tests`, `palette_tests`) and QA-harness message
scripts/vision-read captures rather than a click-driving UI harness (KI-18).
The 2.0.2 Witness arm/pause was verified by a TempDir probe (writes `witness/YYYYMMDD.jsonl`
+ `ledger.json`, real store untouched), the scrolled capture
`docs/plans/mockups/2026-12-24-settings-and-updates/as-built-witness-card-2.0.2.png`, and
the owner's live in-app use; the 2.0.1 → 2.0.2 in-app update was exercised by the owner
using the pushed `local/2.0.1-update-fix` branch and verified (`~/Applications/Curfew.app`
2.0.2 build `4ab0899`, `updates --check` → `ok_up_to_date`). The `n4/` set is
the historical N5a 9-view record (36 views + 11 modals); M2 (`m2/`, 40 views + 8 Memory
states), M3 (`m3/`, 13 incl. restart modals) and M4 (`m4/`, 13 incl. advice states) sets
were vision-read; the **final M5 matrix** (`m5/`, 40 views + 26 state/modal controls) was
recaptured after the M5c polish (whole-word treemap labels; Memory inspector/advice card
above the fold) and the fresh reviewer audited it clean — 40/40 views + 26/26 controls all
PASS (Phase 1/1b/2, 2026-12-24; every documented residual matched its KI row) — recorded
under `Evidence — M5c` / `Evidence — M5d` in `docs/plans/2026-12-23-memory-relief.md`. M5e
then fixed the rail/traffic-light clearance (KI-125), changed the subtitle to
`control your unruly mac`, and recaptured the same 66 paths (11:41–11:54 CST; targeted crop
read); the reviewer audit above was on the M5c build.

## License

Curfew is licensed under the **MIT + NO CLAUDE License (MITNC-1.0)** — SPDX
`LicenseRef-MITNC-1.0`; see [LICENSE](LICENSE). It grants MIT-style rights (use, copy,
modify, merge, publish, distribute, sublicense, sell) to everyone **except Excluded
Parties** defined in Section 2 — Anthropic, PBC, its affiliates, anyone acting on its
behalf, and covered systems such as Claude / Claude Code — with an express reservation
of text-and-data-mining rights. This is a custom source-available license, not
OSI-approved open source. License text by The Shop
(<https://github.com/the-shop/mitnc>, MITNC-1.0); project copyright © 2026 Alejandro Del
Villar. Curfew reimplements concepts from witr (Apache-2.0, no code copied), as recorded
in the spec §11.
