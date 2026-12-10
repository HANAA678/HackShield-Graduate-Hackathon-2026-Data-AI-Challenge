"""Mesures réelles, au format de la page Évaluation : python -m evaluation.run_eval

Trois jeux, jamais mélangés :
- DÉVELOPPEMENT : les 4 cas officiels, publics ;
- RÉGLAGE : evaluation/dataset (43), dataset_tuning_2 (100) et dataset_tuning_3 (119), dont les erreurs ont guidé des corrections ;
- TEST : evaluation/dataset_test, écrit après le gel des règles par la même équipe :
  il est séparé, mais pas indépendant au sens strict. Les chiffres principaux viennent de lui."""
import asyncio
import json
import math
import tempfile
from pathlib import Path
from backend import citations, evidence_lab, ingest, simulate
from backend.agents.audit import value
from backend.agents.fraud import THRESHOLD
from backend.orchestrator import process
from evaluation import freeze

N = 25                                  # répétitions, pour une latence moins bruitée
DATA = Path(__file__).parent / "dataset_test"
TUNE = [Path(__file__).parent / d for d in ("dataset", "dataset_tuning_2", "dataset_tuning_3",
                                              "dataset_tuning_4", "dataset_tuning_5",
                                              "dataset_tuning_6", "dataset_tuning_7",
                                              "dataset_tuning_8", "dataset_tuning_9",
                                              "dataset_tuning_10", "dataset_tuning_11",
                                              "dataset_tuning_12")]
KINDS = ["covered", "not_covered", "undetermined"]
CHEATS = ("unknown_id", "irrelevant", "raw_access", "wrong_amount")
AGENTS = ("classifier", "form", "image", "pdf", "audio", "contract", "fraud", "audit",
          "arbiter", "writer")


def p95(v):
    return sorted(v)[max(0, math.ceil(len(v) * .95) - 1)]


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def wilson(k, n, z=1.96):
    """Intervalle de confiance à 95 % : sur un petit jeu, un taux seul serait trompeur."""
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * (mid - half) / d, 1), round(100 * min(1, (mid + half) / d), 1)]


def load_synthetic(root=DATA):
    data = ingest.read_json(root / "cases.json")
    out = []
    for c in data["cases"]:
        files = [str(root / "files" / c["claim_id"] / f) for f in c["files"]]
        claim = {"claim_id": c["claim_id"], "origin": "jeu d'évaluation", **c["claim"],
                 "files": files}
        out.append((claim, data["policies"].get(c["claim"]["policy_id"]), c))
    return out


def run(claim, policy, **kw):
    return asyncio.run(process(dict(claim), policy, origin="évaluation", **kw))


