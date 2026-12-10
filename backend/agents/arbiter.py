"""Arbitre aveugle. Seul paramètre : l'EvidenceStore. Aucun accès aux fichiers.

Il cite ce qu'il a utilisé. Il ne retire jamais une citation en silence : s'il lui manque une
preuve nécessaire, il ne conclut pas et transmet à un humain."""
from ..models import Decision
from .audit import STORY, basis, contradictions, damage, value
from .fraud import THRESHOLD


def make(store, decision, route, cites, confidence, text, amount=None):
    return Decision(claim_id=store.claim_id, decision=decision, route=route,
                    fraud_score=store.fraud.score if store.fraud.assessed else None,
                    fraud_signals=store.fraud.signals, eligible_amount_eur=amount,
                    citations=list(dict.fromkeys(cites)), confidence=confidence,
                    needs_human_review=route != "automatic", explanation=text)


def clause(store, *names):
    """Citations d'une clause, si elle a été retrouvée dans le contrat."""
    ids = [(f"ev-clause-{n.lower()}", n) for n in names]
    return [x for pair in ids if store.get(pair[0]) for x in pair]


def human(store, text, confidence):
    return make(store, "undetermined", "human_review",
                basis(store) + clause(store, "C-03"), confidence, text)


def run(store):
    kind = value(store, "ev-form-incident-type", "incident_type")
    date, period = value(store, "ev-form-incident-date", "incident_date"), store.get("ev-policy-period")
    in_period = bool(date and period
                     and period.attributes["from"] <= date <= period.attributes["to"])
    policy = [e for e in ("ev-policy-collision-coverage", "ev-policy-scope") if store.get(e)]

    # 1. Exclusion contractuelle, si la police est connue, valable, et le récit concordant
    doubt = any(c["kind"] in STORY for c in contradictions(store))
    if not doubt and kind == "mechanical_failure" and in_period and policy and store.get("ev-clause-c-02"):
        return make(store, "not_covered", "automatic",
                    ["ev-form-incident-type", "ev-form-incident-date", *policy,
                     "ev-policy-period", *clause(store, "C-02")], 0.94,
                    "Panne mécanique sans collision : exclue par la clause C-02.")
    # 2. Contradictions : revue fraude, sans accusation
    if store.fraud.assessed and store.fraud.score >= THRESHOLD:
        return make(store, "undetermined", "fraud_review",
                    [i for c in contradictions(store) for i in c["ids"]]
                    + clause(store, "C-01", "C-04"), 0.82,
                    "Contradictions à vérifier par un gestionnaire (clause C-04). "
                    "Un signal n'est pas une preuve de fraude.")
    # 3. Doute ou pièce manquante : revue humaine
    if store.consistency.status != "consistent":
        return human(store, "Revue humaine (clause C-03) : "
                     + " ".join(store.consistency.issues), 0.48)
    # 4. Collision couverte : tout doit être prouvé
    needed = ["ev-form-incident-date", "ev-form-incident-type", "ev-pdf-estimate-amount",
              "ev-policy-collision-coverage", "ev-policy-period", "ev-policy-deductible",
              "ev-clause-c-01", "ev-clause-c-05"]
    shown = damage(store)
    if kind == "collision" and in_period and shown and all(store.get(i) for i in needed):
        est = value(store, "ev-pdf-estimate-amount", "amount_eur")
        ded = value(store, "ev-policy-deductible", "deductible_eur")
        return make(store, "covered", "automatic", [*needed, *shown, "C-01", "C-05"], 0.91,
                    f"Collision couverte (C-01). Devis de {est:g} EUR moins franchise de "
                    f"{ded:g} EUR (C-05).", round(max(0, est - ded), 2))
    # 5. Par défaut : un humain
    return human(store, "Preuves insuffisantes pour décider automatiquement (clause C-03).", 0.4)
