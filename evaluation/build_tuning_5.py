"""Quatrième jeu de test (243 dossiers), devenu jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-4.json. python -m evaluation.build_tuning_5

Écrit APRÈS le gel des règles. Formulations, polices, montants et devis diffèrent des quatre jeux
de réglage. Les réponses attendues viennent du contrat (C-01 à C-05) et des règles de prudence
annoncées dans le rapport. Il ne sert qu'à mesurer : ses erreurs sont publiées, pas corrigées."""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_5"
POL = {
    "ZX-1": (["collision_damage", "glass"], "2026-02-01", "2027-01-31", 210),
    "ZX-2": (["collision_damage"], "2025-12-01", "2026-11-30", 480),
    "ZX-3": (["theft", "glass", "collision_damage"], "2026-05-15", "2027-05-14", 825),
    "ZX-4": (["third_party_liability", "glass"], "2026-01-01", "2026-12-31", 0),
}
R = random.Random(16180339)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Portière arrière gauche cabossée.", "Le flanc gauche porte une longue marque d'impact.",
           "Aile gauche froissée, peinture écaillée.", "Vitre gauche brisée.",
           "The driver's side door is caved in, left side.", "Rétroviseur gauche cassé net.",
           "Tôle pliée au niveau de la porte gauche."],
       F: ["Pare-chocs avant à moitié arraché.", "Choc frontal : capot relevé.",
           "Optique avant éclatée.", "Front end damage, bonnet bent.", "Calandre fendue en deux.",
           "Pare-chocs avant enfoncé d'environ dix centimètres."],
       B: ["Hayon enfoncé.", "Feu arrière gauche en miettes.", "Rear bumper hanging off.",
           "Pare-chocs arrière fendu.", "Coffre déformé par le choc.", "Malle arrière tordue."]}
LIGHT = {L: "Fine rayure sur la portière gauche.", F: "Petite éraflure au pare-chocs avant.",
         B: "Griffure légère sur le hayon."}
OK = ["Aucune marque sur la carrosserie.", "Le véhicule est en bon état.", "Pas une rayure.",
      "No scratch, no dent.", "La voiture n'a rien.", "Ni bosse ni éclat de peinture.",
      "Voiture stationnée, aucun dégât apparent.", "Pare-chocs avant non endommagé.",
      "Clean car, nothing to report.", "La portière n'a pas été touchée."]
VAGUE = ["Photo floue.", "Image sombre, difficile à lire.", "Vue éloignée du véhicule."]
TALE = ["Une moto m'a percuté à l'intersection.", "J'ai embouti un plot en béton.",
        "Le camion devant a reculé sur moi.", "Accident au péage.", "Choc avec un chariot de supermarché.",
        "Somebody crashed into my parked car.", "Collision avec une voiture qui sortait de sa place.",
        "J'ai dérapé sur du gravier.", "Un enfant à vélo m'est rentré dedans.",
        "En doublant, j'ai touché l'autre véhicule.", "", "", "Je ne me souviens pas bien."]
DEAD = ["Panne au milieu de l'autoroute.", "Le moteur fume et s'arrête.", "Boîte de vitesses bloquée.",
        "Alternateur mort.", "Courroie cassée pendant le trajet.", "My engine failed this morning.",
        "Batterie à plat depuis hier.", "L'embrayage ne répond plus.", "Le garage parle d'usure.",
        "Surchauffe, aucun accident.", "La voiture ne démarre plus.", ""]
ODD = ["Elle ne marche plus.", "Problème technique.", "Bruit étrange sous la voiture."]
ZONE = {L: "côté gauche", F: "avant", B: "arrière"}
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


def money(n):
    w, c = int(n), round(n % 1 * 100)
    return R.choice([f"{w},{c:02d}", f"{w}.{c:02d}", f"{w:,}".replace(",", " ") + f",{c:02d}",
                     f"{w:,}".replace(",", ".") + f",{c:02d}", f"{w:,}.{c:02d}"])


def fr(d):
    y, m, j = d.split("-")
    return R.choice([d, f"{j}/{m}/{y}", f"{j}.{m}.{y}", f"{int(j)} {MONTHS[int(m) - 1]} {y}"])


