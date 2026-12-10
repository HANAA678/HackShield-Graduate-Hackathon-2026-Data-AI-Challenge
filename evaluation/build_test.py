"""Jeu de TEST final (318 dossiers) : python -m evaluation.build_test

Écrit APRÈS le gel des règles. Formulations, polices, montants et devis diffèrent des douze jeux de
réglage. Les réponses attendues viennent du contrat (C-01 à C-05) et des règles de prudence
annoncées dans le rapport. Il ne sert qu'à mesurer : ses erreurs sont publiées, pas corrigées."""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_test"
POL = {
    "MK-1": (["collision_damage"], "2026-02-10", "2027-02-09", 365),
    "MK-2": (["glass", "theft", "collision_damage"], "2025-12-01", "2026-11-30", 240),
    "MK-3": (["collision_damage", "theft"], "2026-03-25", "2027-03-24", 610),
    "MK-4": (["glass"], "2026-01-01", "2026-12-31", 75),
}
R = random.Random(13806490)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Portière avant gauche enfoncée.", "Aile gauche tordue.", "Left side dented and scratched.", "Choc sur toute la longueur du côté gauche.",
           "Rétroviseur gauche fendu.", "Bas de caisse gauche abîmé.", "Porte gauche percée.",
           "Le flanc gauche a encaissé un coup violent."],
       F: ["Capot plié et phare brisé.", "Pare-chocs avant décroché.", "Front grille broken.", "Avant fracassé.",
           "Bouclier avant rayé et fissuré.", "Phare avant gauche cassé.", "Le museau de la voiture est écrasé."],
       B: ["Hayon cabossé.", "Pare-chocs arrière tordu.", "Coffre enfoncé et feu cassé.", "Rear bumper cracked.", "Lunette arrière éclatée.",
           "Malle arrière froissée."]}
LIGHT = {L: "Rayure fine à gauche.", F: "Petite rayure sur le capot.", B: "Légère éraflure sur le hayon."}
OK = ["Je ne vois pas de choc.", "Rien de cassé.", "Capot lustré, aucun accroc.", "Choc supposé.", "Zone sans dommage.",
      "Le phare a été changé après la casse.", "Not a dent.", "Bosse sur le trottoir, pas sur la voiture.", "Rayure sur l'objectif de l'appareil.",
      "Dommage à vérifier.", "Carrosserie d'avant l'accident.", "Dégât minime ou inexistant.", "Clean bumper.", "Aile gauche en bon état.",
      "Selon l'assuré, il y a un choc.", "Ombre qui imite une bosse.", "Reparé : plus de bosse.", "Nothing hit this car.",
      "Véhicule de remplacement.", "Le rayon du soleil sur le capot."]
VAGUE = ["Le tableau de bord.", "Une jante.", "Photo du garage.", "Écran noir."]
TALE = ["Un camping-car m'a percuté.", "J'ai touché un pilier de parking.", "Collision à une intersection.", "A car bumped me.",
        "Choc en changeant de file.", "J'ai heurté une barrière de péage.", "Accident sur une route mouillée.", "Un cycliste m'a heurté.",
        "On a percuté mon auto garée.", "Dérapage, puis choc contre un arbre.", "J'ai frotté un mur.", "", "", "Merci d'avance."]
DEAD = ["Moteur bloqué.", "Boîte de vitesses hors service.", "Batterie fichue, panne.", "Radiateur qui fuit.", "The gearbox failed.",
        "Turbo en panne.", "Surchauffe du moteur.", "Plus de freinage.", "Pompe à injection cassée.", "Alternateur mort.",
        "Panne mécanique, aucune collision.", ""]
ODD = ["Comme d'habitude.", "Elle vibre.", "On verra."]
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
        f"ATELIER SYNTHÈSE\nDevis du {d}\n{z}Montant HT : {n / 1.2:.2f}\nTVA : {n - n / 1.2:.2f}\nMontant total TTC : {t} EUR\n",
        f"Émis le {d}\n{z}Total TTC : {t} EUR\n",
        f"Date : {d}\n{z}Coût des travaux : {t} EUR\n",
        f"Devis réparation du {d}\n{z}Total net à payer : {t} euros\n",
        f"{z}Montant total à régler : {t} EUR\nÀ Ville, le {d}\n",
        f"Estimation {d}\n{z}Prix total TTC : {t} EUR\n",
        f"Estimate of {d}\n{z}Total TTC {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="MK-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"HV-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("MK-1", "2026-02-10", "2026-02-14"), ("MK-1", "2026-10-21", "2026-10-21"),
                        ("MK-2", "2025-12-16", "2025-12-20"), ("MK-2", "2026-11-30", "2026-12-02"),
                        ("MK-3", "2026-05-27", "2026-06-11"), ("MK-3", "2027-03-02", "2027-03-05")])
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
    add("Panne mécanique", NOT, R.choice(["MK-1", "MK-4"]), R.choice(["2026-06-30", "2026-09-27"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Le radiateur a cassé quand j'ai tapé le mur.", "Panne après une collision.", "J'ai heurté une pierre, le carter fuit.",
          "Le choc a abîmé le moteur.", "Engine failed after the accident.", "Embouti par un bus, la boîte ne marche plus.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Moteur fichu.", "Panne d'alternateur.", "La batterie est vide.", "Broken clutch.", "Courroie à changer."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("MK-1", "2026-02-09"), ("MK-2", "2026-12-01"), ("MK-3", "2026-03-24"), ("MK-1", "2027-02-10")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-02-20"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "MK-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "MK-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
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
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 08/06/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "Percuté sur la droite."), (F, "Choc par l'arrière."), (B, "J'ai embouti un camion par l'avant, capot plié."), (L, "Un choc côté passager.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-03-03", "2025-11-10"]), desc=R.choice(TALE)))
for v, z in [(L, "aile droite et porte droite"), (F, "hayon"), (B, "capot"), (L, "portière passager"), (F, "pare-chocs arrière et coffre"),
             (B, "phares"), (L, "flanc droit"), (F, "coffre"), (B, "face avant"), (L, "rétroviseur droit")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-03-03"))

k = None
for text in ["Date : {d}\nTotal TTC : {n:.0f} MAD\n", "Date : {d}\nTotal TTC : {n:.0f} dollars\n", "FACTURE D'AVOIR\nDate : {d}\nTotal TTC : {n:.2f} EUR\n",
             "Devis annulé\nDate : {d}\nTotal TTC : {n:.2f} EUR\n", "Date : {d}\nTotal TTC : -{n:.2f} EUR\n"]:
    k = crash()
    add("Document à ne pas payer", HUM, **base(k, devis=None) | {"devis": ("txt", text.format(d=k["e"], n=k["n"])), "truth": None})
for _ in range(4):
    k = crash()
    add("Devis plus d'un an après", HUM, **base(k, e="2028-09-09"))
for _ in range(5):
    k = crash()
    add("Montant déclaré très inférieur au devis", HUM, **base(k, amount=round(k["n"] / 3)))
for t in ["Ma voiture m'a été dérobée, puis abandonnée accidentée.", "Je me suis endormi et j'ai percuté un arbre.", "Choc provoqué pour toucher l'assurance.",
          "Accident avec deux grammes d'alcool.", "I was texting and hit a pole.", "J'avais prêté la voiture à un mineur, choc."]:
    add("Récit à examiner", HUM, **base(crash(), desc=t))
for _ in range(7):
    k = crash()
    add("Photo ratée et photo utile", COV, **base(k, photos=[("photo-vide", "Image trop sombre."), k["photo"]]), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))

if __name__ == "__main__":
    write(C, POL, ROOT)
