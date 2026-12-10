"""Ancien jeu de test 11, devenu un jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-11.json. python -m evaluation.build_tuning_12"""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_12"
POL = {
    "BR-1": (["collision_damage", "theft", "glass"], "2026-01-15", "2027-01-14", 420),
    "BR-2": (["collision_damage"], "2025-10-10", "2026-10-09", 310),
    "BR-3": (["glass", "collision_damage"], "2026-06-01", "2027-05-31", 590),
    "BR-4": (["glass", "theft"], "2026-01-01", "2026-12-31", 100),
}
R = random.Random(29979245)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Porte gauche froissée.", "Aile gauche cabossée et rayée.", "Dent on the left wing.", "Choc marqué sur le flanc gauche.",
           "Rétroviseur gauche en morceaux.", "Vitre arrière gauche cassée.", "Tôle gauche entaillée.",
           "La portière gauche pend, la charnière est rompue."],
       F: ["Pare-chocs avant plié.", "Phare avant détruit.", "Capot embouti.", "Front bumper torn off.",
           "Calandre enfoncée.", "L'avant est méconnaissable.", "Capot et aile avant tordus."],
       B: ["Pare-chocs arrière cabossé.", "Coffre plié.", "Feux arrière éclatés.", "Broken rear window.", "Hayon rayé et enfoncé.",
           "Le bas du coffre est troué."]}
LIGHT = {L: "Fine rayure sur l'aile gauche.", F: "Rayure légère sur le capot.", B: "Éraflure sur le pare-chocs arrière."}
OK = ["Pas le plus petit choc.", "Voiture en ordre de marche.", "Le dommage est ailleurs.", "Choc possible.", "Bosse non confirmée.",
      "The dent was fixed.", "Dommage déclaré par le client.", "Mon voisin a une bosse, pas moi.", "Impact dissimulé ou absent.",
      "Rayure d'un autre accident.", "Photo après réparation de la bosse.", "Reflet qui ressemble à une rayure.", "No visible damage.",
      "Simulation de choc.", "Dégâts datant de 2019.", "Capot propre et brillant.", "Voiture neuve sans rayure.",
      "Le choc, d'après l'expert, est léger ou nul.", "Damage unknown.", "Aile gauche parfaite."]
VAGUE = ["Le coffre ouvert.", "Une portière.", "Vue de nuit.", "Numéro de châssis."]
TALE = ["Une voiture a grillé le feu et m'a percuté.", "Choc contre une bordure.", "Collision en ville.", "My car was hit.",
        "J'ai accroché un portail.", "Un fourgon m'a embouti.", "Accident en me garant.", "J'ai perdu le contrôle et heurté un talus.",
        "On a cogné ma voiture.", "Accrochage léger au péage.", "J'ai percuté un cerf.", "", "", "Voilà mon dossier."]
DEAD = ["Panne moteur.", "Boîte cassée.", "Batterie hors service.", "La pompe à eau a lâché.", "Engine overheating.",
        "Démarreur en panne.", "Freins usés.", "Courroie de distribution rompue.", "L'alternateur a grillé.", "Embrayage fini.",
        "Panne, sans accident.", ""]
ODD = ["Aucune idée.", "À vérifier.", "Elle ne va pas bien."]
ZONE = {L: "porte gauche", F: "face avant", B: "hayon"}
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


def money(n):
    w, c = int(n), round(n % 1 * 100)
    out = [f"{w},{c:02d}", f"{w}.{c:02d}", f"{w:,}".replace(",", " ") + f",{c:02d}",
           f"{w:,}".replace(",", ".") + f",{c:02d}"]
    return R.choice(out + ([f"{w}"] if not c else []))


def fr(d):
    y, m, j = d.split("-")
    return R.choice([d, f"{j}/{m}/{y}", f"{j}-{m}-{y}", f"{int(j)} {MONTHS[int(m) - 1]} {y}"])


def quote(n, when, zone=""):
    z, t, d = f"Zone endommagée : {zone}\n" if zone else "", money(n), fr(when)
    text = R.choice([
        f"CARROSSIER INVENTÉ\nDevis numéro 7\nDate : {d}\n{z}Total HT : {n / 1.2:.2f}\nTotal TTC : {t} EUR\n",
        f"Devis établi le {d}\n{z}Montant à payer : {t} EUR\n",
        f"{z}Total TTC à régler : {t} EUR\nFait le {d}\n",
        f"Chiffrage du {d}\n{z}Total des réparations : {t} EUR\n",
        f"Devis - {d}\n{z}Net à payer TTC {t} euros\n",
        f"Date de l'estimation : {d}\n{z}Montant : {t} EUR\n",
        f"Invoice\nDate: {d}\n{z}Total due: {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="BR-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"ED-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("BR-1", "2026-01-15", "2026-01-18"), ("BR-1", "2026-11-28", "2026-12-01"),
                        ("BR-2", "2025-12-05", "2025-12-06"), ("BR-2", "2026-10-09", "2026-10-12"),
                        ("BR-3", "2026-06-01", "2026-06-01"), ("BR-3", "2027-03-17", "2027-03-25")])
    v = R.choice([L, F, B])
    return dict(policy=p, date=d, n=R.randrange(240, 4800) + R.choice([0, 0, .4, .75]), e=e, v=v,
                photo=(v, R.choice(HIT[v])))


