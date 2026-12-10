"""Prépare le tableau d'enquête : étiquettes, fils rouges et phrases de la décision."""
from pathlib import Path
from .agents.audit import contradictions, damage
from .ingest import AUDIO, DOCS, IMAGES

CLAUSES = {"C-01": "Collision couverte pendant le contrat", "C-02": "Panne sans collision : exclue",
           "C-03": "Pièce manquante : revue humaine", "C-04": "Contradiction : revue fraude",
           "C-05": "Franchise à déduire"}
# preuve -> endroit surligné sur les pièces
SOURCES = {"ev-form-incident-date": ["f-date"], "ev-form-incident-type": ["f-type"],
           "ev-form-amount": ["f-amt"], "ev-pdf-estimate-amount": ["d-amt", "d-date"],
           "ev-policy-collision-coverage": ["c-cov"], "ev-policy-scope": ["c-cov"],
           "ev-policy-deductible": ["c-ded"], "ev-policy-period": ["c-per"]}


def eur(n):
    n = float(n)
    text = f"{n:,.0f}" if n == int(n) else f"{n:,.2f}"
    return text.replace(",", " ").replace(".", ",") + " €"


def fr(date):
    return "/".join(reversed(date.split("-")))


def label(e):
    """Texte court d'une preuve."""
    a, i = e.attributes, e.evidence_id
    if i == "ev-form-incident-date":
        return f"Sinistre le {fr(a['incident_date'])}"
    if i == "ev-form-incident-type":
        return {"collision": "Collision déclarée",
                "mechanical_failure": "Panne mécanique déclarée, sans collision"}.get(
                    a["incident_type"], "Autre type de sinistre déclaré")
    if i == "ev-form-amount":
        return f"Montant déclaré : {eur(a['amount_eur'])}"
    if i == "ev-pdf-estimate-amount":
        date = f", daté du {fr(a['estimate_date'])}" if "estimate_date" in a else ""
        return f"Devis : {eur(a['amount_eur'])}{date}"
    if i == "ev-policy-collision-coverage":
        return "Garantie collision active"
    if i == "ev-policy-scope":
        return "Responsabilité civile seulement"
    if i == "ev-policy-deductible":
        return f"Franchise : {eur(a['deductible_eur'])}"
    if i == "ev-policy-period":
        return f"Contrat du {fr(a['from'])} au {fr(a['to'])}"
    if i.startswith("ev-clause-"):
        return f"{a['clause_id']} : {CLAUSES.get(a['clause_id'], e.claim)}"
    if i == "ev-pdf-estimate-other":
        return f"Autre devis : {eur(a['amount_eur'])}"
    if i == "ev-pdf-statement":
        return e.claim.rstrip(".") if not a.get("incident_date") else f"Constat du {fr(a['incident_date'])}"
    if i == "ev-form-photo-history":
        return "Pièce déjà utilisée dans un autre dossier"
    if i == "ev-form-description":
        return e.claim.rstrip(".").replace(", ", ", côté ", 1)
    if e.source_type == "audio":
        said = {"collision": "un choc", "mechanical_failure": "une panne",
                "mixed": "un choc et une panne"}.get(a.get("incident_type"), "reçu")
        return "Message vocal : " + said + "".join(", " + fr(x) for x in a.get("dates", [])[:1])
    if e.source_type == "image" and "found" in a:
        return e.claim.rstrip(".")
    if e.source_type == "image":
        zone = {"portiere avant gauche": "portière avant gauche", "pare-chocs avant": "à l’avant",
                "arriere": "à l’arrière"}.get(a["zone"], a["zone"])
        return (f"Aucun dommage visible {zone}" if a["severity"] == "none"
                else f"Dommage visible, {zone}")
    return e.claim