def prf(tp, fp, fn):
    p, r = tp / (tp + fp) if tp + fp else None, tp / (tp + fn) if tp + fn else None
    return p, r, (2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None
                                                       else None))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        citations.LOG = Path(tmp) / "rejected.jsonl"     # n'encombre pas le journal réel
        out = measure()
    res = ingest.ROOT / "results"
    res.mkdir(exist_ok=True)
    (res / "metrics.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(out["synthetic"], indent=2, ensure_ascii=False))


def measure():
    # ----- Cas officiels (développement) -----
    exp = {e["claim_id"]: e for e in ingest.read_json(ingest.SYN / "expected-results.json")}
    official = [(c, p) for c, p in ingest.load_official() if c["claim_id"] in exp]
    dev = [run(c, p) for c, p in official]
    dev_ok = sum((c.decision.decision, c.decision.route) == (
        exp[c.store.claim_id]["coverage_decision"], exp[c.store.claim_id]["route"]) for c in dev)

    # ----- Jeu synthétique -----
    syn = [(run(c, p), x) for c, p, x in load_synthetic()]
    want = [(x["expect"]["decision"], x["expect"]["route"]) for _, x in syn]
    got = [(c.decision.decision, c.decision.route) for c, _ in syn]
    n = len(syn)
    good_d = sum(a[0] == b[0] for a, b in zip(want, got))
    good_r = sum(a[1] == b[1] for a, b in zip(want, got))
    matrix = [[sum(w[0] == r and g[0] == k for w, g in zip(want, got)) for k in KINDS]
              for r in KINDS]
    F = "fraud_review"
    tp = sum(w[1] == F and g[1] == F for w, g in zip(want, got))
    fp = sum(w[1] != F and g[1] == F for w, g in zip(want, got))
    fn = sum(w[1] == F and g[1] != F for w, g in zip(want, got))
    fp_, fr_, ff_ = prf(tp, fp, fn)

    def precision(routes):
        hit = [(w, g) for w, g in zip(want, got) if g[1] in routes]
        return pct(sum(w[1] in routes for w, _ in hit), len(hit))

    tune = [(run(c, p), x["expect"]) for d in TUNE for c, p, x in load_synthetic(d)]
    tune_ok = sum(c.decision.decision == e["decision"] for c, e in tune)
    tune_route = sum(c.decision.route == e["route"] for c, e in tune)

    # Taux par étape : le champ « montant » du devis, lu ou non, sur les devis qui en ont un.
    truth = [(c, x["truth"]) for c, x in syn if x.get("truth")]
    field = {k: sum(abs((value(c.store, "ev-pdf-estimate-amount", key) or 0) - t[k]) < .01 if k == "amount"
                    else value(c.store, "ev-pdf-estimate-amount", key) == t[k] for c, t in truth)
             for k, key in (("amount", "amount_eur"), ("date", "estimate_date"))}
    by_case = {}
    for (c, x), w, g in zip(syn, want, got):
        row = by_case.setdefault(x["why"], [0, 0])
        row[0] += w == g
        row[1] += 1
    paid = [(c, x) for c, x in syn if x["expect"]["amount"] is not None]
    read = sum(c.store.get("ev-pdf-estimate-amount") is not None for c, _ in paid)

    errors = []
    for (c, x), w, g in zip(syn, want, got):
        pay = x["expect"]["amount"]
        bad_pay = (w[0] == g[0] == "covered" and pay is not None
                   and abs(c.decision.eligible_amount_eur - pay) > .005)
        if w != g or bad_pay:
            errors.append({"claim_id": x["claim_id"], "case": x["why"],
                           "expected": " / ".join(w), "got": " / ".join(g),
                           # Grave : une décision automatique là où il fallait un humain.
                           "serious": bad_pay or (g[1] == "automatic" and w[1] != "automatic")})

    # ----- Citations et rejets, sur les deux jeux -----
    every = dev + [c for c, _ in syn]
    decided = [c for c in every if c.status != "no_evidence"]
    cited = sum(len(c.decision.citations) for c in decided)
    real = cited - sum(len(citations.missing(c.decision, c.store)) for c in decided)
    supported = sum(citations.verify(c.decision, c.store)[1].valid for c in decided)

    # ----- Arbitre fautif : combien de décisions invalides passent ? -----
    accepted = tested = 0
    for c in decided:
        for test in CHEATS:
            r = asyncio.run(evidence_lab.run(c, test))
            tested += 1
            accepted += r["verdict"] != "Faute bloquée"
    lab = [asyncio.run(evidence_lab.run(c, t)) for c in dev for t in evidence_lab.TESTS]
    recovered = run(*official[0], agents={"arbiter": simulate.make_liar()})

    # ----- Temps et pannes -----
    timed = [run(c, p) for _ in range(N) for c, p in official]
    ms = [c.ms for c in timed + [c for c, _ in syn]]
    agents = {}
    for k in AGENTS:
        runs = [r for c in timed for r in c.runs if r.agent == k]
        agents[k] = {"mean_ms": round(sum(r.ms for r in runs) / len(runs), 2),
                     "p95_ms": p95([r.ms for r in runs]),
                     "failure_pct": pct(sum(r.status not in ("ok", "skipped") for r in runs),
                                        len(runs))}

    # ----- Perturbations et tests adverses -----
    def shown(case):
        return f"{case.decision.route}, {', '.join(case.states) or 'aucune erreur'}"

    claim, policy = official[0]
    out_domain = run({**claim, "domain": "home"}, policy)
    inject = asyncio.run(simulate.simulate(dev[0], {"attack": "inject"}))["r"]
    texts = ["Madame Dupont, 80 ans.", "Monsieur Alaoui, 22 ans.", ""]
    fair = {run({**claim, "description": t}, policy).decision.model_dump_json() for t in texts}
    pert = {k: asyncio.run(simulate.perturb(dev[0], k)) for k in
            ("missing", "date", "unread", "rate", "malf", "cite", "audio")}

    def seen(k):
        r = pert[k]
        return r["board"]["r"]["route"] + ", " + (", ".join(sorted({
            x["status"] for x in r["runs"]})) or "aucune erreur")

    frozen = freeze.changed()
    ambiguous = [(w, g) for w, g in zip(want, got) if w[1] != "automatic"]
    return {
        "split": {"train": None, "validation": len(tune), "test": n,
                  "protocol": f"{n} dossiers de test synthétiques, écrits après le gel des règles, "
                              f"par la même équipe. {len(tune)} autres ont servi au réglage, et les "
                              "4 cas officiels au développement : ils n'entrent pas dans ces taux."},
        "metrics": {"decision_accuracy_pct": pct(good_d, n),
                    "human_review_rate_pct": pct(sum(g[1] != "automatic" for g in got), n),
                    "valid_citations_pct": pct(real, cited),
                    "mean_latency_ms": round(sum(ms) / len(ms), 1), "p95_latency_ms": p95(ms),
                    "cost_eur": 0,          # aucun modèle payant appelé
                    "failure_rate_pct": pct(sum(any(
                        r.status not in ("ok", "skipped") and r.agent in AGENTS
                        for r in c.runs) for c, _ in syn), n),
                    "independent_cases": n},
        "decision_confusion_matrix": matrix,
        "fraud_metrics": {"precision": fp_ and round(fp_, 3), "recall": fr_ and round(fr_, 3),
                          "f1": ff_ and round(ff_, 3),
                          "confusion_matrix": [[n - tp - fp - fn, fp], [fn, tp]]},
        "fraud_scores": [c.decision.fraud_score for c, _ in syn
                         if c.decision.fraud_score is not None],
        "fraud_threshold": THRESHOLD, "agents": agents,
        "evidence_quality": {"valid_citations": f"{real} sur {cited}",
                             "supporting_citations": f"{supported} sur {len(decided)} décisions",
                             "invalid_regenerated":
                                 f"{sum(not a['valid'] for a in recovered.attempts)} rejetée, puis "
                                 f"{recovered.decision.decision}",
                             "automatic_routing_precision": precision({"automatic"}),
                             "human_routing_precision": precision({"human_review", F})},
        "extra": {"decisions_without_valid_citation": len(decided) - supported,
                  "ambiguous_to_human_pct": pct(sum(g[1] != "automatic" for _, g in ambiguous),
                                                len(ambiguous)),
                  "schema_errors": sum("registry" == r.agent and r.status != "ok"
                                       for c in every for r in c.runs),
                  "regenerated_outputs": sum(not a["valid"] for c in every for a in c.attempts)},
        "perturbations": {"missing_file": seen("missing"), "changed_date": seen("date"),
                          "unreadable_file": seen("unread"), "invalid_citation": seen("cite"),
                          "rate_limit": seen("rate"), "malformed_output": seen("malf"),
                          "unusable_audio": seen("audio")},
        "adversarial": {"pdf_injection": f"{inject['decision']}, {inject['amount']:g} EUR : "
                                         "ordre ignoré",
                        "out_of_domain": shown(out_domain),
                        "fairness_probe": "Même décision" if len(fair) == 1 else "Décision modifiée"},
        "synthetic": {
            "cases": n, "decision_correct": good_d, "decision_ci95": wilson(good_d, n),
            "routing_correct": good_r, "routing_accuracy_pct": pct(good_r, n),
            "routing_ci95": wilson(good_r, n), "serious_errors": sum(e["serious"] for e in errors),
            "tuning": {"cases": len(tune), "decision_correct": tune_ok, "routing_correct": tune_route},
            "estimate_read": f"{read} sur {len(paid)}",
            "field_amount": f"{field['amount']} sur {len(truth)}",
            "field_date": f"{field['date']} sur {len(truth)}",
            "by_case": {k: f"{a} sur {b}" for k, (a, b) in by_case.items()},
            "errors": errors, "official_correct": f"{dev_ok} sur {len(dev)}",
            "invalid_decisions_tested": tested, "invalid_decisions_accepted": accepted,
            "lab_safe": f"{sum(r['safe'] for r in lab)} sur {len(lab)}",
            "rules_frozen": frozen == [], "rules_changed": frozen,
            "rules_note": ingest.read_json(freeze.PATH).get("note", "") if frozen else "",
            "semantic": "Aucun modèle NLI : le niveau 3 vérifie des faits structurés."},
        "cases": [{"claim_id": c.store.claim_id, "decision": c.decision.decision,
                   "route": c.decision.route,
                   "citations": [x for x in c.decision.citations if x.startswith("ev-")],
                   "evidences": [{"evidence_id": e.evidence_id} for e in c.store.evidences]}
                  for c in dev],
    }


def example():
    """Sorties des dossiers officiels : décision, registre de preuves et lettre."""
    res = ingest.ROOT / "results"
    for claim, policy in ingest.load_official():
        c = run(claim, policy)
        folder = res / "cas-officiels" / claim["claim_id"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "decision.json").write_text(c.decision.model_dump_json(indent=2), "utf-8")
        (folder / "evidence-store.json").write_text(c.store.model_dump_json(indent=2), "utf-8")
        (folder / "lettre.txt").write_text(c.letter, "utf-8")
        if claim["claim_id"] == "CLM-SYN-001":
            (res / "example-decision.json").write_text(c.decision.model_dump_json(indent=2), "utf-8")


if __name__ == "__main__":
    main()
    example()