def quote(n, when, zone=""):
    z, t, d = f"Zone à réparer : {zone}\n" if zone else "", money(n), fr(when)
    text = R.choice([
        f"GARAGE IMAGINAIRE\nDevis établi le {d}\n{z}Main d'oeuvre : {n * .4:.2f}\nPièces : {n * .6:.2f}\nTOTAL TTC : {t} EUR\n",
        f"Devis de réparation automobile\nDate : {d}\n{z}Total HT {n / 1.2:.2f}\nTVA {n - n / 1.2:.2f}\nMontant total TTC {t}\n",
        f"Estimation du {d}\n{z}Net à payer : {t} EUR\n",
        f"{z}Total à payer (TTC) : {t} EUR\nFait à Rabat, le {d}\n",
        f"Date d'émission : {d}\n{z}Sous-total TTC : {n / 2:.2f}\nTotal général TTC : {t} EUR\n",
        f"Rapport chiffré\nDate du devis : {d}\n{z}Prix total des réparations : {t} EUR\n",
        f"Carrosserie Test, devis no {R.randrange(99, 999)}\nDate du devis : {d}\n{z}À régler : {t} EUR TTC\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="ZX-1", date="2026-07-14", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None, truth=None, extra=()):
    C.append(dict(id=f"TF-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy, date=date,
                  kind=kind, amount=amount, devis=devis, photos=list(photos), domain=domain,
                  desc=desc, truth=truth, extra=list(extra)))


def crash():
    p, d, e = R.choice([("ZX-1", "2026-08-21", "2026-08-25"), ("ZX-2", "2026-01-30", "2026-02-11"),
                        ("ZX-3", "2026-10-03", "2026-10-03"), ("ZX-2", "2026-11-30", "2026-12-02"),
                        ("ZX-3", "2026-05-15", "2026-05-19"), ("ZX-1", "2026-12-01", "2026-12-08")])
    v = R.choice([L, F, B])
    return dict(policy=p, date=d, n=R.randrange(280, 4900) + R.choice([0, .5, .9]), e=e, v=v,
                photo=(v, R.choice(HIT[v])))


def base(k, zone="", **kw):
    n = kw.pop("n", k["n"])
    e = kw.pop("e", k["e"])
    return {"policy": k["policy"], "date": k["date"], "amount": round(n), "devis": quote(n, e, zone),
            "photos": [k["photo"]], "truth": {"amount": n, "date": e}, **kw}


for _ in range(84):                                         # prises en charge
    k = crash()
    add("Collision cohérente", COV, **base(
        k, R.choice(["", "", ZONE[k["v"]]]), amount=round(k["n"] * R.choice([.85, 1, 1, 1.25, 1.4])),
        desc=R.choice(TALE)), pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))
for n in range(36):                                         # exclusions
    add("Panne mécanique", NOT, R.choice(["ZX-1", "ZX-4"]), R.choice(["2026-03-19", "2026-09-27"]),
        "mechanical_failure", R.randrange(2, 60) * 100, desc=R.choice(DEAD))
# --- 68 revues humaines ---
for _ in range(9):
    add("Devis absent", HUM, **{**base(crash(), desc=R.choice(TALE)), "devis": None, "truth": None})
for _ in range(7):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK + VAGUE:
    k = crash()
    add("Photo sans dommage ou floue", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Après l'accident, la voiture ne démarre plus.", "Une voiture m'a percuté et le radiateur fuit.",
          "J'ai cogné le trottoir, la direction est morte.", "Engine died right after the crash.",
          "Moteur noyé après une sortie de route.", "Le choc a cassé la boîte.", *ODD]:
    add("Panne déclarée, récit différent ou vague", HUM, kind="mechanical_failure", desc=t)
for t in ["Le moteur a lâché.", "Panne d'embrayage.", "La boîte automatique est morte.",
          "My gearbox broke down.", "Batterie vide."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("ZX-1", "2026-01-31"), ("ZX-2", "2026-12-01"), ("ZX-3", "2026-05-14"), ("ZX-4", "2027-01-01")]:
    add("Hors période", HUM, p, d, devis=quote(1700, "2027-01-15"), photos=[(L, HIT[L][0])])
for _ in range(3):
    add("Garantie collision absente", HUM, "ZX-4", devis=quote(1700, "2026-07-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "??", devis=quote(1700, "2026-07-20"), photos=[(L, HIT[L][0])])
add("Sinistre habitation", HUM, domain="home")
add("Sinistre santé", HUM, domain="health")
for text in ["Devis à venir\nDate : 2026-07-20\n", "Total TTC : 1500 EUR\nTotal TTC : 2500 EUR\nDate : 2026-07-20\n",
             "Montant total TTC : 1700 EUR\n"]:
    add("Devis inexploitable", HUM, devis=("txt", text), photos=[(L, HIT[L][0])])
add("PDF cassé", HUM, devis=("bad", "??"), photos=[(L, HIT[L][0])])
for _ in range(4):
    k = crash()
    add("Deux devis différents", HUM, **base(k, extra=[("second.txt", f"Date du devis : {k['e']}\nMontant total TTC : {k['n'] + 700:.2f} EUR\n")]))
for _ in range(4):
    k = crash()
    add("Constat à une autre date", HUM, **base(k, extra=[("constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 02/04/2026\nCirconstances : choc entre deux véhicules\n")]))
for v in (L, F, B):
    k = crash()
    add("Rayure légère, devis très élevé", HUM, **base(k, n=6800, photos=[(v, LIGHT[v])]))
for v, t in [(L, "On m'a tapé le côté droit."), (F, "Choc à l'arrière."), (B, "Choc à l'avant, sur le capot.")]:
    k = crash()
    add("Zone racontée différente de la photo", HUM, **base(k, desc=t, photos=[(v, R.choice(HIT[v]))]))
# --- 52 revues fraude ---
for _ in range(17):
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.75, 2.2, 4, 9])), desc=R.choice(TALE)))
for _ in range(17):
    k = crash()
    add("Devis antérieur au sinistre", FRA, **base(k, e=R.choice(["2025-10-12", "2026-01-29"]), desc=R.choice(TALE)))
for v, z in [(L, "porte droite"), (F, "hayon"), (B, "pare-chocs avant"), (L, "aile avant droite"),
             (F, "pare-chocs arrière"), (B, "capot"), (L, "flanc droit"), (F, "partie arrière"),
             (B, "optiques avant"), (L, "côté passager")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, **base(k, z, photos=[(v, R.choice(HIT[v]))]))
for _ in range(8):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 5), e="2025-10-12"))

if __name__ == "__main__":
    write(C, POL, ROOT)