def make(case):
    s, d, claim = case.store, case.decision, case.claim
    kind = {"form": "form", "image": "image", "pdf": "pdf", "audio": "audio"}
    ev = [{"id": e.evidence_id, "kind": kind.get(e.source_type, "contract"), "text": label(e),
           "conf": e.confidence, "ref": e.source_ref,
           "src": SOURCES.get(e.evidence_id) or (["photo"] if e.source_type == "image" else
                                                 ["c-cl"] if "clause" in e.evidence_id else [])}
          for e in s.evidences]
    tags = [e for e in ev if not e["id"].startswith("ev-clause-") or e["id"] in d.citations]
    story = s.get("ev-form-description")     # un récit qui n'apprend rien n'encombre pas le tableau
    if story and not any(story.attributes.values()) and story.evidence_id not in d.citations:
        tags = [t for t in tags if t["id"] != story.evidence_id]

    # Fils rouges : les contradictions entre deux preuves
    amount, date = s.get("ev-form-amount"), s.get("ev-form-incident-date")
    est, per = s.get("ev-pdf-estimate-amount"), s.get("ev-policy-period")
    pairs = []
    for sig in s.fraud.signals if s.fraud.assessed else []:
        if sig.startswith("Montant"):
            base = est.attributes["amount_eur"]
            ratio = amount.attributes["amount_eur"] / base if base else None
            pairs.append(["ev-form-amount", "ev-pdf-estimate-amount",
                          f"{ratio:.1f} fois le devis".replace(".", ",") if ratio is not None else "devis nul"])
        elif sig.startswith("Devis"):
            pairs.append(["ev-form-incident-date", "ev-pdf-estimate-amount", "avant le sinistre"])
    short = {"zone": "zones différentes", "story": "récit différent",
             "audio_date": "date différente", "audio_type": "récit différent",
             "statement_date": "date différente", "statement_type": "récit différent",
             "quotes": "montants différents", "zone_told": "zones différentes", "reuse": "pièce déjà vue", "photo_date": "photo antérieure",
             "unusual": "situation particulière", "declared_low": "devis plus élevé"}
    pairs += [[*c["ids"], short[c["kind"]]] for c in contradictions(s) if c["kind"] in short]
    if date and per and not (per.attributes["from"] <= date.attributes["incident_date"]
                             <= per.attributes["to"]):
        pairs.append(["ev-form-incident-date", "ev-policy-period", "hors contrat"])

    kindf, pol = s.get("ev-form-incident-type"), case.policy or {}
    images = [f for f in claim["files"] if Path(f).suffix.lower() in IMAGES]
    docs = [f for f in claim["files"] if Path(f).suffix.lower() in DOCS]
    official = {"damage-left-side": "left", "damage-front-bumper": "front",
                "damage-rear-view": "rear"}
    cid = claim["claim_id"]
    photos = [official[Path(f).stem] for f in images if Path(f).stem in official]
    hit = len(photos) < len(images) and bool(damage(s))     # dommage vu sur une photo du client
    client = any("uploads" in Path(f).parts for f in docs)
    return {
        "r": {"ev": ev, "tags": tags, "f": d.fraud_score, "sig": d.fraud_signals,
              "issues": s.consistency.issues, "pairs": pairs, "decision": d.decision,
              "route": d.route, "cites": d.citations, "amount": d.eligible_amount_eur,
              "phrases": phrases(s, d)},
        "x": {"type": kindf.attributes["incident_type"] if kindf else claim["incident_type"],
              "date": claim["incident_date"], "amount": float(claim["amount_eur"]),
              "est": est is not None, "estAmt": est.attributes["amount_eur"] if est else 1850,
              "estDate": est.attributes.get("estimate_date", "") if est else "2026-11-18",
              "estNote": "Document reçu, montant non lu" if docs and not est else "",
              "photos": photos or (["left"] if hit else []), "hit": hit, "client": client,
              "estZone": " ".join(est.attributes.get("zones", [])) if est else "",
              "photoUrl": next((f"/claims/{cid}/files/{n}" for n, f in enumerate(claim["files"])
                                if f in images and Path(f).stem not in official), ""),
              "boxes": next((e.attributes["found"] for e in s.of("image") if e.attributes.get("found")
                             and e.source_ref == next((Path(f).name for f in images
                                                       if Path(f).stem not in official), "")), []),
              "pol": {"col": "collision_damage" in pol.get("coverage", []),
                      "from": pol.get("effective_from"), "to": pol.get("effective_to"),
                      "ded": pol.get("deductible_eur", 0), "id": claim["policy_id"]}},
        "files": [{"name": Path(f).name, "url": f"/claims/{cid}/files/{n}",
                   "kind": "image" if f in images else
                           "audio" if Path(f).suffix.lower() in AUDIO else "doc"}
                  for n, f in enumerate(claim["files"])],
    }


