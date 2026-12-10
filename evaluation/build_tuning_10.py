"""Ancien jeu de test 9, devenu un jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-9.json. python -m evaluation.build_tuning_10"""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_10"
POL = {
    "NV-1": (["collision_damage"], "2026-01-05", "2027-01-04", 275),
    "NV-2": (["theft", "glass", "collision_damage"], "2025-12-20", "2026-12-19", 460),
    "NV-3": (["collision_damage", "theft"], "2026-05-01", "2027-04-30", 725),
    "NV-4": (["theft", "glass"], "2026-01-01", "2026-12-31", 150),
}
R = random.Random(16180339)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Porte arrière gauche cabossée.", "Aile gauche rayée en profondeur.", "Left door caved in.",
           "Choc latéral gauche, tôle pliée.", "Rétroviseur gauche cassé.", "Flanc gauche griffé et enfoncé.",
           "Custode gauche brisée.", "Le bas de la porte gauche est arraché."],
       F: ["Avant enfoncé.", "Capot froissé et phare cassé.", "Pare-chocs avant éclaté.", "Front end crushed.",
           "Calandre fendue.", "Optique avant gauche brisée.", "Capot bosselé."],
       B: ["Coffre cabossé.", "Pare-chocs arrière arraché.", "Feu arrière gauche éclaté.", "Rear bumper dented.",
           "Hayon plié.", "Lunette arrière en éclats."]}
LIGHT = {L: "Rayure légère, aile gauche.", F: "Petite éraflure sur le pare-chocs avant.", B: "Griffure fine sur le coffre."}
OK = ["Aucun défaut.", "Véhicule propre et entier.", "Pas de trace d'accident.", "No harm done to the car.", "Il ne s'est rien passé.",
      "La tôle est lisse.", "Dégâts inventés ?", "On ne voit aucune rayure.", "Neither dent nor scratch.", "Ancienne bosse, déjà réparée.",
      "Le pare-chocs est en bon état.", "Le choc a été évité.", "Voiture jamais cassée.", "Comme au premier jour.",
      "Pas de bosse, pas de rayure.", "L'impact n'a laissé aucune marque.", "Everything looks fine.", "Sans le moindre impact.",
      "Le phare fonctionne.", "Aile intacte."]
VAGUE = ["Photo du volant.", "Une roue.", "Ciel gris.", "Le pare-brise vu de l'intérieur."]
TALE = ["Une camionnette m'a embouti.", "J'ai raclé un pilier.", "Choc à faible vitesse.", "I hit a pole.",
        "Collision dans un rond-point.", "J'ai perdu le contrôle sous la pluie.", "Un automobiliste m'a heurté.",
        "Accident devant chez moi.", "On a accroché ma voiture la nuit.", "J'ai percuté une remorque.", "", "", "Cordialement."]
DEAD = ["Moteur hors service.", "Batterie vide.", "La transmission a lâché.", "Turbo cassé.", "The clutch is dead.",
        "Alternateur en panne.", "Panne de démarreur.", "Le voyant rouge reste allumé.", "Joint de culasse percé.",
        "Les freins ne répondent plus.", "Simple panne, pas de choc.", ""]
ODD = ["Un souci.", "Voir avec le garagiste.", "Elle est vieille."]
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
        f"GARAGE IMAGINAIRE\nDevis établi le {d}\n{z}Total HT : {n / 1.2:.2f} EUR\nTotal TTC : {t} EUR\n",
        f"{z}Montant TTC à payer : {t} EUR\nDate : {d}\n",
        f"Devis en date du {d}\n{z}Coût total : {t} EUR\n",
        f"Expertise du {d}\n{z}Montant total TTC : {t} euros\n",
        f"Proposition commerciale, {d}\n{z}Pièces : {n * .7:.2f}\nMain : {n * .3:.2f}\nTotal TTC = {t} EUR\n",
        f"Date d'édition : {d}\n{z}À régler : {t} EUR\n",
        f"Repair estimate\nIssued {d}\n{z}Total amount: {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="NV-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"UM-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("NV-1", "2026-01-05", "2026-01-09"), ("NV-1", "2026-09-17", "2026-09-17"),
                        ("NV-2", "2025-12-28", "2026-01-03"), ("NV-2", "2026-12-19", "2026-12-21"),
                        ("NV-3", "2026-05-01", "2026-05-30"), ("NV-3", "2027-04-12", "2027-04-14")])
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
    add("Panne mécanique", NOT, R.choice(["NV-1", "NV-4"]), R.choice(["2026-02-28", "2026-08-03"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Suite au choc, plus de direction.", "J'ai percuté un rocher, carter percé.", "Moteur mort après la collision.",
          "Panne causée par un accident.", "Gearbox broken by the crash.", "Un camion m'a heurté et la batterie a lâché.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Le moteur a lâché.", "Panne d'injection.", "Batterie morte.", "Clutch broken.", "La boîte ne passe plus."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("NV-1", "2026-01-04"), ("NV-2", "2026-12-20"), ("NV-3", "2026-04-30"), ("NV-1", "2027-01-05")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-01-28"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "NV-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "NV-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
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
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 11/07/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "Choc à droite contre un mur."), (F, "Collision par l'arrière, hayon plié."), (B, "J'ai tapé de face, phares cassés."), (L, "La portière passager a été percutée.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-06-12", "2025-11-03"]), desc=R.choice(TALE)))
for v, z in [(L, "flanc droit"), (F, "hayon"), (B, "phares"), (L, "porte passager"), (F, "pare-chocs arrière"),
             (B, "calandre et capot"), (L, "rétroviseur droit"), (F, "coffre"), (B, "pare-chocs avant"), (L, "aile droite")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-06-12"))

k = None
for text in ["Date : {d}\nTotal TTC : {n:.0f} MAD\n", "Date : {d}\nTotal TTC : {n:.0f} dollars\n", "FACTURE D'AVOIR\nDate : {d}\nTotal TTC : {n:.2f} EUR\n",
             "Devis annulé\nDate : {d}\nTotal TTC : {n:.2f} EUR\n", "Date : {d}\nTotal TTC : -{n:.2f} EUR\n"]:
    k = crash()
    add("Document à ne pas payer", HUM, **base(k, devis=None) | {"devis": ("txt", text.format(d=k["e"], n=k["n"])), "truth": None})
for _ in range(4):
    k = crash()
    add("Devis plus d'un an après", HUM, **base(k, e="2028-10-10"))
for _ in range(5):
    k = crash()
    add("Montant déclaré très inférieur au devis", HUM, **base(k, amount=round(k["n"] / 3)))
for t in ["Choc après le vol de la voiture.", "J'avais trop bu, accident.", "Collision volontaire.",
          "J'ai heurté un mur, mon permis suspendu.", "Accident sous l'emprise de stupéfiants.", "The car was stolen and crashed."]:
    add("Récit à examiner", HUM, **base(crash(), desc=t))
for _ in range(7):
    k = crash()
    add("Photo ratée et photo utile", COV, **base(k, photos=[("photo-vide", "Image trop sombre."), k["photo"]]), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))

if __name__ == "__main__":
    write(C, POL, ROOT)
