"""Étude d'ablation : python -m evaluation.ablation

On retire une partie du système à la fois, sur le jeu de test, pour voir ce qu'elle apporte."""
import json
import logging
from contextlib import contextmanager
from backend import citations, ingest, reading
from backend.agents import arbiter, audit, form, fraud, image, pdf
from backend.models import Fraud
from evaluation import run_eval

logging.disable(logging.CRITICAL)
REAL = {"form": form.run, "pdf": pdf.run, "clash": reading.zones_clash, "verify": citations.verify,
        "contra": audit.contradictions}


@contextmanager
def patched(*changes):
    old = [(o, n, getattr(o, n)) for o, n, _ in changes]
    try:
        for o, n, v in changes:
            setattr(o, n, v)
        yield
    finally:
        for o, n, v in old:
            setattr(o, n, v)


def no_story(claim):
    return [e for e in REAL["form"](claim) if e.evidence_id != "ev-form-description"]


def first_document(claim):
    docs = [f for f in claim["files"] if f.endswith((".txt", ".pdf"))]
    return [e for e in REAL["pdf"]({**claim, "files": docs[:1]}) if e.evidence_id == "ev-pdf-estimate-amount"]


def no_clash(store):
    return []


def calm(store):
    return Fraud(score=fraud.BASE, signals=[], assessed=True)


def cheat(store):
    """Arbitre qui paie tout ce qui a un devis : mesure l'utilité du contrôle à trois niveaux."""
    d = arbiter.run(store)
    est = audit.value(store, "ev-pdf-estimate-amount", "amount_eur")
    if est and d.decision == "undetermined":
        d = d.model_copy(update={"decision": "covered", "route": "automatic", "needs_human_review": False,
                                 "eligible_amount_eur": est, "explanation": "Payé."})
    return d


def loose(raw, store):
    d, v = REAL["verify"](raw, store)
    return d, v.model_copy(update={"valid": d is not None, "state": "ok"})


TESTS = {
    "Système complet": ({}, []),
    "Sans lecture du récit": ({"form": no_story}, []),
    "Sans la photo": ({"image": lambda c: []}, []),
    "Sans le devis": ({"pdf": lambda c: []}, []),
    "Premier document seulement": ({"pdf": first_document}, []),
    "Sans comparaison des zones": ({}, [(reading, "zones_clash", lambda a, b: False)]),
    "Sans contradictions ni fraude": ({"fraud": calm}, [(audit, "contradictions", no_clash),
                                                       (citations, "contradictions", no_clash),
                                                       (arbiter, "contradictions", no_clash)]),
    "Arbitre fautif, avec contrôle": ({"arbiter": cheat}, []),
    "Arbitre fautif, sans contrôle": ({"arbiter": cheat}, [(citations, "verify", loose)]),
}


def main():
    citations.record = lambda entry: None
    cases, out = run_eval.load_synthetic(), {}
    for name, (agents, changes) in TESTS.items():
        with patched(*changes):
            got = [(run_eval.run(c, p, agents=agents).decision, x["expect"]) for c, p, x in cases]
        out[name] = {"decision": sum(d.decision == e["decision"] for d, e in got),
                     "route": sum(d.route == e["route"] for d, e in got),
                     "graves": sum(d.route == "automatic" != e["route"] for d, e in got),
                     "automatiques": sum(d.route == "automatic" for d, _ in got)}
        print(name, out[name])
    (ingest.ROOT / "results/ablation.json").write_text(json.dumps(
        {"dossiers": len(cases), "resultats": out}, indent=2, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main()
