"""Premier jeu de test de la V14 (100 dossiers), devenu jeu de RÉGLAGE : ses erreurs ont été lues.
Résultat obtenu avant correction : results/history/test-1.json. python -m evaluation.build_tuning_2

Écrit APRÈS le gel des règles, avec des formulations, des polices et des montants différents du
jeu de réglage. Chaque réponse attendue vient de la lecture du contrat (C-01 à C-05). Il ne doit
servir qu'à mesurer : corriger une règle en le regardant obligerait à écrire un nouveau jeu."""
import random
from pathlib import Path
from .build_dataset import COV, FRA, HUM, NOT, write

ROOT = Path(__file__).parent / "dataset_tuning_2"
POL = {
    "TS-1": (["collision_damage", "glass"], "2025-11-01", "2026-10-31", 180),
    "TS-2": (["theft", "collision_damage"], "2026-02-10", "2027-02-09", 420),
    "TS-3": (["collision_damage"], "2026-04-01", "2026-09-15", 950),
    "TS-4": (["third_party_liability", "glass"], "2026-01-01", "2026-12-31", 100),
}
R = random.Random(20261210)
L, F, B = "damage-left-side", "damage-front-bumper", "damage-rear-view"
HIT = {L: ["Portiere conducteur enfoncee, cote gauche.", "Flanc gauche cabosse et peinture arrachee.",
           "Profonde griffure le long de la porte gauche.", "Aile gauche pliee.",
           "Left door dented.", "Trace de choc lateral a gauche."],
       F: ["Capot deforme et optique brisee.", "Calandre enfoncee a l'avant.",
           "Front bumper cracked.", "Pare-chocs avant fendu.", "Bouclier avant ecrase."],
       B: ["Hayon cabosse.", "Feu arriere casse.", "Rear bumper scratched.",
           "Pare-chocs arriere arrache.", "Coffre enfonce."]}
OK = ["Aucune trace d'impact visible.", "Vehicule en parfait etat.", "No visible damage.",
      "Carrosserie sans defaut."]
TALE = ["Une autre voiture m'a percuté au feu rouge.", "J'ai heurté un poteau en reculant.",
        "Accrochage sur le parking du supermarché.", "Another car hit me at a junction.",
        "Un scooter m'est rentré dedans.", "Je me suis fait emboutir sur le périphérique.",
        "J'ai glissé sur du verglas et tapé le muret.", "Quelqu'un a abîmé ma voiture la nuit.", ""]
DEAD = ["La voiture ne démarre plus.", "Le moteur a serré sur l'autoroute.",
        "Boîte de vitesses hors service.", "Gearbox failure on the motorway.",
        "Voyant moteur allumé puis arrêt complet, aucun accident.", "Turbo cassé."]
ZONE = {L: "cote gauche", F: "avant du vehicule", B: "arriere"}


def money(n):
    return R.choice([f"{n}", f"{n:.2f}", f"{n:,.2f}".replace(",", " ").replace(".", ","),
                     f"{n:,.2f}".replace(",", ".")[:-3] + f",{round(n % 1 * 100):02d}"])


def fr(d):
    y, m, j = d.split("-")
    return R.choice([d, f"{j}/{m}/{y}", f"{j}.{m}.{y}"])


def quote(n, when, zone="", form=None):
    """Cinq présentations de devis, dont deux avec sous-totaux."""
    z, t = f"Zone a reparer : {zone}\n" if zone else "", money(n)
    form = R.randrange(5) if form is None else form
    text = [
        f"GARAGE FICTIF A\nDevis no {R.randrange(999)}\nDate du devis : {fr(when)}\n{z}Montant total TTC : {t} EUR\n",
        f"Carrosserie Exemple\nDevis emis le {fr(when)}\n{z}Total HT : {n / 1.2:.2f}\nTVA 20 % : {n - n / 1.2:.2f}\nTotal TTC : {t} EUR\n",
        f"ESTIMATION\nDate : {fr(when)}\n{z}Pieces : {n * .6:.2f} EUR\nMain d'oeuvre : {n * .4:.2f} EUR\nTotal general TTC : {t} EUR\n",
        f"Devis de reparation\nFait le {fr(when)}\n{z}Net a payer : {t} EUR\n",
        f"Auto Services\nDate d'emission : {fr(when)}\n{z}Montant a regler (toutes taxes) : {t} EUR\n",
    ][form]
    return (R.choice(["txt", "txt", "pdf"]), text)


C = []


def add(why, expect, policy="TS-2", date="2026-06-18", kind="collision", amount=2000, devis=None,
        photos=(), domain="auto", desc="", pay=None):
    C.append(dict(id=f"TEST-{len(C) + 1:03d}", why=why, expect=expect, pay=pay, policy=policy,
                  date=date, kind=kind, amount=amount, devis=devis, photos=list(photos),
                  domain=domain, desc=desc))


