"""Agrégateur de fraude : signaux explicables, jamais une accusation.

La clause C-04 demande une revue fraude dès qu'il y a UNE contradiction matérielle. Le poids
d'un signal est donc choisi pour qu'un seul suffise à atteindre le seuil. Les signaux se
combinent ainsi : score = 1 - (1 - base) x produit(1 - poids). Le score reste sous 1."""
from ..models import Fraud

BASE, WEIGHT = 0.12, 0.56       # un signal : 0,61 ; deux : 0,83 ; trois : 0,93
THRESHOLD = 0.60
RATIO = 1.5                     # montant déclaré / devis
MATERIAL = ("amount", "estimate_date", "zone", "reuse", "photo_date")


def run(store):
    from .audit import contradictions
    kind = store.get("ev-form-incident-type")
    if not (store.get("ev-form-amount") and kind and store.get("ev-form-incident-date")):
        return Fraud(signals=["Formulaire incomplet : score non évalué."])
    if kind.attributes["incident_type"] != "collision":
        # Panne mécanique : le devis carrosserie ne concerne pas l'événement déclaré.
        return Fraud(score=BASE, signals=[], assessed=True)
    if not store.get("ev-pdf-estimate-amount"):
        return Fraud(signals=["Devis absent : score non évalué."])
    found = [c for c in contradictions(store) if c["kind"] in MATERIAL]
    score = 1 - (1 - BASE) * (1 - WEIGHT) ** len(found)
    return Fraud(score=round(score, 2), assessed=True,
                 signals=[f"{c['signal']} ({', '.join(c['ids'])})." for c in found])
