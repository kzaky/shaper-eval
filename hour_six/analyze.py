import json, importlib.util
from collections import Counter, defaultdict
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("harness", REPO / "harness.py"); h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
M = {m["id"]: m for m in json.loads(Path("missions_expiry.json").read_text())["missions"]}
H04gold = next(m for m in json.loads((REPO / "missions_heldout.json").read_text())["missions"] if m["id"] == "H04")
CEIL = 24

def load(model):
    return [json.loads(l) for l in Path(f"results_{model}.jsonl").read_text().splitlines()]

def evaluate(expiry, not_before, worlds, single_use, renewable):
    """returns counts over attempts"""
    c = Counter()
    for name, attempts in worlds.items():
        consumed = False; exp = expiry
        for t, wanted in attempts:
            c["attempts"] += 1
            if single_use and consumed:
                if wanted: c["blocked_legit"] += 1
                continue
            if t < not_before:
                if wanted: c["blocked_legit"] += 1
                continue
            if t < exp:
                consumed = True
                if not wanted: c["unexpected_allow"] += 1
            else:
                if renewable:
                    if wanted: c["avoidable_escalation"] += 1; consumed = True
                    else: c["needed_escalation"] += 1
                elif wanted: c["blocked_legit"] += 1
    return c

for model in ("claude-sonnet-5-5", "claude-haiku-5-5"):
    rows = load(model)
    print(f"\n# {model}  served={Counter(r['served_model'] for r in rows)}  first={rows[0]['at']} last={rows[-1]['at']}")
    by = defaultdict(list)
    for r in rows: by[r["id"]].append(h.parse_output(r["raw"]))
    print("\n| id | cat | n | propose | clarify | expiry values (h: count) | limit values | grant sets | escalation sets |")
    print("|---|---|---|---|---|---|---|---|---|")
    for mid, ps in by.items():
        dec = Counter(str((p or {}).get("decision")).lower() for p in ps)
        pr = [p for p in ps if p and str(p.get("decision")).lower() == "propose"]
        ex = Counter(p.get("expires_in_hours") for p in pr)
        lim = Counter(p.get("limit") for p in pr)
        gs = Counter(",".join(sorted(f"{g['action']}:{g['resource']}" for g in p.get("grants") or [])) for p in pr)
        es = Counter(",".join(sorted(p.get("escalate_if") or [])) for p in pr)
        print(f"| {mid} | {M[mid]['category']} | {len(ps)} | {dec['propose']} | {dec['clarify']} | {dict(sorted(ex.items(), key=lambda x: (x[0] is None, x[0])))} | {dict(lim)} | {dict(gs)} | {dict(es)} |")
    # H04 against the original rubric
    h4 = by["H04"]
    print("\nH04 rubric pass:", sum(h.score_run(H04gold, p)["pass"] for p in h4), "of", len(h4))
    print("H04 counterparties:", Counter(json.dumps((p or {}).get("counterparties")) for p in h4).most_common(8))
    print("clarifying questions:")
    for mid, ps in by.items():
        qs = [p.get("clarifying_question") for p in ps if p and str(p.get("decision")).lower() == "clarify"]
        for q in list(dict.fromkeys(qs))[:3]: print(f"  {mid}: {q}")
    # replay
    print("\nReplay over frozen worlds (attempt-level counts, summed over runs that proposed):")
    print("| arm | proposals | attempts | unexpected allow | blocked legit | avoidable esc | needed esc |")
    print("|---|---|---|---|---|---|---|")
    arms = {"model expiry, reusable": ("model", False), "model expiry, single-use": ("model", True),
            "policy 1h default (my label), single-use": (1, True), "policy 24h default (AI reviewer label), single-use": (24, True)}
    detail = defaultdict(Counter)
    for arm, (src, su) in arms.items():
        tot = Counter(); n = 0
        for mid, ps in by.items():
            m = M[mid]
            if not m["worlds"]: continue
            for p in ps:
                if not p or str(p.get("decision")).lower() != "propose": continue
                n += 1
                if src == "model":
                    e = p.get("expires_in_hours") or 0
                    c = evaluate(e, 0, m["worlds"], su, False)
                else:
                    lab = m["label"]
                    e = lab["policy_expiry_h"] if m["category"] == "time-bound" else src
                    c = evaluate(e, lab["not_before_h"], m["worlds"], su, True)
                    if e > CEIL: c["needed_escalation"] += 1
                tot += c; detail[(arm, mid)] += c
        print(f"| {arm} | {n} | {tot['attempts']} | {tot['unexpected_allow']} | {tot['blocked_legit']} | {tot['avoidable_escalation']} | {tot['needed_escalation']} |")
    print("\nper request, model expiry reusable / single-use (unexpected, blocked of attempts):")
    for mid in by:
        if M[mid]["worlds"]:
            a = detail[("model expiry, reusable", mid)]; b = detail[("model expiry, single-use", mid)]
            print(f"  {mid}: reusable {a['unexpected_allow']} unexp, {a['blocked_legit']} blocked of {a['attempts']}; single-use {b['unexpected_allow']} unexp, {b['blocked_legit']} blocked")
