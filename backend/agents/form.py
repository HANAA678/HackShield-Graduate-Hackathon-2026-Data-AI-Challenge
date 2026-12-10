"""Agent formulaire : lit les champs déclarés, rien d'autre."""
from .. import reading
from ..evidence import sha256_data
from ..models import Evidence

KINDS = {"collision": "un choc est décrit", "mechanical_failure": "une panne est décrite",
         "mixed": "un choc et une panne sont décrits", None: "type de sinistre non précisé"}


def run(claim):
    origin = claim.get("origin", "formulaire")
    digest = sha256_data({k: v for k, v in claim.items() if k not in ("files", "origin")})

    def make(name, path, value, text, key):
        return Evidence(evidence_id="ev-form-" + name, source_type="form", confidence=1,
                        source_ref=f"{origin}{'' if '#' in origin else '#'}/{path}", claim=text,
                        attributes={key: value},
                        trace={"method": "Lecture directe du champ", "document": origin.split("#")[0],
                               "excerpt": f"{path} = {value}", "sha256": digest})

    out = [
        make("incident-date", "incident/date", claim["incident_date"],
             f"Le sinistre est déclaré le {claim['incident_date']}.", "incident_date"),
        make("incident-type", "incident/type", claim["incident_type"],
             f"Type de sinistre déclaré : {claim['incident_type']}.", "incident_type"),
        make("amount", "estimated_amount_eur", float(claim["amount_eur"]),
             f"Montant déclaré : {claim['amount_eur']} EUR.", "amount_eur"),
    ]
    text = claim.get("description", "").strip()
    if text:
        # Le récit est lu par des règles : confiance moyenne, et « inconnu » en cas de doute.
        kind, where = reading.incident_kind(text), reading.zones(text)
        e = make("description", "incident/description", text, "Récit du client : "
                 + KINDS[kind] + (f", {' '.join(where)}" if where else "") + ".", "text")
        e.confidence = 0.75
        e.attributes = {"incident_type": kind, "zones": where,
                        **({"unusual": True} if reading.unusual(text) else {})}
        e.trace["method"] = "Règles de lecture du récit (pas de modèle de langage)"
        e.trace["excerpt"] = text[:300]
        out.append(e)
    if claim.get("reused"):
        e = make("photo-history", "photos", True,
                 "Une photo ou un document de ce dossier a déjà servi dans un autre dossier.", "reused")
        e.trace["method"] = "Comparaison des fichiers déposés : empreinte SHA-256 et empreinte visuelle"
        e.trace["excerpt"] = None
        out.append(e)
    return out
