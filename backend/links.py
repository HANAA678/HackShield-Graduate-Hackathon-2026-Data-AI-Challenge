"""Liens entre les preuves : ce qui se confirme, ce qui se contredit.

Les contradictions viennent de l'auditeur. Une confirmation est un accord vérifié entre deux pièces
différentes ; elle n'ajoute rien au score, elle aide le gestionnaire à comprendre."""
from . import reading
from .agents.audit import contradictions, damage, value
from .agents.fraud import RATIO


def make(store):
    out = [{"a": c["ids"][0], "b": c["ids"][1], "ok": False, "text": c["text"]}
           for c in contradictions(store)]
    clash = {frozenset(c["ids"]) for c in contradictions(store)}

    def agree(a, b, test, text):
        if store.get(a) and store.get(b) and test and frozenset((a, b)) not in clash:
            out.append({"a": a, "b": b, "ok": True, "text": text})

    kind = value(store, "ev-form-incident-type", "incident_type")
    day = value(store, "ev-form-incident-date", "incident_date")
    declared, est = (value(store, "ev-form-amount", "amount_eur"),
                     value(store, "ev-pdf-estimate-amount", "amount_eur"))
    period = store.get("ev-policy-period")
    if kind == "collision":
        agree("ev-form-amount", "ev-pdf-estimate-amount",
              declared is not None and est is not None and declared / max(est, 1) <= RATIO,
              "Le montant déclaré est proche du devis.")
        agree("ev-form-incident-date", "ev-pdf-estimate-amount",
              day and (value(store, "ev-pdf-estimate-amount", "estimate_date") or "") >= day,
              "Le devis est daté d'après le sinistre.")
        zones = value(store, "ev-pdf-estimate-amount", "zones") or []
        for i in damage(store):
            seen = reading.zones(value(store, i, "zone") or "", field=True)
            agree(i, "ev-pdf-estimate-amount", set(seen) & set(zones),
                  "La photo et le devis montrent la même zone.")
            agree("ev-form-description", i,
                  set(seen) & set(value(store, "ev-form-description", "zones") or []),
                  "Le récit et la photo indiquent la même zone.")
            agree("ev-form-incident-type", i, True, "La photo montre un dommage, comme déclaré.")
    agree("ev-form-incident-date", "ev-policy-period",
          day and period and period.attributes["from"] <= day <= period.attributes["to"],
          "Le sinistre a eu lieu pendant le contrat.")
    for source, name in (("ev-form-description", "Le récit"), ("ev-audio-statement", "Le message vocal"),
                         ("ev-pdf-statement", "Le constat")):
        agree(source, "ev-form-incident-type",
              kind and value(store, source, "incident_type") == kind,
              f"{name} confirme le type de sinistre.")
    agree("ev-audio-statement", "ev-form-incident-date",
          day in (value(store, "ev-audio-statement", "dates") or []), "Le message vocal confirme la date.")
    agree("ev-pdf-statement", "ev-form-incident-date",
          day and value(store, "ev-pdf-statement", "incident_date") == day, "Le constat confirme la date.")
    return out
