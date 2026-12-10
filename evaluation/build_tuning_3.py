"""Deuxième jeu de test de la V14 (119 dossiers), devenu jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat avant correction : results/history/test-2.json. python -m evaluation.build_tuning_3

Écrit APRÈS le second gel des règles, avec d'autres formulations, polices, montants et devis que
les deux jeux de réglage. Les réponses attendues viennent du contrat (C-01 à C-05). Il ne sert
qu'à mesurer : ses erreurs sont publiées, pas corrigées."""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_3"
POL = {
    "FN-1": (["collision_damage"], "2026-01-01", "2026-12-31", 350),
    "FN-2": (["collision_damage", "glass", "theft"], "2025-09-15", "2026-09-14", 75),
    "FN-3": (["glass", "collision_damage"], "2026-05-01", "2027-04-30", 1500),
    "FN-4": (["third_party_liability"], "2026-03-01", "2027-02-28", 0),
}
R = random.Random(4815162342)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Longue eraflure sur le flanc gauche.", "Bas de caisse gauche abime.",
           "La porte gauche presente une bosse.", "Retroviseur gauche arrache.",
           "Scratches along the left side.", "Tole perforee a gauche."],
       F: ["Phare avant explose.", "Pare-chocs avant decroche.", "Capot bossele.",
           "The front bumper is broken.", "Degats visibles sur la face avant."],
       B: ["Pare-chocs arriere fissure.", "Malle arriere enfoncee.", "Lunette arriere en morceaux.",
           "Dommage sur le feu arriere.", "Rear door damaged."]}
OK = ["Vehicule intact.", "Rien a signaler sur la carrosserie.", "Aucun degat constate.",
      "Vue d'ensemble, voiture propre.", "Sans trace de choc."]
TALE = ["Un bus a accroché ma voiture en tournant.", "Collision avec un vélo au rond-point.",
        "J'ai mal évalué la distance et j'ai embouti la voiture de devant.",
        "Voiture rayée par un inconnu devant chez moi.", "A lorry crashed into my car.",
        "Choc léger dans un parking souterrain.", "J'ai perdu le contrôle sous la pluie.",
        "Le conducteur d'en face n'a pas respecté le stop.", "", ""]
DEAD = ["Panne sur l'autoroute, dépannage demandé.", "Surchauffe du moteur en plein été.",
        "La courroie de distribution a lâché.", "Alternator dead, engine will not start.",
        "Le véhicule s'est arrêté tout seul, sans choc.", "Problème de boîte automatique.",
        "Pompe à injection défectueuse."]
ZONE = {L: "flanc gauche", F: "bloc avant", B: "partie arriere"}


def money(n):
    whole, cents = int(n), round(n % 1 * 100)
    return R.choice([f"{whole},{cents:02d}", f"{whole}.{cents:02d}",
                     f"{whole:,}".replace(",", " ") + f",{cents:02d}",
                     f"{whole:,}".replace(",", ".") + f",{cents:02d}"])


MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


def fr(d):
    y, m, j = d.split("-")
    return R.choice([d, f"{j}/{m}/{y}", f"{int(j)} {MONTHS[int(m) - 1]} {y}"])


def quote(n, when, zone=""):
    z, t, d = f"Zone endommagee: {zone}\n" if zone else "", money(n), fr(when)
    text = R.choice([
        f"ATELIER DEMO\nDATE DU DEVIS: {d}\n{z}Peinture {n * .3:.2f}\nTolerie {n * .7:.2f}\nMONTANT TOTAL TTC = {t}\n",
        f"Devis etabli le {d}\nClient : fictif\n{z}Sous-total TTC : {n * .5:.2f}\nTotal TTC {t} EUR\n",
        f"{z}Prestation complete\nTotal a payer TTC : {t} EUR\nFait le {d}\n",
        f"Facture pro forma\nDate : {d}\n{z}Montant TTC : {t} euros\n",
        f"Expertise simplifiee du {d}\n{z}Cout total des reparations : {t} EUR\n",
        f"Devis emis le {d}\n{z}Total HT: {n / 1.2:.2f} EUR\nTotal general TTC: {t} EUR\n",
    ])
    return (R.choice(["txt", "pdf"]), text)


C = []


def add(why, expect, policy="FN-1", date="2026-08-03", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None):
    C.append(dict(id=f"FINAL-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy,
                  date=date, kind=kind, amount=amount, devis=devis, photos=list(photos),
                  domain=domain, desc=desc))


