"""Ancien jeu de test 8, devenu un jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-8.json. python -m evaluation.build_tuning_9"""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_9"
POL = {
    "QB-1": (["theft", "collision_damage"], "2026-02-01", "2027-01-31", 330),
    "QB-2": (["collision_damage", "glass"], "2025-11-12", "2026-11-11", 270),
    "QB-3": (["collision_damage"], "2026-03-15", "2027-03-14", 540),
    "QB-4": (["glass"], "2026-01-01", "2026-12-31", 60),
}
R = random.Random(57721566)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Grande bosse sur la porte gauche.", "Left side scratched badly.", "Aile gauche enfoncée par le choc.",
           "Vitre gauche éclatée.", "Côté gauche ravagé.", "Peinture arrachée à gauche.", "Custode gauche pliée.",
           "Trace d'impact sous le rétroviseur gauche."],
       F: ["Capot cabossé.", "Pare-chocs avant arraché d'un côté.", "Bumper front cracked.", "Les deux phares sont cassés.",
           "Avant tordu après la collision.", "Grille avant explosée.", "Pare-brise fissuré, capot relevé."],
       B: ["Pare-chocs arrière enfoncé.", "Hayon froissé.", "Vitre arrière en morceaux.", "Back bumper smashed.",
           "Coffre tordu, il reste ouvert.", "Feu arrière droit fendu."]}
LIGHT = {L: "Simple rayure sur la porte gauche.", F: "Rayure superficielle à l'avant.", B: "Éraflure mince sur le hayon."}
OK = ["Véhicule sans aucune trace.", "Il n'y a pas de dommage.", "All good, no scratch.", "The car was never hit.",
      "Rien à voir, tout est propre.", "La portière n'a pas été touchée.", "Dommages inexistants.", "Les rayures ont été effacées.",
      "Neuve, jamais cabossée.", "Absence de choc."]
VAGUE = ["Photo de la clé.", "Pare-brise et essuie-glaces.", "Une rue la nuit.", "Image floue."]
TALE = ["Un taxi m'a percuté.", "J'ai cogné une borne.", "Choc en sortant du garage.", "A truck hit me.",
        "Collision à un stop.", "J'ai dérapé sur du gravier et heurté un mur.", "Un vélo m'a accroché.",
        "Accident à la sortie du village.", "On a tamponné ma voiture.", "J'ai embouti une barrière.", "", "", "Bonjour, merci."]
DEAD = ["Le moteur a cassé.", "Batterie à plat.", "La pompe à injection est morte.", "Surchauffe, joint de culasse.", "Gearbox broken.",
        "L'alternateur ne charge plus.", "Panne au démarrage.", "Voyant moteur allumé, voiture arrêtée.", "Le turbo siffle.",
        "Freins hors service.", "Panne, et non un accident.", ""]
ODD = ["C'est bizarre.", "Merci de rappeler.", "Comme la dernière fois."]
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
        f"ATELIER FICTIF\nDate du devis : {d}\n{z}Sous-total HT : {n / 1.2:.2f}\nTVA 20 % : {n - n / 1.2:.2f}\nTotal TTC : {t} EUR\n",
        f"Devis fait le {d}\n{z}Net à payer TTC : {t} EUR\n",
        f"Le {d}\nDevis carrosserie\n{z}Prix total : {t} EUR\n",
        f"Estimation\nDate : {d}\n{z}Total réparations : {t} EUR\n",
        f"Devis n° 4521\n{z}Montant total : {t} EUR\nÉtabli le {d}\n",
        f"{d}\n{z}Total à payer : {t} euros TTC\n",
        f"Estimate\nDate: {d}\n{z}Total: {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="QB-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"TX-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("QB-1", "2026-02-01", "2026-02-05"), ("QB-1", "2026-12-12", "2026-12-15"),
                        ("QB-2", "2025-11-30", "2025-11-30"), ("QB-2", "2026-11-11", "2026-11-13"),
                        ("QB-3", "2026-08-08", "2026-09-19"), ("QB-3", "2027-02-27", "2027-03-03")])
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
    add("Panne mécanique", NOT, R.choice(["QB-1", "QB-4"]), R.choice(["2026-04-04", "2026-10-30"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Après le choc, le moteur s'est arrêté.", "J'ai heurté un chevreuil, batterie arrachée.", "L'accident a cassé la boîte.",
          "Panne, puis on m'a percuté.", "The engine stopped after I hit a wall.", "Choc sous la voiture, fuite d'huile.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Le moteur fume.", "Embrayage cassé.", "Panne de batterie.", "Engine breakdown.", "Le turbo est mort."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("QB-1", "2026-01-31"), ("QB-2", "2026-11-12"), ("QB-3", "2026-03-14"), ("QB-1", "2027-02-01")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-02-10"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "QB-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "QB-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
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
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 14/08/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "Un camion m'a touché à droite."), (F, "Percuté par l'arrière à l'arrêt, coffre abîmé."), (B, "Choc de face."), (L, "Accident, portière passager touchée.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-07-01", "2025-09-30"]), desc=R.choice(TALE)))
for v, z in [(L, "aile droite"), (F, "pare-chocs arrière"), (B, "capot et phares"), (L, "portière passager"), (F, "coffre et hayon"),
             (B, "face avant"), (L, "côté droit"), (F, "lunette arrière"), (B, "calandre"), (L, "porte droite")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-07-01"))

k = None
for text in ["Date : {d}\nTotal TTC : {n:.0f} MAD\n", "Date : {d}\nTotal TTC : {n:.0f} dollars\n", "FACTURE D'AVOIR\nDate : {d}\nTotal TTC : {n:.2f} EUR\n",
             "Devis annulé\nDate : {d}\nTotal TTC : {n:.2f} EUR\n", "Date : {d}\nTotal TTC : -{n:.2f} EUR\n"]:
    k = crash()
    add("Document à ne pas payer", HUM, **base(k, devis=None) | {"devis": ("txt", text.format(d=k["e"], n=k["n"])), "truth": None})
for _ in range(4):
    k = crash()
    add("Devis plus d'un an après", HUM, **base(k, e="2028-08-20"))
for _ in range(5):
    k = crash()
    add("Montant déclaré très inférieur au devis", HUM, **base(k, amount=round(k["n"] / 3)))
for t in ["Voiture volée puis accidentée, choc avant.", "J'étais ivre, collision avec un mur.", "Choc fait exprès pour éviter de vendre.",
          "Accident, mon fils conduisait sans permis.", "J'avais pris de la drogue avant l'accident.", "Après le choc, délit de fuite du conducteur."]:
    add("Récit à examiner", HUM, **base(crash(), desc=t))
for _ in range(7):
    k = crash()
    add("Photo ratée et photo utile", COV, **base(k, photos=[("photo-vide", "Image trop sombre."), k["photo"]]), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))

if __name__ == "__main__":
    write(C, POL, ROOT)
