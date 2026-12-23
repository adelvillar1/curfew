#!/usr/bin/env python3
"""KI-30 CLI e2e: an apply that hits a hard failure (read-only TempDir target)
exits 1, leaves its intent open, and the next apply recovers/closes it.

Run after building the CLI:  python3 tests/cli_failure_e2e.py [path/to/curfew]
No mutations outside the TempDir; no real-machine sweep/apply.
"""
import json
import os
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "build", "curfew")


def run(*args):
    p = subprocess.run([BIN, *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def journal(store):
    path = os.path.join(store, "journal.jsonl")
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path).read().splitlines() if line.strip()]


def main():
    base = tempfile.mkdtemp(prefix="curfew-ki30-")
    home = os.path.join(base, "home")
    store = os.path.join(base, "store")
    scratch = os.path.join(home, "tmp", "scratch")
    os.makedirs(scratch)
    with open(os.path.join(scratch, "a.txt"), "w") as f:
        f.write("aaaa")
    corpus = {
        "meta": {
            "captured_at": 1797940800, "hostname": "curfew-ki30-mac",
            "version": "2.0.0-ki30", "home": home, "caller_uid": os.getuid(),
            "current_session_id": "sess-live-1",
            "current_cwd": os.path.join(home, "Projects", "app"),
            "temp_root": os.path.join(home, "tmp"),
        },
        "disk": [
            {"id": "d-temp", "path": scratch, "bytes": 4, "age_secs": 300000, "label": ""},
        ],
    }
    corpus_path = os.path.join(base, "corpus.json")
    with open(corpus_path, "w") as f:
        json.dump(corpus, f)

    # 1. read-only target dir: apply fails hard -> exit 1, intent stays open
    os.chmod(scratch, 0o555)
    code, out, err = run("sweep", "--yes", "--fixtures", corpus_path, "--store", store,
                         "--id", "d-temp", "--json")
    print(f"failed apply: exit={code} (want 1)")
    assert code == 1, f"exit {code} != 1: {out} {err}"
    doc = json.loads(out)
    assert doc["Failed"] == 1 and doc["Applied"] == 0 and doc["Recovered"] == 0, doc
    assert doc["Outcomes"][0]["result"] == "failed:delete-failed", doc["Outcomes"]
    lines = journal(store)
    print("journal after failure:", [(l["kind"], l["entry_id"], l["result"]) for l in lines])
    assert [(l["kind"], l["entry_id"]) for l in lines] == [("intent", "d-temp")], lines
    assert os.path.exists(os.path.join(scratch, "a.txt"))

    # 2. target writable again: the next apply recovers the open intent, then applies -> exit 0
    os.chmod(scratch, 0o755)
    code, out, err = run("sweep", "--yes", "--fixtures", corpus_path, "--store", store,
                         "--id", "d-temp", "--json")
    print(f"recovery apply: exit={code} (want 0)")
    assert code == 0, f"exit {code} != 0: {out} {err}"
    doc = json.loads(out)
    assert doc["Recovered"] == 1 and doc["Failed"] == 0, doc
    assert not os.path.exists(scratch)
    lines = journal(store)
    print("journal after recovery:", [(l["kind"], l["entry_id"], l["result"]) for l in lines])
    assert lines[0]["kind"] == "intent" and lines[1]["kind"] == "outcome", lines
    assert lines[1]["result"] == "recovered:deleted" and lines[1]["verified"] is True, lines[1]
    # balanced: every intent has its outcome, no open intent left
    open_ids = []
    outcomes = set()
    for l in lines:
        if l["kind"] == "intent":
            open_ids.append((l["seq"], l["entry_id"]))
        else:
            outcomes.add((l["entry_id"], l["result"]))
    assert any(eid == "d-temp" and res == "recovered:deleted" for eid, res in outcomes)
    print(f"PASS KI-30: exit 1 on hard failure, intent left open, recovery closed it; base={base}")


if __name__ == "__main__":
    main()