def phrases(s, d):
    """Chaque phrase de la décision, avec les preuves qui la soutiennent."""
    if d.decision == "covered":
        est, ded = s.get("ev-pdf-estimate-amount"), s.get("ev-policy-deductible")
        out = [["Collision pendant le contrat",
                ["ev-form-incident-date", "ev-policy-period", "ev-clause-c-01"]],
               ["Dommage confirmé par la photo",
                damage(s)
                + ["ev-policy-collision-coverage"]],
               [f"Devis de {eur(est.attributes['amount_eur'])}, moins "
                f"{eur(ded.attributes['deductible_eur'])} de franchise",
                ["ev-pdf-estimate-amount", "ev-policy-deductible", "ev-clause-c-05"]]]
    elif d.decision == "not_covered":
        out = [["Panne mécanique sans collision", ["ev-form-incident-type"]],
               ["exclue par la clause C-02", ["ev-clause-c-02"]]]
    elif d.route == "fraud_review":
        out = [["Le montant déclaré dépasse largement le devis",
                ["ev-form-amount", "ev-pdf-estimate-amount"]] if x.startswith("Montant") else
               ["La zone du devis n’est pas celle de la photo",
                [*damage(s), "ev-pdf-estimate-amount"]] if x.startswith("Zone") else
               ["Une photo a été prise avant le sinistre",
                [e.evidence_id for e in s.of("image")] + ["ev-form-incident-date"]] if x.startswith("Photo") else
               ["Une pièce a déjà servi dans un autre dossier",
                ["ev-form-photo-history"]] if x.startswith("Pièce") else
               ["Le devis est daté d’avant le sinistre",
                ["ev-form-incident-date", "ev-pdf-estimate-amount"]] for x in s.fraud.signals]
        out.append(["Un humain vérifie, sans accuser (C-04)", ["ev-clause-c-04"]])
    else:
        # Sans les codes techniques (« invalid_input : »...)
        seen = list(dict.fromkeys(simple(i) for i in s.consistency.issues))
        out = [[t, [e.evidence_id for e in s.of("image")] if "dommage" in t else []] for t in seen]
        out.append(["Rien n’est inventé : un humain décide (C-03)", ["ev-clause-c-03"]])
    return [[t, [i for i in ids if s.get(i)]] for t, ids in out]


def simple(issue):
    """Traduit une anomalie technique en phrase lisible."""
    low = issue.lower()
    for key, text in (("situation particulière", "Le récit mentionne une situation à examiner"),
                      ("devis dépasse", "Le devis dépasse largement le montant déclaré"),
                      ("un an après", "Le devis est daté plus d’un an après le sinistre"),
                      ("document annulé", "Le devis est annulé"), ("devise autre", "Le devis n’est pas en euros"),
                      ("montant incertain", "Le montant du devis scanné est incertain"),
                      ("autre document", "Un autre document est illisible"),
                      ("devis déposés", "Les devis ont des montants différents"),
                      ("constat", "Le constat contredit la déclaration"),
                      ("zone racontée", "La zone racontée n’est pas celle de la photo"),
                      ("dommage léger", "Le devis est élevé pour un dommage léger"),
                      ("ocr est", "Le montant du devis scanné est à confirmer"),
                      ("récit du client", "Le récit ne correspond pas au sinistre déclaré"),
                      ("message vocal", "Le message vocal contredit le formulaire"),
                      ("peut-être", "Le dommage sur la photo reste à confirmer"),
                      ("date du devis", "La date du devis est illisible"),
                      ("montant ambigu", "Le devis contient plusieurs totaux différents"),
                      ("zone réparée", "La zone du devis n’est pas celle de la photo"),
                      ("preuve rejetée", "Une preuve invalide a été rejetée"),
                      ("période de validité", "La période du contrat n’est pas fournie"),
                      ("devis absent", "Le devis manque"), ("aucun devis", "Le devis manque"),
                      ("aucune image", "Aucune image ne confirme le dommage"),
                      ("vision", "La photo n’a pas pu être analysée"),
                      ("montant introuvable", "Le montant du devis est illisible"),
                      ("pdf illisible", "Le devis est illisible"),
                      ("aucun texte", "Le devis est illisible"),
                      ("police inconnue", "Le numéro de police est inconnu"),
                      ("hors de la période", "Le sinistre est hors de la période du contrat"),
                      ("hors du périmètre", "Ce type de sinistre n’est pas automobile"),
                      ("montant déclaré", "Le montant déclaré dépasse largement le devis"),
                      ("photo antérieure", "Une photo a été prise avant le sinistre"),
                      ("devis antérieur", "Le devis est daté d’avant le sinistre"),
                      ("devis de carrosserie", "Le devis ne correspond pas à la panne"),
                      ("citation", "Une citation inventée a été rejetée")):
        if key in low:
            return text
    return "Une vérification technique a échoué"
