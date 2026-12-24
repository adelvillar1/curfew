#!/usr/bin/env python3
"""M4 CLI e2e for `curfew advise`: the localhost stub is the only provider, the
TempDir `--store` is the only place the cache goes, and no key ever appears in
output, cache or the request body.

Run after building the CLI:  python3 tests/advice_cli_e2e.py [path/to/curfew]
No real store write, no real API call, no app/service touched.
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
KEY = "fixture-key-e2e-9f3a"
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print("%-46s %s %s" % (name, "PASS" if cond else "FAIL", extra))


def run(args, env_extra=None, timeout=90):
    env = dict(os.environ)
    for k in ("OPENCODE_GO_API_KEY", "CURFEW_ADVISOR_API_KEY", "CURFEW_ADVISOR_URL", "CURFEW_ADVISOR_MODEL"):
        env.pop(k, None)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([BIN] + args, capture_output=True, text=True, env=env, timeout=timeout, cwd=REPO)
    return p.returncode, p.stdout, p.stderr


def start_stub(scenario, capture, tag):
    env = dict(os.environ)
    env["STUB_EXPECT_KEY"] = KEY
    p = subprocess.Popen(
        [sys.executable, "-I", STUB, "--scenario", scenario, "--capture", capture, "--tag", tag, "--max-requests", "8"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    line = p.stdout.readline().strip()
    if not line.startswith("PORT "):
        raise RuntimeError("stub did not start: %r" % line)
    port = int(line.split()[1])
    return p, "http://127.0.0.1:%d/v1/chat/completions" % port


def memory_top_app():
    rc, out, err = run(["memory", "--json", "--top", "3"])
    doc = json.loads(out)
    apps = doc.get("Apps") or []
    if not apps:
        raise RuntimeError("no running apps in the memory inventory")
    return apps[0]["Name"], apps[0]["BundleID"]


def main():
    base = tempfile.mkdtemp(prefix="curfew-m4-cli-")
    capture = os.path.join(base, "cap")
    store = os.path.join(base, "store")
    app_name, bundle = memory_top_app()
    print("app under test: %s (%s) · scratch %s" % (app_name, bundle, base))

    # 1. fresh answer from the stub -> exit 0, alternatives, cache written
    stub, url = start_stub("ok", capture, "a")
    rc, out, err = run(["advise", app_name, "--json", "--store", store], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY})
    stub.kill()
    doc = json.loads(out) if out.strip().startswith("{") else {}
    check("advise fresh exit 0", rc == 0, "exit=%d" % rc)
    check("doc shape", set(doc.keys()) == {"App", "BundleID", "GeneratedAt", "Model", "Cached", "Alternatives", "Note", "Error"}, sorted(doc.keys()))
    check("3 alternatives, not cached, no error", len(doc.get("Alternatives", [])) == 3 and doc.get("Cached") is False and doc.get("Error") == "", "model=%s" % doc.get("Model"))
    chips = [(a["Name"], a["Kind"], a["Installed"], a["Confidence"]) for a in doc.get("Alternatives", [])]
    check("kinds derived from installed apps", chips[0][1] in ("system", "installed", "third_party") and chips[1][1] == "third_party", str(chips))
    check("no key in stdout/stderr", KEY not in out and KEY not in err)
    adv_dir = os.path.join(store, "advice")
    files = sorted(os.listdir(adv_dir)) if os.path.isdir(adv_dir) else []
    check("cache written under <store>/advice", len(files) == 1 and files[0].endswith(".json") and len(files[0]) == 69, str(files))
    cache_text = open(os.path.join(adv_dir, files[0])).read() if files else ""
    check("no key in cache file", KEY not in cache_text and "Bearer" not in cache_text)
    rec = json.load(open(os.path.join(capture, "request_a_1.json")))
    body = rec["body"]
    check("stub got the key in Authorization (env only)", rec["auth_ok"] and rec["auth_scheme"] == "Bearer" and not rec["key_in_body"])
    check("request body redacted (no /Users, no key, no command)", ("/Users" not in body) and (KEY not in body) and ("/Applications" not in body) and ("--" not in body.split('"AppTopProcesses"')[0]))
    check("request body has model + system prompt", '"model":"deepseek-v4.1-flash"' in body and "STRICT JSON ONLY" in body)

    # 2. cache hit -> Cached:true, exit 0, no new request (stub is gone)
    rc, out, err = run(["advise", app_name, "--json", "--store", store], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY, "CURFEW_ADVISOR_MODEL": ""})
    doc2 = json.loads(out) if out.strip().startswith("{") else {}
    check("cache hit exit 0 + Cached true + GeneratedAt kept", rc == 0 and doc2.get("Cached") is True and doc2.get("GeneratedAt") == doc.get("GeneratedAt"), "exit=%d" % rc)
    check("cache hit made no second request", not os.path.exists(os.path.join(capture, "request_a_2.json")))
    check("cache hit note says cached", "cached" in doc2.get("Note", ""))

    # 3. --refresh bypasses the cache (new stub, new request)
    stub, url = start_stub("ok", capture, "b")
    rc, out, err = run(["advise", app_name, "--json", "--refresh", "--store", store], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY})
    stub.kill()
    doc3 = json.loads(out) if out.strip().startswith("{") else {}
    check("--refresh exit 0 + fresh", rc == 0 and doc3.get("Cached") is False and doc3.get("GeneratedAt", 0) >= doc.get("GeneratedAt", 0), "exit=%d" % rc)
    check("--refresh sent a request", os.path.exists(os.path.join(capture, "request_b_1.json")))

    # 4. human (non --json) output: advisory label, no install action, no key
    stub, url = start_stub("ok", capture, "c")
    rc, out, err = run(["advise", app_name, "--store", os.path.join(base, "store_human")], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY})
    stub.kill()
    check("human output exit 0 + advisory label", rc == 0 and "AI suggestion · advisory, not a benchmark" in out, "exit=%d" % rc)
    check("human output has no install action and no key", "no install action" in out and KEY not in out and "brew" not in out)

    # 5. no API key -> exit 5, unavailable:no-api-key, nothing cached
    # (HOME points at an empty dir so ~/.hermes/.env is not read either)
    store_nokey = os.path.join(base, "store_nokey")
    rc, out, err = run(["advise", app_name, "--json", "--store", store_nokey], {"CURFEW_ADVISOR_URL": url, "HOME": os.path.join(base, "empty_home")})
    doc5 = json.loads(out) if out.strip().startswith("{") else {}
    check("no key exit 5 + unavailable:no-api-key", rc == 5 and doc5.get("Error") == "unavailable:no-api-key" and doc5.get("Alternatives") == [], "exit=%d err=%s" % (rc, doc5.get("Error")))
    check("no key wrote no cache", not os.path.exists(os.path.join(store_nokey, "advice")))

    # 6. offline provider (localhost port 1) -> exit 5, unavailable:offline
    rc, out, err = run(["advise", app_name, "--json", "--store", os.path.join(base, "store_off")], {"CURFEW_ADVISOR_URL": "http://127.0.0.1:1/v1/chat/completions", "CURFEW_ADVISOR_API_KEY": KEY})
    doc6 = json.loads(out) if out.strip().startswith("{") else {}
    check("offline exit 5 + unavailable:offline", rc == 5 and doc6.get("Error") == "unavailable:offline" and doc6.get("Alternatives") == [], "exit=%d err=%s" % (rc, doc6.get("Error")))

    # 7. HTTP 500 stub -> exit 5, unavailable:http-500
    stub, url = start_stub("http500", capture, "d")
    rc, out, err = run(["advise", app_name, "--json", "--store", os.path.join(base, "store_500")], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY})
    stub.kill()
    doc7 = json.loads(out) if out.strip().startswith("{") else {}
    check("http 500 exit 5 + unavailable:http-500", rc == 5 and doc7.get("Error") == "unavailable:http-500", "exit=%d err=%s" % (rc, doc7.get("Error")))

    # 8. malformed reply -> exit 5, error:bad-shape, nothing fabricated
    stub, url = start_stub("malformed", capture, "e")
    rc, out, err = run(["advise", app_name, "--json", "--store", os.path.join(base, "store_bad")], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY})
    stub.kill()
    doc8 = json.loads(out) if out.strip().startswith("{") else {}
    check("malformed reply exit 5 + error:bad-shape", rc == 5 and doc8.get("Error") == "error:bad-shape" and doc8.get("Alternatives") == [], "exit=%d err=%s" % (rc, doc8.get("Error")))

    # 9. app not running / unknown -> exit 2, nothing sent
    rc, out, err = run(["advise", "Not A Real App", "--json", "--store", os.path.join(base, "store_nf")])
    check("unknown app exit 2 + message", rc == 2 and "not a running app" in err, "exit=%d" % rc)

    # 10. usage: no app / extra args / --refresh on another verb
    rc1, _, e1 = run(["advise"])
    rc2, _, e2 = run(["advise", app_name, "extra"])
    rc3, _, e3 = run(["memory", "--refresh"])
    rc4, _, e4 = run(["advise", app_name, "--yes"])
    check("usage exit 4 (no app, extra arg, --refresh elsewhere, --yes)", rc1 == 4 and rc2 == 4 and rc3 == 4 and rc4 == 4, "%d %d %d %d" % (rc1, rc2, rc3, rc4))

    # 11. help lists advise; resolve by bundle id works too
    rc, out, err = run(["--help"])
    check("help lists advise", rc == 0 and "curfew advise <app> [--json] [--refresh] [--store DIR]" in err)
    if bundle:
        stub, url = start_stub("ok", capture, "f")
        rc, out, err = run(["advise", bundle, "--json", "--store", os.path.join(base, "store_bid")], {"CURFEW_ADVISOR_URL": url, "CURFEW_ADVISOR_API_KEY": KEY})
        stub.kill()
        check("resolve by bundle id -> exit 0", rc == 0 and json.loads(out).get("BundleID") == bundle, "exit=%d" % rc)

    # 12. real store untouched; no key anywhere in the scratch dir
    real = os.path.expanduser("~/Library/Application Support/Curfew")
    real_ok = True
    if os.path.isdir(real):
        adv_real = os.path.join(real, "v2", "advice")
        real_ok = not os.path.exists(adv_real)
    check("real store has no advice dir", real_ok)
    leaked = False
    for root, _dirs, fs in os.walk(base):
        for f in fs:
            try:
                if KEY in open(os.path.join(root, f), errors="replace").read():
                    leaked = True
            except Exception:
                pass
    check("key absent from every scratch file", not leaked)

    shutil.rmtree(base, ignore_errors=True)
    bad = [r for r in results if not r[1]]
    print("\n%d/%d checks passed" % (len(results) - len(bad), len(results)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
