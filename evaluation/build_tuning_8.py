"""Ancien jeu de test 7, devenu un jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-7.json. python -m evaluation.build_tuning_8"""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_8"
POL = {
    "ZL-1": (["collision_damage", "theft"], "2026-01-20", "2027-01-19", 410),
    "ZL-2": (["collision_damage"], "2025-11-05", "2026-11-04", 180),
    "ZL-3": (["glass", "collision_damage"], "2026-04-02", "2027-04-01", 650),
    "ZL-4": (["theft"], "2026-01-01", "2026-12-31", 120),
}
R = random.Random(27182818)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Aile gauche froissée sur toute la longueur.", "Porte conducteur enfoncée.", "Deep scratch on the left door.",
           "Le flanc gauche est marqué d'un long sillon.", "Rétroviseur gauche arraché.", "Impact net sur la portière gauche.",
           "Bas de caisse gauche plié.", "La poignée gauche est cassée, tôle creusée."],
       F: ["Capot plié en deux.", "Pare-chocs avant fissuré.", "Phare droit éclaté.", "The front grille is smashed.",
           "Choc frontal, radiateur apparent.", "Bouclier avant décroché.", "Avant du véhicule écrabouillé."],
       B: ["Coffre enfoncé.", "Pare-chocs arrière déboîté.", "Feux arrière cassés.", "Dented tailgate.",
           "La malle est bosselée.", "Hayon déformé par le choc."]}
LIGHT = {L: "Légère éraflure sur l'aile gauche.", F: "Fine rayure sur le pare-chocs avant.", B: "Petit frottement à l'arrière."}
OK = ["Pas une égratignure.", "Le véhicule est comme neuf.", "Aucune marque, aucune bosse.", "Nothing is broken.",
      "Carrosserie en parfait état.", "Le choc n'a rien abîmé.", "Car without any dent.", "La bosse a été réparée.",
      "Zéro dégât.", "Tout est intact."]
VAGUE = ["Une photo de l'habitacle.", "Image trop sombre.", "Le parking du supermarché.", "Photo du compteur."]
TALE = ["Un bus m'a accroché.", "J'ai heurté un poteau en manœuvrant.", "Choc à un feu rouge.", "Someone hit my car.",
        "Collision au carrefour.", "J'ai glissé sur le verglas et percuté un trottoir.", "Une moto m'est rentrée dedans.",
        "Accident sur l'autoroute.", "On m'a embouti sur le parking.", "J'ai touché un muret.", "", "", "Voir les photos."]
DEAD = ["Le turbo a lâché.", "Plus de batterie ce matin.", "La boîte est bloquée.", "Moteur en surchauffe.", "Engine failure.",
        "L'embrayage patine.", "Panne sèche d'alternateur.", "Le démarreur est mort.", "Fuite d'huile.", "Injecteurs à changer.",
        "Panne sans aucun choc.", ""]
ODD = ["Elle fait un bruit.", "Je ne sais pas.", "Problème habituel."]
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
        f"CARROSSERIE FICTIVE\nDevis n° 88, daté du {d}\n{z}Total HT : {n / 1.2:.2f}\nTotal TTC : {t} EUR\n",
        f"Date d'émission : {d}\n{z}Montant à régler : {t} EUR\n",
        f"Ville fictive, le {d}\n{z}Travail : {n * .4:.2f}\nFournitures : {n * .6:.2f}\nNet à payer : {t} EUR\n",
        f"Estimation du {d}\n{z}Coût total des réparations : {t} euros\n",
        f"Devis {d}\n{z}Total général TTC {t} EUR\n",
        f"Facture pro forma\nÉmise le {d}\n{z}Montant TTC : {t} EUR\n",
        f"REPAIR QUOTE\nDate: {d}\n{z}Total TTC: {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="ZL-1", date="2026-06-06", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"KR-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("ZL-1", "2026-01-20", "2026-01-22"), ("ZL-1", "2026-10-14", "2026-10-14"),
                        ("ZL-2", "2025-11-30", "2025-12-04"), ("ZL-2", "2026-11-04", "2026-11-06"),
                        ("ZL-3", "2026-07-07", "2026-07-20"), ("ZL-3", "2027-01-09", "2027-01-11")])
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
    add("Panne mécanique", NOT, R.choice(["ZL-1", "ZL-4"]), R.choice(["2026-03-03", "2026-12-01"]),
        "mechanical_failure", R.randrange(2, 70) * 100, desc=R.choice(DEAD))
