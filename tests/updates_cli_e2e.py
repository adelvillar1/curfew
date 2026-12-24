#!/usr/bin/env python3
"""M2 CLI e2e for `curfew updates`: GitHub-only release check against the
localhost stub, TempDir `--store`, fake installed app for the current version,
no real network, no Gitea request anywhere.

Run after building the CLI:  python3 tests/updates_cli_e2e.py [path/to/curfew]
"""
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "build", "curfew")
STUB = os.path.join(REPO, "fixtures", "updates", "stub_server.py")
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print("%-52s %s %s" % (name, "PASS" if cond else "FAIL", extra))


def run(args, home, env_extra=None, timeout=90):
    env = dict(os.environ)
    env["HOME"] = home
    env.pop("OPENCODE_GO_API_KEY", None)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([BIN] + args, capture_output=True, text=True, env=env, timeout=timeout, cwd=REPO)
    return p.returncode, p.stdout, p.stderr


def start_stub(scenario, capture):
    p = subprocess.Popen(
        [sys.executable, "-I", STUB, "--scenario", scenario, "--capture", capture],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    line = p.stdout.readline().strip()
    if not line.startswith("PORT "):
        raise RuntimeError("stub did not start: %r" % line)
    port = int(line.split()[1])
    p.stdout.readline()  # ASSET_BASE line
    return p, "http://127.0.0.1:%d/releases/latest" % port


def fake_installed_app(home, version="2.0.0", build="4d92926"):
    app = os.path.join(home, "Applications", "Curfew.app", "Contents")
    os.makedirs(app, exist_ok=True)
    with open(os.path.join(app, "Info.plist"), "wb") as f:
        plistlib.dump({
            "CFBundleIdentifier": "dev.curfew.app",
            "CFBundleShortVersionString": version,
            "CFBundleVersion": build,
            "CFBundleExecutable": "Curfew",
            "CFBundlePackageType": "APPL",
        }, f)
    return os.path.join(home, "Applications", "Curfew.app")


def main():
    base = tempfile.mkdtemp(prefix="curfew-upd-cli-")
    try:
        home = os.path.join(base, "home")
        os.makedirs(home)
        fake_installed_app(home)
        store = os.path.join(base, "store")

        # 0. no --check: read-only status, no request, no settings written
        cap0 = os.path.join(base, "cap0")
        p, url = start_stub("ok", cap0)
        rc, out, err = run(["updates", "--json", "--store", store], home, {"CURFEW_UPDATES_API_URL": url})
        p.stdin.close()
        p.wait(timeout=10)
        d0 = json.loads(out) if out.strip().startswith("{") else {}
        check("no --check exit 0, not_checked, current from installed app",
              rc == 0 and d0.get("Checked") is False and d0.get("State") == "not_checked"
              and d0.get("Current") == "2.0.0" and d0.get("Source") == "github",
              "rc=%d %s" % (rc, d0.get("State")))
        check("no --check made no request", not os.path.exists(os.path.join(cap0, "requests.log")))
        check("no --check wrote no settings", not os.path.exists(os.path.join(store, "settings.json")))

        # 1. ok scenario with --check: available 2.1.0, asset pair, last_checked written
        cap1 = os.path.join(base, "cap1")
        p, url = start_stub("ok", cap1)
        rc, out, err = run(["updates", "--check", "--json", "--store", store], home, {"CURFEW_UPDATES_API_URL": url})
        p.stdin.close()
        p.wait(timeout=10)
        d1 = json.loads(out) if out.strip().startswith("{") else {}
        check("ok --check exit 0 + available 2.1.0",
              rc == 0 and d1.get("State") == "ok_available" and d1.get("Available") is True
              and d1.get("Version") == "2.1.0" and d1.get("Error") == "",
              "rc=%d state=%s ver=%s" % (rc, d1.get("State"), d1.get("Version")))
        check("asset pair + github source + https release URL",
              d1.get("AssetName") == "Curfew-2.1.0.dmg" and d1.get("ShaName") == "Curfew-2.1.0.dmg.sha256"
              and d1.get("AssetSize", 0) > 0 and d1.get("Source") == "github"
              and d1.get("ReleaseURL", "").startswith("https://github.com/adelvillar1/curfew/releases"))
        check("notes are scheme-less", "https://" not in d1.get("Notes", "") and "http://" not in d1.get("Notes", ""))
        saved = json.load(open(os.path.join(store, "settings.json")))
        check("LastChecked persisted in <store>/settings.json",
              saved.get("Updates", {}).get("LastChecked", 0) > 0 and d1.get("LastChecked", 0) > 0)
        reqlog = open(os.path.join(cap1, "requests.log")).read()
        check("stub saw only /releases/latest (no Gitea/other host)", reqlog.strip() == "/releases/latest", repr(reqlog))
        check("no key/secret fields in output", "api_key" not in out.lower() and "token" not in out.lower())

        # human output
        cap_h = os.path.join(base, "caph")
        p, url = start_stub("ok", cap_h)
        rc, out, err = run(["updates", "--check", "--store", os.path.join(base, "store_h")], home, {"CURFEW_UPDATES_API_URL": url})
        p.stdin.close()
        p.wait(timeout=10)
        check("human output names GitHub source + update available",
              rc == 0 and "GitHub · adelvillar1/curfew" in out and "Update available: 2.1.0" in out
              and "Curfew-2.1.0.dmg" in out and "ad-hoc signed, not notarized" in out, "rc=%d" % rc)

        # 2. named error states → exit 1
        for sc, err_name in [("missing_asset", "no_asset"), ("rate_limited", "rate_limited"),
                             ("server_error", "http_error"), ("malformed", "malformed"),
                             ("prerelease", "malformed"), ("draft", "malformed")]:
            cap = os.path.join(base, "cap_" + sc)
            p, url = start_stub(sc, cap)
            rc, out, err = run(["updates", "--check", "--json", "--store", store], home, {"CURFEW_UPDATES_API_URL": url})
            p.stdin.close()
            p.wait(timeout=10)
            d = json.loads(out) if out.strip().startswith("{") else {}
            check("%s → exit 1 + %s" % (sc, err_name),
                  rc == 1 and d.get("State") == "error" and d.get("Error") == err_name and d.get("Available") is False,
                  "rc=%d err=%s" % (rc, d.get("Error")))

        # 3. up to date against a v2.0.0 release
        cap_u = os.path.join(base, "capu")
        p, url = start_stub("uptodate", cap_u)
        rc, out, err = run(["updates", "--check", "--json", "--store", store], home, {"CURFEW_UPDATES_API_URL": url})
        p.stdin.close()
        p.wait(timeout=10)
        du = json.loads(out)
        check("up to date exit 0 + ok_up_to_date", rc == 0 and du.get("State") == "ok_up_to_date"
              and du.get("Available") is False and du.get("Error") == "")

        # 4. offline (closed local port) → exit 1 offline
        rc, out, err = run(["updates", "--check", "--json", "--store", store], home,
                           {"CURFEW_UPDATES_API_URL": "http://127.0.0.1:1/releases/latest"})
        do = json.loads(out)
        check("offline → exit 1 + offline", rc == 1 and do.get("Error") == "offline", "rc=%d err=%s" % (rc, do.get("Error")))

        # 5. flag scoping: --check rejected on other verbs; inventory flags rejected on updates
        rc, out, err = run(["scan", "--check", "--fixtures", "fixtures"], home)
        check("--check rejected on scan (exit 4)", rc == 4 and "--check applies to `curfew updates` only" in err, "rc=%d" % rc)
        rc, out, err = run(["updates", "--fixtures", "fixtures"], home)
        check("updates rejects inventory flags (exit 4)", rc == 4 and "inventory flags do not apply" in err, "rc=%d" % rc)
        rc, out, err = run(["updates", "--check", "--store", store, "--dry-run"], home)
        check("updates rejects --dry-run (exit 4)", rc == 4)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    passed = sum(1 for _, ok, _ in results if ok)
    print("\n%d/%d checks passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
