"""Premier jeu synthétique (43 dossiers) : python -m evaluation.build_dataset

Il a servi de test à la V13. Ses erreurs ont guidé les corrections de la V14 : il est donc devenu
un jeu de RÉGLAGE. Les chiffres officiels viennent de build_test.py.

Les réponses attendues (`expect`) viennent de la lecture du contrat (clauses C-01 à C-05), et
ont été écrites AVANT d'exécuter le moteur sur ces dossiers. Elles ne doivent pas être ajustées
ensuite : une erreur du moteur doit rester visible."""
import json
from pathlib import Path

ROOT = Path(__file__).parent / "dataset"
POL = {  # polices propres à ce jeu, différentes des polices officielles
    "EV-1": (["collision_damage", "theft"], "2026-03-01", "2027-02-28", 250),
    "EV-2": (["collision_damage"], "2026-01-15", "2026-09-30", 600),
    "EV-3": (["third_party_liability"], "2026-01-01", "2026-12-31", 0),
    "EV-4": (["collision_damage", "glass"], "2025-07-01", "2026-06-30", 1200),
    "EV-5": (["collision_damage"], "2026-01-01", "2026-12-31", 0),
}
COV, NOT = ("covered", "automatic"), ("not_covered", "automatic")
HUM, FRA = ("undetermined", "human_review"), ("undetermined", "fraud_review")
LEFT = ("damage-left-side", "Zone rouge visible sur la portiere avant gauche.")
FRONT = ("damage-front-bumper", "Rayures profondes et pare-chocs enfonce.")
REAR = ("damage-rear-view", "Choc important sur le hayon.")
CLEAN = ("damage-front-bumper", "Vehicule de face, carrosserie intacte.")


def est(amount, date="2026-05-12", label="Montant total TTC", when="Date du devis", pdf=False):
    text = f"DEVIS DE REPARATION (fictif)\n{label}: {amount} EUR\n{when}: {date}\n"
    return ("pdf" if pdf else "txt", text)


C = []


def add(why, expect, policy="EV-1", date="2026-05-10", kind="collision", amount=2000,
        devis=est("2000"), photos=(LEFT,), domain="auto", desc="", pay=None):
    C.append(dict(id=f"EVAL-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy,
                  date=date, kind=kind, amount=amount, devis=devis, photos=list(photos),
                  domain=domain, desc=desc))


# --- Prises en charge (C-01, C-05) ---
add("Dossier simple", COV, pay=1750)
add("Devis en PDF", COV, devis=est("2000", pdf=True), pay=1750)
add("Montant avec virgule", COV, amount=1235, devis=est("1 234,50"), pay=984.5)
add("Montant avec point des milliers", COV, amount=2340, devis=est("2.340,00"), pay=2090)
add("Premier jour du contrat", COV, date="2026-03-01", pay=1750)
add("Dernier jour du contrat", COV, policy="EV-2", date="2026-09-30",
    devis=est("2000", "2026-10-02"), pay=1400)
add("Franchise nulle", COV, policy="EV-5", pay=2000)
add("Montant déclaré un peu supérieur au devis", COV, amount=2400, pay=1750)
add("Pare-chocs rayé", COV, photos=[FRONT], pay=1750)
add("Choc arrière", COV, photos=[REAR], pay=1750)
add("Trois photos, un seul dommage", COV, photos=[LEFT, CLEAN, REAR], pay=1750)
add("Devis le jour du sinistre", COV, devis=est("2000", "2026-05-10"), pay=1750)
add("Franchise supérieure au devis : couvert, rien à verser", COV, policy="EV-4", amount=900,
    devis=est("900"), pay=0)
add("Devis qui écrit « Total à payer »", COV, devis=est("2000", label="Total à payer TTC"), pay=1750)
add("Date du devis au format français", COV, devis=est("2000", "12/05/2026"), pay=1750)
add("Photo décrite avec un mot inattendu", COV,
    photos=[("damage-left-side", "Tole froissee sur le flanc gauche.")], pay=1750)
# --- Exclusions (C-02) ---
add("Panne sans devis", NOT, kind="mechanical_failure", devis=None, photos=[])
add("Panne avec devis", NOT, kind="mechanical_failure", photos=[])
add("Panne, responsabilité civile seule", NOT, policy="EV-3", kind="mechanical_failure",
    devis=None, photos=[])
add("Panne avec photo d'une voiture intacte", NOT, kind="mechanical_failure", photos=[CLEAN])
add("Panne le dernier jour du contrat", NOT, policy="EV-4", date="2026-06-30",
    kind="mechanical_failure", devis=None, photos=[])
