"""Auditeur : compare les preuves entre elles. Il ne lit que l'EvidenceStore."""
from datetime import date as day_of
from .. import reading
from ..models import Consistency
from .fraud import RATIO

STORY = ("story", "audio_date", "audio_type", "statement_date", "statement_type",
         "quotes", "zone_told", "unusual", "declared_low")       # à vérifier par un humain, sans soupçon de fraude
UNCLEAR = 0.6                   # confiance de la transcription, choisie à la main
LATE = 365                      # jours : au-delà, un devis ne décrit plus sûrement ce sinistre
HIGH_QUOTE = 5000               # un devis au-dessus, pour un dommage léger, mérite un regard


def value(store, evidence_id, key):
    e = store.get(evidence_id)
    return e.attributes.get(key) if e else None


def damage(store):
    return [e.evidence_id for e in store.of("image")
            if e.attributes.get("severity") not in (None, "none", "uncertain")]


def scan_to_confirm(store):
    """Un chiffre lu par OCR ne suffit pas à payer : il doit coïncider avec le montant déclaré."""
    est, declared = store.get("ev-pdf-estimate-amount"), value(store, "ev-form-amount", "amount_eur")
    return bool(est and est.attributes.get("ocr") and (
        declared is None or abs(est.attributes["amount_eur"] - declared) > 0.01 * declared))


def unclear_voice(store):
    return [e.evidence_id for e in store.of("audio") if e.confidence < UNCLEAR]


def late(store):
    a = value(store, "ev-form-incident-date", "incident_date")
    b = value(store, "ev-pdf-estimate-amount", "estimate_date")
    try:
        return bool(a and b and (day_of.fromisoformat(b) - day_of.fromisoformat(a)).days > LATE)
    except ValueError:
        return True


def contradictions(store):
    """Paires de preuves qui se contredisent : [{"ids", "kind", "text"}]."""
    out = []
    kind = value(store, "ev-form-incident-type", "incident_type")
    date = value(store, "ev-form-incident-date", "incident_date")
    amount = value(store, "ev-form-amount", "amount_eur")
    est = value(store, "ev-pdf-estimate-amount", "amount_eur")
    est_date = value(store, "ev-pdf-estimate-amount", "estimate_date")
    period = store.get("ev-policy-period")

    def add(a, b, name, text, signal=""):
        out.append({"ids": [a, b], "kind": name, "text": text, "signal": signal})

    if kind == "collision" and amount is not None and est is not None and amount / max(est, 1) > RATIO:
        add("ev-form-amount", "ev-pdf-estimate-amount", "amount",
            f"Le montant déclaré vaut {amount / max(est, 1):.1f} fois le devis.".replace(".", ",", 1),
            f"Montant déclaré {amount / max(est, 1):.1f} fois supérieur au devis")
    if kind == "collision" and date and est_date and est_date < date:
        add("ev-form-incident-date", "ev-pdf-estimate-amount", "estimate_date",
            "Le devis est daté d'avant le sinistre.", "Devis antérieur au sinistre")
    for e in store.of("image") if kind == "collision" else []:
        if date and (e.attributes.get("taken_date") or date) < date:
            add(e.evidence_id, "ev-form-incident-date", "photo_date",
                "Une photo a été prise avant le sinistre.", "Photo antérieure au sinistre")
            break
    # Zone réparée contre zone abîmée sur les photos. Une seule photo concordante suffit.
    hurt = [e for e in store.of("image") if e.evidence_id in damage(store)]
    seen = [reading.zones(e.attributes.get("zone", ""), field=True) for e in hurt]
    repaired = value(store, "ev-pdf-estimate-amount", "zones") or []
    if kind == "collision" and seen and all(reading.zones_clash(z, repaired) for z in seen):
        add(hurt[0].evidence_id, "ev-pdf-estimate-amount", "zone",
            "La zone du devis n'est pas celle de la photo.",
            "Zone réparée différente de la photo")
    if date and period and not period.attributes["from"] <= date <= period.attributes["to"]:
        add("ev-form-incident-date", "ev-policy-period", "period",
            "Le sinistre est hors de la période de la police.")
    if kind and kind != "collision" and est is not None:
        add("ev-form-incident-type", "ev-pdf-estimate-amount", "unrelated",
            "Le devis de carrosserie ne correspond pas au sinistre déclaré.")
    if store.get("ev-form-photo-history"):
        add("ev-form-photo-history", "ev-form-incident-date", "reuse",
            "Une pièce a déjà servi dans un autre dossier.", "Pièce déjà utilisée ailleurs")
    if store.get("ev-pdf-estimate-other"):
        add("ev-pdf-estimate-amount", "ev-pdf-estimate-other", "quotes",
            "Les devis déposés ont des montants différents.")
    stated, kind_stated = (value(store, "ev-pdf-statement", k) for k in ("incident_date", "incident_type"))
    if stated and date and stated != date:
        add("ev-pdf-statement", "ev-form-incident-date", "statement_date",
            "La date du constat diffère de la date déclarée.")
    if kind_stated in ("collision", "mixed") and kind == "mechanical_failure":
        add("ev-pdf-statement", "ev-form-incident-type", "statement_type",
            "Le constat ne correspond pas au type de sinistre déclaré.")
    # Zone racontée (récit, constat, message vocal) contre zone photographiée
    for source in ("ev-form-description", "ev-pdf-statement", "ev-audio-statement"):
        told_zones = value(store, source, "zones") or []
        if kind == "collision" and seen and all(reading.zones_clash(z, told_zones) for z in seen):
            add(source, hurt[0].evidence_id, "zone_told",
                "La zone racontée n'est pas celle de la photo.")
            break
    if value(store, "ev-form-description", "unusual"):
        add("ev-form-description", "ev-form-incident-type", "unusual",
            "Le récit mentionne une situation particulière (vol, alcool, acte volontaire) : à examiner.")
    if kind == "collision" and amount is not None and est and est / max(amount, 1) > RATIO:
        add("ev-form-amount", "ev-pdf-estimate-amount", "declared_low",
            "Le devis dépasse largement ce que le client a déclaré.")
    # Récit et message vocal contre formulaire
    told = value(store, "ev-form-description", "incident_type")
    if kind == "mechanical_failure" and store.get("ev-form-description") and told is None:
        add("ev-form-description", "ev-form-incident-type", "story",
            "Le récit du client ne permet pas de confirmer la panne déclarée.")
    if (kind == "mechanical_failure" and told in ("collision", "mixed")
            or kind == "collision" and told == "mechanical_failure"):
        add("ev-form-description", "ev-form-incident-type", "story",
            "Le récit du client ne correspond pas au type de sinistre déclaré.")
    heard, spoken = (value(store, "ev-audio-statement", "dates"),
                     value(store, "ev-audio-statement", "incident_type"))
    if heard and date and date not in heard:
        add("ev-audio-statement", "ev-form-incident-date", "audio_date",
            "La date du message vocal diffère de la date déclarée.")
    if (kind == "mechanical_failure" and spoken in ("collision", "mixed")
            or kind == "collision" and spoken == "mechanical_failure"):
        add("ev-audio-statement", "ev-form-incident-type", "audio_type",
            "Le message vocal ne correspond pas au type de sinistre déclaré.")
    return out


