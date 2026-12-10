"""Cinquième jeu de test (291 dossiers), devenu jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-5.json. python -m evaluation.build_tuning_6

Écrit APRÈS le gel des règles. Formulations, polices, montants et devis diffèrent des cinq jeux de
réglage. Les réponses attendues viennent du contrat (C-01 à C-05) et des règles de prudence
annoncées dans le rapport. Il ne sert qu'à mesurer : ses erreurs sont publiées, pas corrigées."""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_6"
POL = {
    "QK-1": (["glass", "collision_damage"], "2026-01-20", "2027-01-19", 330),
    "QK-2": (["collision_damage", "theft", "glass"], "2025-08-01", "2026-07-31", 150),
    "QK-3": (["collision_damage"], "2026-04-10", "2027-04-09", 1100),
    "QK-4": (["theft", "third_party_liability"], "2026-01-01", "2026-12-31", 200),
}
R = random.Random(57721566)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Grosse bosse au milieu de la porte gauche.", "Côté gauche très abîmé.",
           "Custode gauche enfoncée et peinture partie.", "La vitre conducteur a volé en éclats, côté gauche.",
           "Left side smashed.", "Poignée gauche arrachée.", "Enfoncement visible sur l'aile gauche.",
           "Baguette de porte gauche décollée."],
       F: ["Pare-chocs avant cassé en deux.", "L'avant est plié jusqu'au radiateur.", "Phare avant brisé.",
           "The front of the car is damaged.", "Capot plissé.", "Plastiques avant fissurés.",
           "Face avant emboutie."],
       B: ["Coffre bosselé.", "Pare-chocs arrière détaché d'un côté.", "Vitre arrière explosée.",
           "Back bumper dented, rear view.", "Feux arrière fracassés.", "Hayon voilé."]}
LIGHT = {L: "Simple rayure sur l'aile gauche.", F: "Trace de frottement sur le pare-chocs avant.",
         B: "Petite griffe sur le coffre."}
OK = ["Je ne vois aucun dégât sur cette photo.", "Carrosserie comme neuve, sans impact.", "No damage at all.",
      "Pas de bosse, pas de rayure.", "Le pare-chocs n'est ni cassé ni rayé.", "Véhicule propre et entier.",
      "L'aile gauche n'a subi aucun choc.", "Rien d'abîmé.", "The car has no visible scratch.",
      "Aucun élément endommagé."]
VAGUE = ["Photo prise de nuit, rien n'est lisible.", "On voit surtout le trottoir.", "Photo du tableau de bord.",
         "Image coupée."]
TALE = ["J'ai accroché un poteau en sortant du parking.", "Collision avec un taxi au carrefour.",
        "On m'est rentré dedans à l'arrêt.", "Choc contre une borne.", "Le bus a frotté ma voiture.",
        "I crashed into a wall.", "Accident sous la neige.", "Une portière s'est ouverte et je l'ai heurtée.",
        "Voiture percutée pendant la nuit.", "Carambolage sur la route nationale.", "", "", "C'est allé très vite."]
DEAD = ["Moteur cassé.", "Panne sèche de la pompe à carburant.", "La boîte craque et ne passe plus les vitesses.",
        "Engine overheating.", "Alternateur en panne.", "Les freins ne répondent plus, usure normale.",
        "Turbo hors service.", "Fuite d'huile, moteur bloqué.", "Batterie morte.", "Voyant rouge puis arrêt du moteur.",
        "Panne électronique sans aucun choc.", ""]
ODD = ["Je ne comprends pas ce qui se passe.", "Elle fait un drôle de bruit.", "Plus rien."]
ZONE = {L: "gauche", F: "bloc avant", B: "partie arrière"}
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
        f"ATELIER FICTIF\nDate du devis : {d}\n{z}Peinture : {n * .3:.2f}\nTôlerie : {n * .7:.2f}\nMontant total TTC : {t} EUR\n",
        f"Devis établi le {d} par le garage Exemple\n{z}Total HT : {n / 1.2:.2f} EUR\nTotal T.T.C : {t} EUR\n",
        f"Devis\nDate d'émission : {d}\n{z}Net à payer TTC : {t} EUR\n",
        f"{z}Montant à régler : {t} EUR\nCasablanca, le {d}\n",
        f"Facture estimative du {d}\n{z}Coût total : {t} EUR\n",
        f"Chiffrage\nDate : {d}\n{z}Sous-total TTC : {n / 2:.2f}\nTotal TTC : {t} EUR\n",
        f"Devis émis le {d}\n{z}Somme due : {t} EUR TTC\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="QK-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"FX-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("QK-1", "2026-03-11", "2026-03-13"), ("QK-2", "2026-07-31", "2026-08-04"),
                        ("QK-3", "2026-04-10", "2026-04-10"), ("QK-1", "2026-11-22", "2026-12-01"),
                        ("QK-3", "2026-09-05", "2026-09-30"), ("QK-2", "2026-02-19", "2026-02-20")])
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
    add("Panne mécanique", NOT, R.choice(["QK-1", "QK-4"]), R.choice(["2026-02-14", "2026-10-28"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["J'ai percuté un muret puis le moteur a calé.", "Depuis l'accident la boîte ne passe plus.",
          "La voiture a été heurtée et ne démarre plus.", "Crash then engine failure.",
          "Choc sous le véhicule, carter percé.", "Suite à une collision, plus de direction.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Moteur hors service depuis ce matin.", "La boîte de vitesses est morte.", "Alternateur grillé.",
          "Engine breakdown.", "Panne d'essence, la pompe ne marche plus."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("QK-1", "2026-01-19"), ("QK-2", "2026-08-01"), ("QK-3", "2026-04-09"), ("QK-1", "2027-01-20")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-02-15"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "QK-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "QK-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Sinistre habitation", HUM, domain="home")
add("Responsabilité civile", HUM, domain="liability")
for text in ["Le garage doit encore chiffrer.\nDate : 2026-06-20\n",
             "Date : 2026-06-20\nTotal TTC : 1200 EUR\nNet à payer : 1900 EUR\n", "Total TTC : 1700 EUR\n"]:
    add("Devis inexploitable", HUM, devis=("txt", text), photos=[(L, HIT[L][0])])
add("PDF cassé", HUM, devis=("bad", "xyz"), photos=[(L, HIT[L][0])])
for i in range(6):
    k = crash()
    other = [f"Date du devis : {k['e']}\nMontant total TTC : {k['n'] + 450:.2f} EUR\n",
             f"Devis du {k['e']}\nSomme due : {k['n'] * 2:.2f} EUR TTC\n"][i % 2]
    add("Deux devis différents", HUM, **base(k, extra=[("autre.txt", other)]))
for _ in range(5):
    k = crash()
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "Constat amiable d'accident automobile\nDate du sinistre : 15/01/2026\nCirconstances : choc au carrefour\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "Choc sur le flanc droit."), (F, "On m'a percuté à l'arrière."), (B, "Choc sur le capot."), (L, "Le taxi a touché ma portière passager.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-07-22", "2026-01-05"]), desc=R.choice(TALE)))
for v, z in [(L, "droite"), (F, "coffre et hayon"), (B, "avant"), (L, "portière avant droite"), (F, "arrière"),
             (B, "phares"), (L, "côté passager"), (F, "feux arrière"), (B, "capot"), (L, "aile droite")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-07-22"))

if __name__ == "__main__":
    write(C, POL, ROOT)
