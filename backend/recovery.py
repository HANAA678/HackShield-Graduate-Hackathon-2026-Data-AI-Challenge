"""Demande de complément : les pièces qui bloquent le dossier, en mots simples pour le client.

On ne demande que ce que le client peut fournir. Un soupçon de fraude n'est jamais révélé ici."""
from .agents.audit import damage
from .ingest import DOCS, IMAGES, files_of

ASKS = {
    "devis": ("Un devis de réparation", "Il doit indiquer la date et le montant total TTC."),
    "devis_lisible": ("Un devis plus lisible", "Nous n'avons pas pu lire le montant ou la date. Un PDF net suffit."),
    "photo": ("Une photo du dommage", "Elle doit être nette et montrer la partie abîmée."),
    "photo_nette": ("Une photo plus nette du dommage", "Nous n'y voyons pas le dommage, ou elle est illisible."),
    "police": ("Votre numéro de contrat", "Nous n'avons pas retrouvé le numéro indiqué."),
    "document": ("Un document plus lisible", "L'un des documents envoyés n'a pas pu être lu."),
}


def needed(case):
    if case.decision.route == "automatic" or case.claim.get("domain") != "auto":
        return []
    s, claim, out = case.store, case.claim, []
    issues = " ".join(s.consistency.issues).lower()
    if claim["incident_type"] == "collision":
        est = s.get("ev-pdf-estimate-amount")
        if not est:
            out.append("devis_lisible" if files_of(claim, DOCS) else "devis")
        elif not est.attributes.get("estimate_date") or "ocr est" in issues:
            out.append("devis_lisible")
        elif est.attributes.get("other_unread"):
            out.append("document")
        if not damage(s):
            out.append("photo_nette" if files_of(claim, IMAGES) else "photo")
    if case.policy is None:
        out.append("police")
    return [{"code": c, "title": ASKS[c][0], "text": ASKS[c][1]} for c in out]


def message(case):
    """Projet de message, à relire par le gestionnaire."""
    items = needed(case)
    if not items:
        return ""
    lines = "\n".join(f"- {i['title']}. {i['text']}" for i in items)
    return (f"Bonjour,\n\nPour étudier votre dossier {case.claim['claim_id']}, il nous manque :\n\n"
            f"{lines}\n\nVous pouvez l'ajouter dans « Suivre mon dossier ».\n\nMerci,\nVeriClaim Mutual")