def basis(store):
    """Preuves qui motivent une revue humaine : contradictions, manques et doutes."""
    ids = [i for c in contradictions(store) for i in c["ids"]] + unclear_voice(store)
    kind = value(store, "ev-form-incident-type", "incident_type")
    if kind != "mechanical_failure":
        if not store.get("ev-pdf-estimate-amount"):
            ids.append("ev-form-amount")                # montant déclaré sans justificatif
        if not damage(store):
            ids += [e.evidence_id for e in store.of("image")] or ["ev-form-incident-type"]
        est = store.get("ev-pdf-estimate-amount")
        if est and (not est.attributes.get("estimate_date") or est.attributes.get("other_unread")
                    or scan_to_confirm(store) or late(store)):
            ids.append("ev-pdf-estimate-amount")
        if est and est.attributes["amount_eur"] > HIGH_QUOTE:
            ids += ["ev-pdf-estimate-amount", *damage(store)]
        if store.get("ev-policy-scope"):
            ids += ["ev-form-incident-type", "ev-policy-scope"]
    if not store.get("ev-policy-period"):
        ids += ["ev-form-incident-date", "ev-policy-collision-coverage", "ev-policy-scope"]
    if not store.fraud.assessed:
        ids += ["ev-form-amount", "ev-pdf-estimate-amount"]
    return [i for i in dict.fromkeys(ids) if store.get(i)] or [
        e.evidence_id for e in store.of("form")]


def run(store, errors):
    issues, status = list(errors), "ambiguous" if errors else "consistent"
    kind = value(store, "ev-form-incident-type", "incident_type")
    if kind == "collision":
        if not store.get("ev-pdf-estimate-amount"):
            issues.append("Aucun devis exploitable.")
        if not damage(store):
            doubt = any(e.attributes.get("severity") == "uncertain" for e in store.of("image"))
            issues.append("La photo montre peut-être un dommage : à confirmer." if doubt
                          else "Aucune image ne confirme un dommage.")
        est = store.get("ev-pdf-estimate-amount")
        if est and not est.attributes.get("estimate_date"):
            issues.append("La date du devis n'a pas été trouvée.")
        if late(store):
            issues.append("Le devis est daté plus d'un an après le sinistre.")
        hurt = [e for e in store.of("image") if e.evidence_id in damage(store)]
        if est and hurt and est.attributes["amount_eur"] > HIGH_QUOTE and all(
                e.attributes.get("severity") == "minor" for e in hurt):
            issues.append("Devis élevé pour un dommage léger : à vérifier.")
        if est and est.attributes.get("other_unread"):
            issues.append("Un autre document déposé n'a pas pu être lu.")
        if scan_to_confirm(store):
            issues.append("Devis scanné : le montant lu par OCR est à confirmer.")
    if unclear_voice(store):
        issues.append("Le message vocal est mal entendu : à confirmer.")
    has_policy = store.get("ev-policy-deductible")
    if has_policy and not store.get("ev-policy-period"):
        issues.append("La période de validité de la police n'est pas fournie.")
    if issues:
        status = "ambiguous"
    for c in contradictions(store):
        status = "inconsistent"
        if c["kind"] == "unrelated":
            issues.append("Le devis de carrosserie ne correspond pas à la panne déclarée.")
        elif c["kind"] == "period":
            issues.append("Date du sinistre hors de la période de la police.")
        elif c["kind"] in STORY:
            issues.append(c["text"])
    if store.fraud.signals and store.fraud.assessed:
        issues += store.fraud.signals
        status = "inconsistent"
    return Consistency(status=status, issues=list(dict.fromkeys(issues)))
