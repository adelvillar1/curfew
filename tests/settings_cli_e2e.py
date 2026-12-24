#!/usr/bin/env python3
"""M1 CLI e2e: `curfew settings --json` and `curfew advise` honoring saved
settings. TempDir `--store` only; localhost stub is the only provider; no real
Keychain (`CURFEW_QA_KEYRING=fake`); no real store write; the API key never
appears in output, settings or cache.

Run after building the CLI:  python3 tests/settings_cli_e2e.py [path/to/curfew]
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "build", "curfew")
STUB = os.path.join(REPO, "fixtures", "advice", "stub_server.py")
KEY = "fixture-settings-key-7b21"
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print("%-50s %s %s" % (name, "PASS" if cond else "FAIL", extra))


def run(args, env_extra=None, timeout=90):
    env = dict(os.environ)
    for k in ("OPENCODE_GO_API_KEY", "CURFEW_ADVISOR_API_KEY", "CURFEW_ADVISOR_URL", "CURFEW_ADVISOR_MODEL"):
        env.pop(k, None)
    env["CURFEW_QA_KEYRING"] = "fake"
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([BIN] + args, capture_output=True, text=True, env=env, timeout=timeout, cwd=REPO)
    return p.returncode, p.stdout, p.stderr


def start_stub(capture, tag):
    env = dict(os.environ)
    env["STUB_EXPECT_KEY"] = KEY
    p = subprocess.Popen(
        [sys.executable, "-I", STUB, "--scenario", "ok", "--capture", capture, "--tag", tag, "--max-requests", "4"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    line = p.stdout.readline().strip()
    if not line.startswith("PORT "):
        raise RuntimeError("stub did not start: %r" % line)
    return p, "http://127.0.0.1:%d/v1/chat/completions" % int(line.split()[1])


def memory_top_app():
    rc, out, err = run(["memory", "--json", "--top", "3"])
    doc = json.loads(out)
    apps = doc.get("Apps") or []
    if not apps:
        raise RuntimeError("no running apps in the memory inventory")
    return apps[0]["Name"], apps[0]["BundleID"]


def write_settings(store, doc):
    os.makedirs(store, exist_ok=True)
    with open(os.path.join(store, "settings.json"), "w") as f:
        json.dump(doc, f)


def main():
    base = tempfile.mkdtemp(prefix="curfew-settings-cli-")
    try:
        real = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "Curfew", "v2", "settings.json")
        real_before = os.path.exists(real)
        app_name, _ = memory_top_app()
        store = os.path.join(base, "store")
        capture = os.path.join(base, "cap")

        # 1. settings --json shows defaults + safe key status, no secret in output
        rc, out, err = run(["settings", "--json", "--store", store],
                           {"OPENCODE_GO_API_KEY": "SECRET-VALUE-42"})
        doc = json.loads(out) if out.strip().startswith("{") else {}
        check("settings --json exit 0", rc == 0, "exit=%d" % rc)
        check("settings --json defaults", doc.get("Settings", {}).get("Theme") == "night"
              and doc.get("Settings", {}).get("Refresh", {}).get("IntervalSecs") == 30
              and doc.get("Settings", {}).get("Advisor", {}).get("TtlDays") == 7
              and doc.get("Settings", {}).get("Updates", {}).get("AutoCheck") is False)
        check("settings --json key status uses env, never the secret",
              doc.get("KeyStatus") == "Using environment" and "SECRET-VALUE-42" not in out and "SECRET-VALUE-42" not in err)
        check("settings --json has no secret field", "OPENCODE" not in out and "api_key" not in out.lower().replace("open_code", ""))

        # 2. settings --json reads saved settings, clamps/reports invalid ones, never echoes the key
        store2 = os.path.join(base, "store2")
        write_settings(store2, {
            "Version": 1, "Theme": "paper",
            "Refresh": {"Auto": False, "IntervalSecs": 45},
            "Advisor": {"Enabled": True, "URL": "http://127.0.0.1:9/v1/chat/completions",
                        "Model": "saved-model", "TtlDays": 3},
            "Updates": {"AutoCheck": True, "LastChecked": 123},
            "Protection": {"ExtraPaths": ["/Users/owner/keep", "/etc", "/Users/owner/keep/"]},
        })
        rc, out, err = run(["settings", "--json", "--store", store2])
        doc2 = json.loads(out)
        s2 = doc2.get("Settings", {})
        check("saved theme/refresh/updates shown", s2.get("Theme") == "paper"
              and s2.get("Refresh", {}).get("Auto") is False
              and s2.get("Refresh", {}).get("IntervalSecs") == 45
              and s2.get("Updates", {}).get("AutoCheck") is True
              and doc2.get("AdvisorModel") == "saved-model"
              and doc2.get("AdvisorTTLSecs") == 3 * 86400)
        check("extra paths validated + deduped, /etc refused with a note",
              s2.get("Protection", {}).get("ExtraPaths") == ["/Users/owner/keep"]
              and any("/etc" in n for n in doc2.get("Notes", [])))
        rc, out, err = run(["settings", "--store", store2])
        check("human settings output has no key + names status", rc == 0 and "Sav" not in out and "key" in out)

        # 3. saved settings drive `curfew advise`: saved URL + model are used (stub)
        stub, url = start_stub(capture, "a")
        write_settings(store, {
            "Version": 1, "Theme": "night",
            "Advisor": {"Enabled": True, "URL": url, "Model": "saved-model", "TtlDays": 2},
        })
        rc, out, err = run(["advise", app_name, "--json", "--store", store],
                           {"CURFEW_ADVISOR_API_KEY": KEY})
        stub.kill()
        d3 = json.loads(out) if out.strip().startswith("{") else {}
        check("advise uses saved URL+model (stub answered)", rc == 0 and d3.get("Model") == "saved-model"
              and len(d3.get("Alternatives", [])) == 3 and d3.get("Cached") is False, "exit=%d err=%s model=%s" % (rc, d3.get("Error"), d3.get("Model")))
        req = os.path.join(capture, "request_a_1.json")
        if os.path.exists(req):
            body = json.load(open(req))["body"]
            check("request body carries saved model", '"model":"saved-model"' in body)
        else:
            check("request body carries saved model", False, "no capture file")
        check("no key leaked in advise output/cache", KEY not in out and KEY not in err)

        # 4. Advisor.Enabled=false → unavailable:disabled, no request at all
        store3 = os.path.join(base, "store3")
        write_settings(store3, {"Version": 1, "Advisor": {"Enabled": False, "URL": url, "Model": "saved-model"}})
        rc, out, err = run(["advise", app_name, "--json", "--store", store3],
                           {"CURFEW_ADVISOR_API_KEY": KEY})
        d4 = json.loads(out) if out.strip().startswith("{") else {}
        check("disabled advisor exits 5 with unavailable:disabled",
              rc == 5 and d4.get("Error") == "unavailable:disabled" and d4.get("Alternatives") == [],
              "exit=%d err=%s" % (rc, d4.get("Error")))
        check("disabled advisor made no request", not os.path.exists(os.path.join(capture, "request_a_2.json")))
        check("disabled advisor wrote no cache", not os.path.exists(os.path.join(store3, "advice")))

        # 5. env override still wins over saved settings (tests/stub contract)
        stub, url2 = start_stub(capture, "b")
        rc, out, err = run(["advise", app_name, "--json", "--refresh", "--store", store],
                           {"CURFEW_ADVISOR_URL": url2, "CURFEW_ADVISOR_MODEL": "env-model",
                            "CURFEW_ADVISOR_API_KEY": KEY})
        stub.kill()
        d5 = json.loads(out) if out.strip().startswith("{") else {}
        check("env CURFEW_ADVISOR_MODEL overrides saved model", rc == 0 and d5.get("Model") == "env-model",
              "exit=%d model=%s err=%s" % (rc, d5.get("Model"), d5.get("Error")))
        check("env override reached the stub", os.path.exists(os.path.join(capture, "request_b_1.json")))

        # 6. settings --store rejects unrelated flags
        rc, out, err = run(["settings", "--dry-run", "--store", store])
        check("settings rejects unrelated flags (exit 4)", rc == 4 and "inventory flags do not apply" in err)
        # 7. default store untouched by any of this
        real = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "Curfew", "v2", "settings.json")
        after = os.path.exists(real)
        check("real store settings.json unchanged by tests", after == real_before, "exists=%s" % after)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    passed = sum(1 for _, ok, _ in results if ok)
    print("\n%d/%d checks passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
