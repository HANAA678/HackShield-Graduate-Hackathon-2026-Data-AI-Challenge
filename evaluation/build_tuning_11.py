"""Ancien jeu de test 10, devenu un jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-10.json. python -m evaluation.build_tuning_11"""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_11"
POL = {
    "SK-1": (["collision_damage", "glass"], "2026-01-10", "2027-01-09", 350),
    "SK-2": (["collision_damage"], "2025-11-20", "2026-11-19", 505),
    "SK-3": (["theft", "collision_damage"], "2026-04-15", "2027-04-14", 195),
    "SK-4": (["theft"], "2026-01-01", "2026-12-31", 80),
}
R = random.Random(66260701)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Portière gauche pliée par le choc.", "Aile gauche déchirée.", "Left fender bent.", "Grosse entaille à gauche.",
           "Le côté gauche est embouti.", "Vitre conducteur brisée, montant gauche tordu.", "Carrosserie gauche rayée et bosselée.",
           "Poignée gauche arrachée."],
       F: ["Pare-chocs avant cassé.", "Capot enfoncé au centre.", "Phare avant fêlé.", "Hood crumpled, headlight broken.",
           "Face avant démolie.", "Aile avant froissée.", "Calandre brisée et capot tordu."],
       B: ["Hayon enfoncé.", "Pare-chocs arrière fendu.", "Feu arrière brisé.", "Trunk smashed.", "Arrière complètement plié.",
           "Coffre qui ne ferme plus, tôle froissée."]}
LIGHT = {L: "Une petite rayure à gauche.", F: "Éraflure discrète sur le capot.", B: "Légère rayure sur le coffre."}
OK = ["Pas l'ombre d'une rayure.", "Nul impact à signaler.", "Véhicule indemne.", "Où est la bosse ?", "Dommage imaginaire.",
      "Peinture d'origine, rien à dire.", "Undamaged vehicle.", "There is no dent here.", "Choc annoncé mais invisible.",
      "Portière refaite à neuf.", "Cette voiture n'a pas de bosse.", "La rayure n'apparaît pas.", "Le client parle d'un choc.",
      "Carrosserie lisse et brillante.", "Photo prise avant le choc.", "Phares allumés, capot fermé.", "Never crashed.",
      "Aucun des deux pare-chocs n'est touché.", "État impeccable.", "Bosse ? Non."]
VAGUE = ["Le siège passager.", "Un pneu.", "Un mur blanc.", "La carte grise."]
TALE = ["Une voiture m'a coupé la route et percuté.", "J'ai touché un plot.", "Collision à basse vitesse.", "I crashed into a fence.",
        "Choc en reculant.", "Un chauffard m'a heurté.", "Accrochage sur le périphérique.", "J'ai dérapé dans un virage et tapé un arbre.",
        "Accident hier soir.", "On m'a percuté à l'arrêt.", "J'ai frotté un poteau.", "", "", "Merci de votre aide."]
DEAD = ["Moteur en panne.", "La batterie ne tient plus.", "Boîte automatique en panne.", "Radiateur percé par l'usure.", "The engine is dead.",
        "Embrayage à remplacer.", "Panne d'injecteur.", "Courroie usée et cassée.", "Plus de démarrage.", "Pompe à huile hors service.",
        "Panne, je n'ai heurté personne.", ""]
ODD = ["À voir.", "Je vous appelle.", "Ça recommence."]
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
        f"TÔLERIE FICTIVE\nDate : {d}\n{z}Montant HT : {n / 1.2:.2f}\nMontant TTC : {t} EUR\n",
        f"Devis du {d}\n{z}TOTAL TTC EUR {t}\n",
        f"Devis rédigé le {d}\n{z}Total à payer : {t} EUR\n",
        f"{z}Total général : {t} EUR\nDevis établi le {d}\n",
        f"Estimation établie le {d}\n{z}Remise : 0,00\nNet à payer : {t} EUR\n",
        f"Réparation auto\n{d}\n{z}Prix TTC : {t} euros\n",
        f"Quote date: {d}\n{z}Total TTC : {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="SK-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"LA-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("SK-1", "2026-01-10", "2026-01-12"), ("SK-1", "2026-07-30", "2026-08-02"),
                        ("SK-2", "2025-12-24", "2025-12-29"), ("SK-2", "2026-11-19", "2026-11-19"),
                        ("SK-3", "2026-06-18", "2026-06-25"), ("SK-3", "2027-04-02", "2027-04-06")])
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
    add("Panne mécanique", NOT, R.choice(["SK-1", "SK-4"]), R.choice(["2026-03-21", "2026-09-09"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Le choc a tué le moteur.", "J'ai heurté un chien, radiateur cassé.", "Panne depuis l'accident de mardi.",
          "Embrayage cassé dans la collision.", "Battery died when he hit me.", "Percuté, puis voyant moteur allumé.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Moteur cassé.", "Panne de turbo.", "Surchauffe.", "Gearbox failure.", "L'alternateur est mort."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("SK-1", "2026-01-09"), ("SK-2", "2026-11-20"), ("SK-3", "2026-04-14"), ("SK-1", "2027-01-10")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-01-30"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "SK-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "SK-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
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
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 03/10/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "On m'a heurté du côté droit."), (F, "Embouti à l'arrière."), (B, "Choc à l'avant contre un mur."), (L, "Collision, porte passager.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-05-05", "2025-10-30"]), desc=R.choice(TALE)))
for v, z in [(L, "portières droites"), (F, "pare-chocs arrière"), (B, "face avant"), (L, "aile arrière droite"), (F, "coffre"),
             (B, "capot et calandre"), (L, "côté passager"), (F, "hayon"), (B, "phare"), (L, "vitre droite")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-05-05"))

k = None
for text in ["Date : {d}\nTotal TTC : {n:.0f} MAD\n", "Date : {d}\nTotal TTC : {n:.0f} dollars\n", "FACTURE D'AVOIR\nDate : {d}\nTotal TTC : {n:.2f} EUR\n",
             "Devis annulé\nDate : {d}\nTotal TTC : {n:.2f} EUR\n", "Date : {d}\nTotal TTC : -{n:.2f} EUR\n"]:
    k = crash()
    add("Document à ne pas payer", HUM, **base(k, devis=None) | {"devis": ("txt", text.format(d=k["e"], n=k["n"])), "truth": None})
for _ in range(4):
    k = crash()
    add("Devis plus d'un an après", HUM, **base(k, e="2028-12-01"))
for _ in range(5):
    k = crash()
    add("Montant déclaré très inférieur au devis", HUM, **base(k, amount=round(k["n"] / 3)))
for t in ["On m'a volé la voiture, je l'ai retrouvée accidentée.", "Choc en sortant de soirée, j'avais bu quelques verres.",
          "J'ai provoqué l'accident volontairement.", "Accident, je n'ai pas le permis.", "I was drunk and hit a wall.",
          "Collision avec une voiture de police que je fuyais."]:
    add("Récit à examiner", HUM, **base(crash(), desc=t))
for _ in range(7):
    k = crash()
    add("Photo ratée et photo utile", COV, **base(k, photos=[("photo-vide", "Image trop sombre."), k["photo"]]), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))

if __name__ == "__main__":
    write(C, POL, ROOT)