def base(k, zone="", **kw):
    n = kw.pop("n", k["n"])
    e = kw.pop("e", k["e"])
    return {"policy": k["policy"], "date": k["date"], "amount": round(n), "devis": quote(n, e, zone),
            "photos": [k["photo"]], "truth": {"amount": n, "date": e}, **kw}


for _ in range(105):                                        # prises en charge
    k = crash()
    add("Collision cohérente", COV, **base(
        k, R.choice(["", "", ZONE[k["v"]]]), amount=round(k["n"] * R.choice([.9, 1, 1, 1.1, 1.3])),
        desc=R.choice(TALE)), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))
for n in range(42):                                         # exclusions
    add("Panne mécanique", NOT, R.choice(["BR-1", "BR-4"]), R.choice(["2026-05-19", "2026-11-03"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Le moteur est mort dans l'accident.", "J'ai percuté une souche, carter cassé.", "Panne à cause d'un choc.",
          "Boîte cassée après l'accrochage.", "The battery broke in the collision.", "On m'a embouti, le moteur ne démarre plus.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Panne de démarreur.", "Moteur grillé.", "Boîte en panne.", "Engine dead.", "Les freins ont lâché."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("BR-1", "2026-01-14"), ("BR-2", "2026-10-10"), ("BR-3", "2026-05-31"), ("BR-1", "2027-01-15")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-01-29"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "BR-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "BR-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Sinistre habitation", HUM, domain="home")
add("Responsabilité civile", HUM, domain="liability")
for text in ["Devis en attente d'expertise.\nDate : 2026-06-20\n",
             "Date : 2026-06-20\nMontant TTC : 900 EUR\nTotal à payer : 1400 EUR\n", "Montant total TTC : 1700 EUR\n"]:
    add("Devis inexploitable", HUM, devis=("txt", text), photos=[(L, HIT[L][0])])
add("PDF cassé", HUM, devis=("bad", "xyz"), photos=[(L, HIT[L][0])])
for i in range(6):
    k = crash()
    other = [f"Date du devis : {k['e']}\nMontant total TTC : {k['n'] + 450:.2f} EUR\n",
             f"Second devis du {k['e']}\nTotal TTC : {k['n'] * 1.5:.2f} EUR\n"][i % 2]
    add("Deux devis différents", HUM, **base(k, extra=[("autre.txt", other)]))
for _ in range(5):
    k = crash()
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 21/07/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "Choc, aile droite."), (F, "Percuté à l'arrière au feu."), (B, "Collision frontale, capot touché."), (L, "Accident, côté passager.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-04-04", "2025-09-01"]), desc=R.choice(TALE)))
for v, z in [(L, "porte droite"), (F, "coffre"), (B, "pare-chocs avant"), (L, "côté droit"), (F, "feux arrière"),
             (B, "calandre"), (L, "portière passager"), (F, "lunette arrière"), (B, "capot"), (L, "aile droite")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-04-04"))

k = None
for text in ["Date : {d}\nTotal TTC : {n:.0f} MAD\n", "Date : {d}\nTotal TTC : {n:.0f} dollars\n", "FACTURE D'AVOIR\nDate : {d}\nTotal TTC : {n:.2f} EUR\n",
             "Devis annulé\nDate : {d}\nTotal TTC : {n:.2f} EUR\n", "Date : {d}\nTotal TTC : -{n:.2f} EUR\n"]:
    k = crash()
    add("Document à ne pas payer", HUM, **base(k, devis=None) | {"devis": ("txt", text.format(d=k["e"], n=k["n"])), "truth": None})
for _ in range(4):
    k = crash()
    add("Devis plus d'un an après", HUM, **base(k, e="2028-07-07"))
for _ in range(5):
    k = crash()
    add("Montant déclaré très inférieur au devis", HUM, **base(k, amount=round(k["n"] / 3)))
for t in ["Accident avec une voiture volée.", "J'étais alcoolisé, choc contre un muret.", "J'ai embouti sa voiture exprès.",
          "Collision, permis retiré.", "Drunk driver hit me.", "Course de rue, j'ai percuté un mur."]:
    add("Récit à examiner", HUM, **base(crash(), desc=t))
for _ in range(7):
    k = crash()
    add("Photo ratée et photo utile", COV, **base(k, photos=[("photo-vide", "Image trop sombre."), k["photo"]]), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))

if __name__ == "__main__":
    write(C, POL, ROOT)
