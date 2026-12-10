"""Troisième jeu de test (119 dossiers), devenu jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-3.json. python -m evaluation.build_tuning_4

Écrit APRÈS le dernier gel des règles. Formulations, polices, montants et devis diffèrent des
jeux de réglage. Les réponses attendues viennent du contrat (C-01 à C-05). Il ne sert qu'à
mesurer : ses erreurs sont publiées, pas corrigées."""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_4"
POL = {
    "PR-1": (["collision_damage", "theft"], "2026-01-10", "2027-01-09", 275),
    "PR-2": (["collision_damage"], "2025-06-01", "2026-05-31", 640),
    "PR-3": (["glass", "theft", "collision_damage"], "2026-07-01", "2027-06-30", 0),
    "PR-4": (["third_party_liability", "theft"], "2026-01-01", "2026-12-31", 50),
}
R = random.Random(271828)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Porte gauche lacérée sur toute sa longueur.", "Creux marqué sur l'aile gauche.",
           "Panneau gauche embouti.", "La peinture est rayée à gauche.",
           "Large dent on the left wing.", "Rétroviseur gauche pendant."],
       F: ["Grille avant fracassée.", "Pare-chocs avant disloqué.", "Capot froissé.",
           "Phare avant fêlé.", "Headlight smashed.", "Avant du véhicule endommagé."],
       B: ["Hayon tordu.", "Pare-chocs arrière rayé.", "Feux arrière cassés.",
           "Coffre qui ne ferme plus, tôle bosselée.", "Tailgate crushed."]}
OK = ["Le véhicule ne présente aucun dommage.", "Tout est normal.", "Aucune bosse visible.",
      "Car looks fine.", "Pas de rayure.", "Photo du véhicule à l'arrêt."]
TALE = ["Une camionnette m'a coupé la route et nous nous sommes heurtés.",
        "En sortant du garage, j'ai frotté le mur.", "Collision frontale à faible vitesse.",
        "On m'a percuté pendant que j'étais garé.", "J'ai freiné trop tard et tapé la voiture devant.",
        "Un sanglier a traversé la route.", "I was hit while waiting at the lights.",
        "Accident en chaîne sur la rocade.", "Ma voiture a été abîmée sur le parking.", ""]
DEAD = ["Moteur en panne au démarrage.", "L'embrayage patine puis plus rien.",
        "Casse du turbo en montée.", "Surchauffe, sans aucun choc.", "The engine seized.",
        "La voiture refuse de démarrer.", "Fuite d'huile importante.", "Panne électronique."]
ZONE = {L: "porte et aile gauches", F: "avant", B: "arriere"}


def money(n):
    w, c = int(n), round(n % 1 * 100)
    return R.choice([f"{w},{c:02d}", f"{w}.{c:02d}", f"{w:,}".replace(",", " ") + f",{c:02d}"])


MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


def fr(d):
    y, m, j = d.split("-")
    return R.choice([d, f"{j}/{m}/{y}", f"{j}-{m}-{y}", f"{int(j)} {MONTHS[int(m) - 1]} {y}"])


def quote(n, when, zone=""):
    z, t, d = f"Zone concernée : {zone}\n" if zone else "", money(n), fr(when)
    text = R.choice([
        f"Devis n° {R.randrange(9999)} du {d}\n{z}Fournitures HT : {n * .5:.2f}\nMain d'œuvre HT : {n / 1.2 - n * .5:.2f}\nTotal T.T.C. : {t} EUR\n",
        f"Carrosserie Fictive\n{z}Montant total TTC : {t} €\nCasablanca, le {d}\n",
        f"Date du devis : {d}\n{z}TOTAL TTC : {t} €\n",
        f"Devis établi le {d}\n{z}Acompte versé : 100 EUR\nTotal à payer : {t} EUR\n",
        f"Date : {d}\n{z}Montant HT : {n / 1.2:.2f}\nMontant TTC : {t}\n",
        f"Estimation du {d}\n{z}Remise 5 %\nNet à payer TTC : {t} EUR\n",
    ]).replace("œ", "oe")
    return (R.choice(["txt", "pdf"]), text.replace("€", "EUR"))


