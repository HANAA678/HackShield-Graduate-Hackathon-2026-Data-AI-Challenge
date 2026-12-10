"""Avant / après sur le même jeu de test. Usage : python compare.py <dossier du projet> <jeu>"""
import asyncio, json, logging, sys
from pathlib import Path
root, data = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(root))
from backend import citations  # noqa: E402
from backend.orchestrator import process  # noqa: E402
logging.disable(logging.CRITICAL)
citations.record = lambda e: None
d = json.loads((data / "cases.json").read_text("utf-8"))
ok = route = serious = tp = fp = fn = human = 0
for c in d["cases"]:
    claim = {"claim_id": c["claim_id"], "origin": "jeu", **c["claim"],
             "files": [str(data / "files" / c["claim_id"] / f) for f in c["files"]]}
    k = asyncio.run(process(claim, d["policies"].get(c["claim"]["policy_id"]))).decision
    e = c["expect"]
    ok += k.decision == e["decision"]
    route += k.route == e["route"]
    serious += k.route == "automatic" and e["route"] != "automatic"
    tp += k.route == e["route"] == "fraud_review"
    fp += k.route == "fraud_review" != e["route"]
    fn += e["route"] == "fraud_review" != k.route
    human += k.route != "automatic"
print(json.dumps({"cases": len(d["cases"]), "decision_correct": ok, "routing_correct": route,
                  "serious_errors": serious, "fraud_tp": tp, "fraud_fp": fp, "fraud_fn": fn,
                  "sent_to_human": human}))
