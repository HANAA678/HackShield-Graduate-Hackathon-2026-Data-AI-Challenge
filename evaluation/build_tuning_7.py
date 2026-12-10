"""Ancien jeu de test 6, devenu un jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-6.json. python -m evaluation.build_tuning_7"""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_7"
POL = {
    "WV-1": (["collision_damage"], "2026-02-15", "2027-02-14", 390),
    "WV-2": (["theft", "collision_damage"], "2025-10-01", "2026-09-30", 225),
    "WV-3": (["collision_damage", "glass"], "2026-03-20", "2027-03-19", 700),
    "WV-4": (["glass", "theft"], "2026-01-01", "2026-12-31", 90),
}
R = random.Random(14142135)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Portière gauche complètement défoncée.", "Large rayure profonde et bosse à gauche.",
           "Le côté conducteur a pris un gros choc, à gauche.", "Aile gauche toute cabossée.",
           "Huge dent on the left rear door.", "Miroir gauche brisé.", "Tôle gauche chiffonnée.",
           "Bas de porte gauche éventré."],
       F: ["Pare-chocs avant pendant d'un côté.", "Le capot est complètement tordu.", "Optiques avant en miettes.",
           "Broken front bumper.", "L'avant de la voiture est enfoncé.", "Phare avant arraché.",
           "Calandre disparue, avant détruit."],
       B: ["Arrière embouti.", "Pare-chocs arrière rayé et fendu.", "Lunette arrière brisée.",
           "Rear end crushed.", "Le hayon ne ferme plus.", "Feu arrière pulvérisé."]}
LIGHT = {L: "Une rayure fine sur la porte gauche.", F: "Éraflure légère à l'avant.",
         B: "Petite rayure sur le pare-chocs arrière."}
OK = ["Aucun dommage.", "Voiture impeccable, pas la moindre bosse.", "Ni rayure, ni choc.", "Not a single scratch.",
      "Le véhicule n'est pas abîmé.", "Carrosserie intacte, vue de côté.", "Sans dégât visible.",
      "Rien n'est cassé sur cette photo.", "Jamais accidentée, aucun impact.", "No dents or damage."]
VAGUE = ["Photo de la plaque.", "Vue générale de la partie arrière.", "Photo illisible, contre-jour.",
         "Véhicule garé devant une maison."]
TALE = ["Un scooter m'a heurté au rond-point.", "J'ai reculé dans un lampadaire, choc léger.",
        "Collision avec un camion de livraison.", "La voiture de derrière m'a percuté.", "Accident en ville.",
        "He bumped into my car.", "J'ai raclé un mur.", "Accrochage en double file.",
        "On a embouti ma voiture garée.", "J'ai dérapé et tapé la glissière.", "", "", "Tout est dans le constat."]
DEAD = ["Le moteur ne tourne plus.", "Panne de batterie.", "Boîte de vitesses cassée.", "Embrayage mort.",
        "Engine would not start.", "Courroie rompue.", "Panne d'alternateur sur la route.", "Surchauffe moteur.",
        "Les freins sont usés.", "Pompe à eau hors service.", "Panne moteur, aucune collision.", ""]
ODD = ["Ça ne va plus.", "Le garage ne sait pas.", "Je n'ai rien compris."]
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
        f"GARAGE DU TEST\nDevis établi le {d}\n{z}Montant HT : {n / 1.2:.2f}\nMontant total TTC : {t} EUR\n",
        f"Proposition de réparation\nDate : {d}\n{z}Total TTC : {t} euros\n",
        f"Devis du {d}\n{z}Prix TTC : {t} EUR\n",
        f"{z}Reste à payer TTC : {t} EUR\nFait le {d}\n",
        f"Date du devis : {d}\n{z}Pièces 1 : {n * .5:.2f}\nPièces 2 : {n * .5:.2f}\nTOTAL À PAYER {t} EUR\n",
        f"Estimation établie le {d}\n{z}Montant de la réparation : {t} EUR\n",
        f"Devis émis le {d}\n{z}Total HT : {n / 1.2:.2f} EUR\nTVA : {n - n / 1.2:.2f} EUR\nTotal TTC : {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="WV-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"GZ-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("WV-1", "2026-05-08", "2026-05-11"), ("WV-2", "2026-09-30", "2026-10-02"),
                        ("WV-3", "2026-03-20", "2026-03-20"), ("WV-1", "2026-12-03", "2026-12-07"),
                        ("WV-3", "2026-08-16", "2026-09-01"), ("WV-2", "2026-01-25", "2026-01-29")])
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
    add("Panne mécanique", NOT, R.choice(["WV-1", "WV-4"]), R.choice(["2026-02-20", "2026-11-11"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Panne survenue après l'accrochage.", "J'ai heurté un animal, le radiateur est percé.",
          "Le moteur s'est coupé quand le camion m'a embouti.", "Collision puis panne.", "The crash broke the gearbox.",
          "Choc violent, la direction ne répond plus.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Le moteur est cassé.", "Panne de boîte automatique.", "Mon embrayage a lâché.", "Clutch failure.",
          "Batterie déchargée."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("WV-1", "2026-02-14"), ("WV-2", "2026-10-01"), ("WV-3", "2026-03-19"), ("WV-1", "2027-02-15")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-02-15"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "WV-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "WV-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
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
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 20/10/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "La voiture a été percutée à droite."), (F, "Choc sur le coffre."), (B, "Collision à l'avant, phare cassé."), (L, "Choc côté passager.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-09-09", "2026-01-10"]), desc=R.choice(TALE)))
for v, z in [(L, "aile et porte droites"), (F, "pare-chocs arrière"), (B, "calandre et capot"), (L, "flanc droit"),
             (F, "lunette arrière"), (B, "bloc avant"), (L, "portière passager"), (F, "hayon"), (B, "phare avant"), (L, "rétroviseur droit")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-09-09"))

if __name__ == "__main__":
    write(C, POL, ROOT)
