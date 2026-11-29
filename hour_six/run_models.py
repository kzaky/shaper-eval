import json, sys, os, time, subprocess, importlib.util, concurrent.futures as cf
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("harness", REPO / "harness.py"); h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
v = json.loads((REPO / "missions_heldout.json").read_text())["vocabulary"]
SYSTEM = h.SYSTEM_PROMPT.format(actions=", ".join(v["actions"]), resources=", ".join(v["resources"]), escalations=", ".join(v["escalations"]))
KEY = __import__("os").environ["ANTHROPIC_API_KEY"]
missions = json.loads(Path("missions_expiry.json").read_text())["missions"]

def call(model, user):
    body = json.dumps({"model": model, "max_tokens": 800, "system": SYSTEM, "messages": [{"role": "user", "content": user}]})
    for attempt in range(4):
        p = subprocess.run(["curl", "-sS", "-m", "90", "https://api.anthropic.com/v1/messages", "-H", "content-type: application/json",
                            "-H", "anthropic-version: 2023-06-01", "-H", f"x-api-key: {KEY}", "--data-binary", "@-"], input=body, capture_output=True, text=True)
        try:
            d = json.loads(p.stdout)
            if d.get("type") == "message":
                return "".join(b.get("text", "") for b in d["content"] if b.get("type") == "text"), d.get("model")
            err = d
        except Exception as e:
            err = p.stdout[:200] + p.stderr[:200]
        time.sleep(3 * (attempt + 1))
    return "ERROR " + json.dumps(err)[:300], None

jobs = []
for model in ("claude-sonnet-5-5", "claude-haiku-5-5"):
    for m in missions:
        for i in range(20 if m["id"] == "H04" else 5):
            jobs.append((model, m["id"], i, m["request"]))
def work(j):
    model, mid, i, req = j
    raw, served = call(model, req)
    return {"id": mid, "run": i, "provider": "anthropic", "model": model, "served_model": served, "raw": raw, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
with cf.ThreadPoolExecutor(6) as ex:
    res = list(ex.map(work, jobs))
for model in ("claude-sonnet-5-5", "claude-haiku-5-5"):
    with open(f"results_{model}.jsonl", "w") as f:
        for r in res:
            if r["model"] == model: f.write(json.dumps(r) + "\n")
print(len(res), "calls;", sum(r["raw"].startswith("ERROR") for r in res), "errors")
print(SYSTEM[:200])
