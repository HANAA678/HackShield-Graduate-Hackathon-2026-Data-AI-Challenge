"""Rédacteur : ne reçoit que la décision."""


def run(d):
    if d.decision == "covered":
        body = (f"Votre sinistre est pris en charge. L'indemnité proposée est de "
                f"{d.eligible_amount_eur:g} EUR, franchise déduite (clauses C-01 et C-05).")
    elif d.decision == "not_covered":
        body = ("Votre sinistre n'est pas couvert : une panne mécanique sans collision est "
                "exclue (clause C-02). Vous pouvez demander un réexamen.")
    elif d.route == "fraud_review":
        body = ("Votre dossier fait l'objet d'un examen complémentaire, car certains éléments "
                "ne concordent pas (clause C-04). Un gestionnaire vous contactera.")
    else:
        body = ("Votre dossier doit être complété ou examiné par un gestionnaire "
                "(clause C-03). Nous vous indiquerons les pièces nécessaires.")
    return ("PROJET DE LETTRE - DONNÉES FICTIVES\n\nMadame, Monsieur,\n\n"
            f"Dossier {d.claim_id}. {body}\n\nCordialement,\nVeriClaim Mutual (assureur fictif)")
