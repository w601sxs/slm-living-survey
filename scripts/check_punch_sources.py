#!/usr/bin/env python3
"""Check every link in scripts/punch_sources.json: Hugging Face model and dataset ids exist, and paper/benchmark URLs resolve.
Also checks that every claim in scripts/punch_index.py has a provenance entry. Run before each release:
    python3 scripts/check_punch_sources.py
Exits non-zero if anything is missing or broken."""
import json, os, re, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = json.load(open(os.path.join(R, "scripts", "punch_sources.json")))
ROWS = re.search(r'ROWS = """(.*?)"""', open(os.path.join(R, "scripts", "punch_index.py")).read(), re.S).group(1)
models = [l.split("|")[0] for l in ROWS.strip().splitlines()]


def status(url):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": "slm-survey-linkcheck"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if method == "GET" or e.code not in (403, 405):
                return e.code
        except Exception as e:  # noqa: BLE001
            if method == "GET":
                return str(e)[:60]
    return "?"


checks = []
for p in SRC:
    m = p["model"]
    if p.get("model_card"):
        checks.append((m, "model card", "https://huggingface.co/api/models/" + p["model_card"]))
    if (p.get("reference") or {}).get("card"):
        checks.append((m, "reference card", "https://huggingface.co/api/models/" + p["reference"]["card"]))
    if (p.get("paper") or {}).get("url"):
        checks.append((m, "paper", p["paper"]["url"]))
    for b in p.get("benchmarks", []):
        if b.get("dataset"):
            checks.append((m, "dataset " + b["name"], "https://huggingface.co/api/datasets/" + b["dataset"]))
        elif b.get("url"):
            checks.append((m, "benchmark " + b["name"], b["url"]))

with ThreadPoolExecutor(12) as ex:
    res = list(ex.map(lambda c: (*c, status(c[2])), checks))
bad = [r for r in res if r[3] != 200]
missing = [m for m in models if m not in {p["model"] for p in SRC}]
extra = [p["model"] for p in SRC if p["model"] not in models and p.get("status") != "removed"]
for m, kind, url, st in bad:
    print(f"BROKEN  {m:24s} {kind:28s} {st}  {url}")
for m in missing:
    print(f"MISSING {m}: no entry in punch_sources.json")
for m in extra:
    print(f"UNKNOWN {m}: entry does not match a ROWS model in punch_index.py")
print(f"{len(res)} links checked, {len(bad)} broken; {len(models) - len(missing)}/{len(models)} claims have provenance")
sys.exit(1 if bad or missing or extra else 0)