for _ in range(11):                                         # revues humaines
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(9):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou inutilisable", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["La panne est arrivée après un choc.", "J'ai percuté un sanglier, plus rien ne démarre.", "Moteur cassé suite à l'accident.",
          "Collision, et depuis la boîte craque.", "Engine died after the crash.", "J'ai tapé un trottoir, la direction est bloquée.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Panne de moteur.", "Boîte de vitesses bloquée.", "Plus de freins.", "The battery is dead.", "Courroie cassée."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("ZL-1", "2026-01-19"), ("ZL-2", "2026-11-05"), ("ZL-3", "2026-04-01"), ("ZL-1", "2027-01-20")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-01-25"), photos=[(L, HIT[L][0])])
for _ in range(4):
    add("Garantie collision absente", HUM, "ZL-4", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "ZL-404", devis=quote(1700, "2026-06-20"), photos=[(L, HIT[L][0])])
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
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 02/09/2025\nCirconstances : choc entre deux voitures\n")]))
for v in (L, F, B, L):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=7200, photos=[(v, LIGHT[v])]))
for v, t in [(L, "Choc sur la portière passager."), (F, "On m'a embouti à l'arrière."), (B, "J'ai tapé un mur avec le capot."), (L, "Accroché sur le côté droit.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
for _ in range(22):                                         # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.7, 2, 3.5, 7])), desc=R.choice(TALE)))
for _ in range(22):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-08-08", "2025-10-10"]), desc=R.choice(TALE)))
for v, z in [(L, "portes droites"), (F, "coffre"), (B, "pare-chocs avant"), (L, "aile droite"), (F, "hayon et feux arrière"),
             (B, "capot"), (L, "côté passager"), (F, "face arrière"), (B, "calandre"), (L, "bas de caisse droit")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 4), e="2025-08-08"))

k = None
for text in ["Date : {d}\nTotal TTC : {n:.0f} MAD\n", "Date : {d}\nTotal TTC : {n:.0f} dollars\n", "FACTURE D'AVOIR\nDate : {d}\nTotal TTC : {n:.2f} EUR\n",
             "Devis annulé\nDate : {d}\nTotal TTC : {n:.2f} EUR\n", "Date : {d}\nTotal TTC : -{n:.2f} EUR\n"]:
    k = crash()
    add("Document à ne pas payer", HUM, **base(k, devis=None) | {"devis": ("txt", text.format(d=k["e"], n=k["n"])), "truth": None})
for _ in range(4):
    k = crash()
    add("Devis plus d'un an après", HUM, **base(k, e="2028-06-01"))
for _ in range(5):
    k = crash()
    add("Montant déclaré très inférieur au devis", HUM, **base(k, amount=round(k["n"] / 3)))
for t in ["Ma voiture a été volée puis retrouvée avec un choc.", "J'ai bu, puis j'ai percuté un arbre.", "Je l'ai cognée volontairement.",
          "Choc, je roulais sans permis.", "Le conducteur en face était ivre, collision.", "J'ai fait exprès de toucher le mur."]:
    add("Récit à examiner", HUM, **base(crash(), desc=t))
for _ in range(7):
    k = crash()
    add("Photo ratée et photo utile", COV, **base(k, photos=[("photo-vide", "Image trop sombre."), k["photo"]]), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))

if __name__ == "__main__":
    write(C, POL, ROOT)