C = []


def add(why, expect, policy="PR-1", date="2026-09-09", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None):
    C.append(dict(id=f"EVAL-T{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy,
                  date=date, kind=kind, amount=amount, devis=devis, photos=list(photos),
                  domain=domain, desc=desc))


def crash():
    p, d, e = R.choice([("PR-1", "2026-04-22", "2026-04-25"), ("PR-2", "2026-02-14", "2026-03-02"),
                        ("PR-3", "2026-12-05", "2026-12-07"), ("PR-2", "2026-05-31", "2026-06-01"),
                        ("PR-1", "2026-01-10", "2026-01-10")])
    v = R.choice([L, F, B])
    return dict(policy=p, date=d, n=R.randrange(250, 8000) + R.choice([0, .5]), e=e, v=v,
                photo=(v, R.choice(HIT[v])))


def base(k, **kw):
    return {"policy": k["policy"], "date": k["date"], "amount": round(k["n"]),
            "devis": quote(k["n"], k["e"]), "photos": [k["photo"]], **kw}


for _ in range(42):                                         # prises en charge
    k = crash()
    add("Collision cohérente", COV, **base(
        k, amount=round(k["n"] * R.choice([.8, 1, 1.1, 1.4])), desc=R.choice(TALE),
        devis=quote(k["n"], k["e"], R.choice(["", ZONE[k["v"]]]))),
        pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))
for n in range(18):                                         # exclusions
    add("Panne mécanique", NOT, R.choice(["PR-1", "PR-4"]), R.choice(["2026-05-05", "2026-11-30"]),
        "mechanical_failure", R.randrange(3, 70) * 100, desc=R.choice(DEAD + [""]))
for _ in range(5):                                          # revues humaines
    add("Devis absent", HUM, **base(crash(), devis=None, desc=R.choice(TALE)))
for _ in range(3):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK:
    k = crash()
    add("Photo sans dommage", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["La panne est apparue juste après le choc avec l'autre véhicule.",
          "J'ai cogné un rocher, puis fuite d'huile.", "On m'a volé le pot d'échappement.",
          "Car broke down after it was hit by a truck.", "La grêle a tout cassé."]:
    add("Panne déclarée, autre récit", HUM, kind="mechanical_failure", desc=t)
for t in ["La boîte de vitesses a lâché.", "Moteur hors service, aucun choc.",
          "Turbo cassé en roulant.", "The gearbox failed."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("PR-2", "2026-06-01"), ("PR-3", "2026-06-30"), ("PR-1", "2027-01-10")]:
    add("Hors période", HUM, p, d, devis=quote(1800, "2027-01-20"), photos=[(L, HIT[L][3])])
add("Garantie collision absente", HUM, "PR-4", devis=quote(2000, "2026-09-12"), photos=[(L, HIT[L][3])])
add("Police inconnue", HUM, "INCONNUE", devis=quote(2000, "2026-09-12"), photos=[(L, HIT[L][3])])
add("Sinistre habitation", HUM, domain="home")
add("Devis sans montant", HUM, devis=("txt", "Date : 2026-09-12\nMontant à confirmer\n"), photos=[(L, HIT[L][3])])
add("Photo vide", HUM, devis=quote(2000, "2026-09-12"), photos=[(L, None)])
for n in range(9):                                          # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 3, 12])), desc=R.choice(TALE)))
for n in range(9):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(
        k, devis=quote(k["n"], R.choice(["2025-11-03", "2026-01-09"])), desc=R.choice(TALE)))
for v, z in [(L, "portière droite"), (F, "partie arrière"), (B, "optique avant"), (L, "flanc droit"),
             (F, "malle arrière"), (B, "face avant et capot")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(
        k, devis=quote(k["n"], k["e"], z), photos=[(v, R.choice(HIT[v]))]))
for n in range(4):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), devis=quote(k["n"], "2025-11-03")))

if __name__ == "__main__":
    write(C, POL, ROOT)
