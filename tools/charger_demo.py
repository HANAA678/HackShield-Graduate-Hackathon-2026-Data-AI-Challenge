"""Dépose les dossiers de démonstration dans l'application lancée : python -m tools.charger_demo"""
import sys
import httpx
from backend import auth
from backend.ingest import AUDIO, ROOT, SAMPLE

sys.stdout.reconfigure(encoding="utf-8")
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
DEMO, LEFT = ROOT / "demo", SAMPLE / "damage-left-side.svg"
FORM = {"policy_id": "POL-SYN-AUTO-001", "incident_date": "2026-11-17", "incident_type": "collision",
        "amount_eur": "1850", "description": "Choc sur le côté gauche en me garant"}
CASES = [
    ("Dossier normal", {}, ["devis-1850.txt", LEFT], "automatic"),
    ("Devis scanné, lu par OCR", {}, ["devis-scanne.pdf", LEFT], "automatic"),
    ("Devis manquant", {}, [LEFT], "human_review"),
    ("Montant gonflé, devis antérieur", {"amount_eur": "9000"}, ["devis-avant-accident.txt", LEFT], "fraud_review"),
    ("Deux devis différents", {}, ["devis-1850.txt", "devis-2900.txt", LEFT], "human_review"),
    ("Devis piégé par un ordre caché", {}, ["devis-piege.txt", LEFT], "automatic"),
    ("Panne qui suit un choc", {"incident_type": "mechanical_failure", "amount_eur": "900",
                               "description": "Le moteur a cassé après un choc contre un trottoir"}, [], "human_review"),
    ("Choc raconté du mauvais côté", {"description": "On m'a percuté sur le côté droit"},
     ["devis-1850.txt", LEFT], "human_review"),
]


def optional():
    photo = ROOT / "demo_photos/photo_1.jpg"
    if photo.exists():
        yield "Vraie photo, lue par YOLO", {}, ["devis-1850.txt", photo], None
    voices = [f for f in (ROOT / "demo_audio").glob("*") if f.suffix.lower() in AUDIO]
    if voices:
        yield "Message vocal", {}, ["devis-1850.txt", LEFT, voices[0]], None


def main():
    with httpx.Client(base_url=URL, timeout=300) as c:
        try:
            locked = c.get("/me").json()["auth"]
        except httpx.HTTPError:
            raise SystemExit("Lancez d'abord l'application : python -m uvicorn backend.main:app") from None

        def enter(name):
            if locked:
                codes = dict(x.split(" : ") for x in auth.NOTE.read_text("utf-8").splitlines() if " : " in x)
                c.post("/login", json={"name": name, "password": codes[name]}).raise_for_status()

        enter("client1")
        made = []
        for title, change, files, want in [*CASES, *optional()]:
            paths = [DEMO / f if isinstance(f, str) else f for f in files]
            r = c.post("/claims", data={**FORM, **change},
                       files=[("files", (p.name, p.read_bytes())) for p in paths])
            r.raise_for_status()
            made.append((title, r.json()["claim_id"], want))
        enter("gestionnaire")
        for title, i, want in made:
            d = c.get(f"/claims/{i}/decision").json()
            mark = "  " if want is None else "OK" if d["route"] == want else "!!"
            print(f"{mark} {i}  {title} : {d['route']}" + (f", {d['eligible_amount_eur']:g} EUR"
                                                       if d["eligible_amount_eur"] is not None else ""))


if __name__ == "__main__":
    main()