add("Panne très chère", NOT, kind="mechanical_failure", amount=18000, devis=est("18000"), photos=[])
# --- Revue humaine (C-03) ---
add("Panne qui aurait suivi un choc : récit contradictoire", HUM, kind="mechanical_failure",
    devis=None, photos=[], desc="Le moteur a cassé après un choc violent contre un trottoir.")
add("Devis manquant", HUM, devis=None)
add("Aucune photo", HUM, photos=[])
add("Photo sans dommage", HUM, photos=[CLEAN])
add("PDF illisible", HUM, devis=("bad", "pas un pdf"))
add("Photo vide", HUM, photos=[("damage-left-side", None)])
add("Police inconnue", HUM, policy="EV-9")
add("Sinistre habitation", HUM, domain="home")
add("Type de sinistre non prévu", HUM, kind="other")
add("Collision sans garantie collision", HUM, policy="EV-3")
add("Sinistre avant le début du contrat", HUM, date="2026-02-28")
add("Contrat expiré", HUM, policy="EV-2", date="2026-10-01", devis=est("2000", "2026-10-03"))
add("Devis sans montant", HUM, devis=("txt", "DEVIS\nA chiffrer apres demontage\n"))
# --- Revue fraude (C-04 : contradictions matérielles) ---
add("Montant 4 fois le devis et devis antérieur", FRA, amount=8000, devis=est("2000", "2026-05-01"))
add("Montant 10 fois le devis et devis antérieur", FRA, policy="EV-5", amount=9000,
    devis=est("900", "2026-04-20"))
add("Double contradiction, devis PDF", FRA, amount=6000,
    devis=est("1500", "2026-05-02", pdf=True))
add("Double contradiction, choc arrière", FRA, policy="EV-2", amount=7000, photos=[REAR],
    devis=est("2100", "2026-03-30"))
add("Montant 5 fois le devis seulement", FRA, amount=10000)
add("Devis antérieur de deux mois seulement", FRA, devis=est("2000", "2026-03-05"))
add("Devis daté de la veille", FRA, devis=est("2000", "2026-05-09"))
add("Montant 3 fois le devis, photo arrière", FRA, amount=6000, photos=[REAR])


def pdf_bytes(text):
    """PDF minimal d'une page, écrit sans bibliothèque."""
    lines = "".join(f"({x}) Tj 0 -20 Td " for x in text.split("\n") if x)
    stream = f"BT /F1 12 Tf 60 760 Td {lines}ET".encode("latin-1")
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R"
            b"/Resources<</Font<</F1 5 0 R>>>>>>",
            b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream),
            b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"]
    out, pos = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        pos.append(len(out))
        out += b"%d 0 obj%s endobj\n" % (n, o)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % p for p in pos)
    return out + b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, xref)


def write(C=C, POL=POL, ROOT=ROOT):
    cases = []
    for c in C:
        folder, files = ROOT / "files" / c["id"], []
        folder.mkdir(parents=True, exist_ok=True)
        if c["devis"]:
            kind, text = c["devis"]
            p = folder / ("devis.txt" if kind == "txt" else "devis.pdf")
            p.write_bytes(text.encode() if kind != "pdf" else pdf_bytes(
                text.replace("(", "\\(").replace(")", "\\)")))
            files.append(p.name)
        for stem, desc in c["photos"]:
            p = folder / f"{stem}.svg"
            p.write_text("" if desc is None else
                         f'<svg xmlns="http://www.w3.org/2000/svg"><desc>{desc}</desc></svg>',
                         encoding="utf-8")
            files.append(p.name)
        for name, text in c.get("extra", []):
            (folder / name).write_bytes(text.encode())
            files.append(name)
        cases.append({"claim_id": c["id"], "why": c["why"], "files": files,
                      "claim": {"domain": c["domain"], "policy_id": c["policy"],
                                "incident_date": c["date"], "incident_type": c["kind"],
                                "amount_eur": c["amount"], "description": c["desc"]},
                      "expect": {"decision": c["expect"][0], "route": c["expect"][1],
                                 "amount": c["pay"]},
                      **({"truth": c["truth"]} if c.get("truth") else {})})
    pol = {k: {"policy_id": k, "coverage": v[0], "effective_from": v[1], "effective_to": v[2],
               "deductible_eur": v[3]} for k, v in POL.items()}
    (ROOT / "cases.json").write_text(json.dumps({"policies": pol, "cases": cases}, indent=1,
                                                ensure_ascii=False), encoding="utf-8")
    print(len(cases), "dossiers")


if __name__ == "__main__":
    write()