def crash():
    """Un sinistre cohérent : police, date, devis, photo de la même zone."""
    p, d, e = R.choice([("TS-1", "2026-03-04", "2026-03-09"), ("TS-2", "2026-07-21", "2026-07-21"),
                        ("TS-3", "2026-05-30", "2026-06-04"), ("TS-2", "2026-11-02", "2026-11-12")])
    n, v = R.randrange(60, 480) * 10 + R.choice([0, 0, .5]), R.choice([L, F, B])
    return dict(policy=p, date=d, n=n, e=e, v=v, photo=(v, R.choice(HIT[v])))


# --- 36 prises en charge (C-01, C-05) ---
for _ in range(36):
    k = crash()
    ded = POL[k["policy"]][3]
    add("Collision cohérente", COV, k["policy"], k["date"], amount=round(k["n"] * R.choice([1, 1, 1.15, 1.35])),
        devis=quote(k["n"], k["e"], R.choice(["", ZONE[k["v"]]])), photos=[k["photo"]],
        desc=R.choice(TALE), pay=round(max(0, k["n"] - ded), 2))
# --- 14 exclusions (C-02) ---
for n in range(14):
    add("Panne mécanique", NOT, R.choice(["TS-2", "TS-4"]), R.choice(["2026-02-20", "2026-08-08"]),
        "mechanical_failure", R.randrange(4, 60) * 100,
        quote(1500, "2026-08-12") if n % 4 == 0 else None, desc=R.choice(DEAD + [""]))
# --- 26 revues humaines (C-03) ---
for _ in range(4):
    k = crash()
    add("Devis absent", HUM, k["policy"], k["date"], photos=[k["photo"]], desc=R.choice(TALE))
for _ in range(3):
    k = crash()
    add("Photo absente", HUM, k["policy"], k["date"], amount=k["n"], devis=quote(k["n"], k["e"]))
for t in OK:
    k = crash()
    add("Photo sans dommage", HUM, k["policy"], k["date"], amount=k["n"],
        devis=quote(k["n"], k["e"]), photos=[(k["v"], t)])
for t in ["La voiture est tombée en panne après avoir heurté un trottoir.",
          "Suite à l'accident le radiateur a fui et le moteur a surchauffé.",
          "Un camion m'a touché, depuis la direction est bloquée.",
          "The engine stopped after I crashed into a kerb."]:
    add("Panne qui suit un choc", HUM, kind="mechanical_failure", desc=t)
for t in ["Le moteur a fumé puis s'est arrêté, rien n'a été touché.",
          "Embrayage mort sur l'autoroute.", "Ma batterie est à plat."]:
    k = crash()
    add("Collision déclarée, panne racontée", HUM, k["policy"], k["date"], amount=k["n"],
        devis=quote(k["n"], k["e"]), photos=[k["photo"]], desc=t)
for p, d in [("TS-3", "2026-09-16"), ("TS-1", "2025-10-31")]:
    add("Hors période", HUM, p, d, devis=quote(2000, "2026-09-20"), photos=[(L, HIT[L][0])])
add("Garantie collision absente", HUM, "TS-4", devis=quote(2000, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Police inconnue", HUM, "TS-99", devis=quote(2000, "2026-06-20"), photos=[(L, HIT[L][0])])
add("Responsabilité civile, hors automobile", HUM, domain="liability")
add("Devis sans total", HUM, devis=("txt", "Devis\nDate : 2026-06-20\nA voir apres demontage\n"),
    photos=[(L, HIT[L][0])])
add("Deux totaux différents", HUM, devis=("txt", "Date du devis : 2026-06-20\nMontant total TTC : 2000 EUR\nNet a payer : 1400 EUR\n"),
    photos=[(L, HIT[L][0])])
add("Devis non daté", HUM, devis=("txt", "Total TTC : 2000 EUR\n"), photos=[(L, HIT[L][0])])
# --- 24 revues fraude (C-04) ---
for n in range(8):
    k = crash()
    add("Montant très gonflé", FRA, k["policy"], k["date"], amount=round(k["n"] * R.choice([2, 3, 6])),
        devis=quote(k["n"], k["e"]), photos=[k["photo"]], desc=R.choice(TALE))
for n in range(8):
    k = crash()
    add("Devis antérieur au sinistre", FRA, k["policy"], k["date"], amount=k["n"],
        devis=quote(k["n"], R.choice(["2026-01-15", "2026-02-27"])), photos=[k["photo"]], desc=R.choice(TALE))
for v, z in [(L, "portiere avant droite"), (F, "pare-chocs arriere"), (B, "capot et calandre"),
             (L, "cote passager")]:
    k = crash()
    add("Zone réparée différente de la photo", FRA, k["policy"], k["date"], amount=k["n"],
        devis=quote(k["n"], k["e"], z), photos=[(v, R.choice(HIT[v]))])
for n in range(4):
    k = crash()
    add("Montant gonflé et devis antérieur", FRA, k["policy"], k["date"], amount=round(k["n"] * 4),
        devis=quote(k["n"], "2026-01-09"), photos=[k["photo"]])

if __name__ == "__main__":
    write(C, POL, ROOT)
