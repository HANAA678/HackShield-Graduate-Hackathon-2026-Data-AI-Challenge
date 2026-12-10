"""Moniteur de qualité des preuves.

La complétude dit quelle part des éléments attendus est présente au registre :
    complétude = éléments présents / éléments attendus
Ce n'est ni un score de fraude, ni une probabilité de prise en charge."""
from .agents.audit import contradictions, damage

LOW = 0.60                      # sous ce seuil, une preuve est jugée insuffisante

EXPECTED = {                    # élément attendu -> comment le constater
    "Date du sinistre": lambda s: s.get("ev-form-incident-date"),
    "Type de sinistre": lambda s: s.get("ev-form-incident-type"),
    "Montant déclaré": lambda s: s.get("ev-form-amount"),
    "Garanties du contrat": lambda s: (s.get("ev-policy-collision-coverage")
                                       or s.get("ev-policy-scope")),
    "Période du contrat": lambda s: s.get("ev-policy-period"),
    "Franchise": lambda s: s.get("ev-policy-deductible"),
}
COLLISION = {
    "Devis lisible": lambda s: s.get("ev-pdf-estimate-amount"),
    "Photo exploitable": lambda s: s.of("image"),
    "Dommage visible": lambda s: damage(s),
}


def status(e, store):
    """valid, contradictory ou insufficient, avec la raison."""
    for c in contradictions(store):
        if e.evidence_id in c["ids"]:
            return "contradictory", c["text"]
    if e.source_type == "image" and e.attributes.get("detection_state") in ("not-detected", "doubt"):
        return "insufficient", "Détection non confirmée ; ne prouve pas l’absence de dommage."
    if e.confidence < LOW:
        return "insufficient", f"Confiance inférieure à {LOW:g}."
    kind = store.get("ev-form-incident-type")
    if (e.source_type == "image" and kind and kind.attributes["incident_type"] == "collision"
            and not damage(store)):
        return "insufficient", "Cette image ne montre pas le dommage déclaré."
    return "valid", ""


def report(case):
    s, d = case.store, case.decision
    kind = s.get("ev-form-incident-type")
    wanted = dict(EXPECTED)
    if not kind or kind.attributes["incident_type"] != "mechanical_failure":
        wanted |= COLLISION
    absent = [name for name, test in wanted.items() if not test(s)]
    states = [status(e, s)[0] for e in s.evidences]
    conf = [e.confidence for e in s.evidences]
    last = case.attempts[-1] if case.attempts else None
    ids = {e.evidence_id for e in s.evidences}
    real = [c for c in d.citations if c in ids or f"ev-clause-{c.lower()}" in ids]
    return {
        "extracted": len(s.evidences) + len(case.rejected),
        "validated": len(s.evidences), "rejected": len(case.rejected),
        "contradictory": states.count("contradictory"),
        "insufficient": states.count("insufficient"),
        "contradictions": [c["text"] for c in contradictions(s)],
        "citations": len(d.citations), "citations_verified": len(real),
        "citations_unknown": sum(len(a["unknown"]) for a in case.attempts),
        "citations_irrelevant": sum(len(a["irrelevant"]) for a in case.attempts),
        "missing": absent,
        "confidence_min": min(conf) if conf else None,
        "confidence_mean": round(sum(conf) / len(conf), 3) if conf else None,
        "attempts": len(case.attempts),
        "rejected_attempts": sum(not a["valid"] for a in case.attempts),
        "decision_status": case.status, "states": case.states,
        "semantic": last["semantic"] if last else "non exécutée",
        "completeness_pct": round(100 * (len(wanted) - len(absent)) / len(wanted)),
        "completeness_formula": f"{len(wanted) - len(absent)} éléments présents sur "
                                f"{len(wanted)} attendus",
    }