def crash():
    p, d, e = R.choice([("FN-1", "2026-12-01", "2026-12-04"), ("FN-2", "2026-06-11", "2026-06-29"),
                        ("FN-3", "2026-10-19", "2026-10-19"), ("FN-1", "2026-01-01", "2026-01-08"),
                        ("FN-2", "2026-09-14", "2026-09-15")])
    v = R.choice([L, F, B])
    return dict(policy=p, date=d, n=R.randrange(300, 7200) + R.choice([0, .99]), e=e, v=v,
                photo=(v, R.choice(HIT[v])))


def base(k, **kw):
    return {"policy": k["policy"], "date": k["date"], "amount": round(k["n"]),
            "devis": quote(k["n"], k["e"]), "photos": [k["photo"]], **kw}


for _ in range(42):                                         # prises en charge
    k = crash()
    add("Collision cohérente", COV, **base(
        k, amount=round(k["n"] * R.choice([.9, 1, 1.2, 1.45])), desc=R.choice(TALE),
        devis=quote(k["n"], k["e"], R.choice(["", "", ZONE[k["v"]]]))),
        pay=round(max(0, k["n"] - POL[k["policy"]][3]), 2))
for n in range(18):                                         # exclusions
    add("Panne mécanique", NOT, R.choice(["FN-1", "FN-4"]), R.choice(["2026-03-01", "2026-07-07"]),
        "mechanical_failure", R.randrange(2, 90) * 100, desc=R.choice(DEAD + [""]))
for _ in range(5):                                          # revues humaines
    k = crash()
    add("Devis absent", HUM, **base(k, devis=None, desc=R.choice(TALE)))
for _ in range(4):
    add("Photo absente", HUM, **base(crash(), photos=[]))
for t in OK:
    k = crash()
    add("Photo sans dommage", HUM, **base(k, photos=[(k["v"], t)]))
for t in ["Après une collision sur la nationale, la voiture a calé définitivement.",
          "Moteur cassé : une voiture m'avait percuté la veille.",
          "J'ai roulé dans un nid-de-poule, le carter est percé.",
          "Breakdown following an accident with a van.", "Quelqu'un a forcé la serrure."]:
    add("Panne déclarée, autre récit", HUM, kind="mechanical_failure", desc=t)
for t in ["Le moteur ne tourne plus.", "Panne totale de la boîte de vitesses.",
          "Plus de freins, le garage dit que c'est l'usure.", "Dead battery."]:
    add("Collision déclarée, panne racontée", HUM, **base(crash(), desc=t))
for p, d in [("FN-2", "2026-09-15"), ("FN-3", "2026-04-30"), ("FN-4", "2026-02-28")]:
    add("Hors période", HUM, p, d, devis=quote(1800, "2026-09-20"), photos=[(L, HIT[L][1])])
add("Garantie collision absente", HUM, "FN-4", devis=quote(2000, "2026-08-05"), photos=[(L, HIT[L][1])])
add("Police inconnue", HUM, "ZZ", devis=quote(2000, "2026-08-05"), photos=[(L, HIT[L][1])])
add("Sinistre santé", HUM, domain="health")
add("Devis vide", HUM, devis=("txt", "   \n"), photos=[(L, HIT[L][1])])
add("Devis PDF cassé", HUM, devis=("bad", "xx"), photos=[(L, HIT[L][1])])
for n in range(9):                                          # revues fraude
    k = crash()
    add("Montant très gonflé", FRA, **base(k, amount=round(k["n"] * R.choice([1.8, 2.5, 8])), desc=R.choice(TALE)))
for n in range(9):
    k = crash()
    old = R.choice(["2025-12-30", "2025-12-31"])
    add("Devis antérieur au sinistre", FRA, **base(k, devis=quote(k["n"], old), desc=R.choice(TALE)))
for v, z in [(L, "aile droite"), (F, "coffre"), (B, "phares et capot"), (L, "porte passager"),
             (F, "feux arriere"), (B, "essieu avant")]:
    add("Zone réparée différente de la photo", FRA, **{
        **base(k := crash()), "devis": quote(k["n"], k["e"], z), "photos": [(v, R.choice(HIT[v]))]})
for n in range(4):
    k = crash()
    add("Double contradiction", FRA, **base(k, amount=round(k["n"] * 5), devis=quote(k["n"], "2025-12-30")))

if __name__ == "__main__":
    write(C, POL, ROOT)
