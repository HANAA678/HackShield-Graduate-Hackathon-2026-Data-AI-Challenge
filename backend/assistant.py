"""Assistant et dossiers similaires. Base déterministe, remplaçable par un LLM."""
import re
import unicodedata
from . import board


def plain(text):
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def answer(case, question):
    """Répond avec les preuves du registre. Sans preuve, le dit."""
    q, d, s = plain(question), case.decision, case.store
    cited = [c for c in d.citations if c.startswith("ev-")]

    def pick(pattern):
        return [c for c in cited if re.search(pattern, c)]

    if re.search(r"montant|indemn|franchise|combien|payer|euro", q):
        if d.eligible_amount_eur is not None:
            return (f"Montant éligible : {board.eur(d.eligible_amount_eur)}, franchise déduite.",
                    pick("estimate|deductible"))
        return "Aucune indemnité n’est calculée à ce stade.", pick("amount|type")
    if re.search(r"fraude|risque|suspect|signal", q):
        if d.fraud_score is None:
            return "Le risque n’est pas évalué dans ce dossier.", []
        text = f"Score : {d.fraud_score:.2f}.".replace(".", ",", 1)
        signals = " ".join(re.sub(r" \(ev-[^)]*\)", "", x) for x in d.fraud_signals)
        return (f"{text} {signals or 'Aucun signal.'} Un score n’est jamais une preuve.",
                pick("amount|date|c-04|type"))
    if re.search(r"piece|manqu|document|devis", q):
        if s.get("ev-pdf-estimate-amount"):
            return "Le devis est présent et lisible.", pick("estimate")
        return "Le devis manque ou n’est pas lisible : un humain doit décider.", pick("c-03")
    if re.search(r"clause|contrat|garantie|couver", q):
        clauses = [c for c in d.citations if c.startswith("C-")]
        return " ".join(f"{c} : {board.CLAUSES[c]}." for c in clauses), pick("clause|policy")
    if re.search(r"date|quand", q):
        return (f"Sinistre déclaré le {board.fr(case.claim['incident_date'])}.",
                ["ev-form-incident-date"] if s.get("ev-form-incident-date") else [])
    if re.search(r"pourquoi|decision|resultat|raison", q):
        return " ".join(p[0] + "." for p in board.phrases(s, d)), cited
    return "Je ne trouve pas de preuve dans le registre pour répondre.", []


def features(case):
    c, s = case.claim, case.store
    damage = any(e.attributes.get("severity") not in (None, "none", "uncertain") for e in s.of("image"))
    return {"panne mécanique" if c["incident_type"] == "mechanical_failure" else "collision",
            "devis présent" if s.get("ev-pdf-estimate-amount") else "devis absent",
            "dommage visible" if damage else "aucun dommage visible",
            "garantie collision" if s.get("ev-policy-collision-coverage") else "sans garantie collision",
            f"route {case.decision.route}"}


def similar(case, others):
    """Similarité de Jaccard : traits communs / traits totaux."""
    a, out = features(case), []
    for o in others:
        if o.claim["claim_id"] != case.claim["claim_id"]:
            b = features(o)
            out.append({"claim_id": o.claim["claim_id"], "score": round(len(a & b) / len(a | b), 2),
                        "common": sorted(x for x in a & b if not x.startswith("route"))})
    return sorted(out, key=lambda x: -x["score"])
