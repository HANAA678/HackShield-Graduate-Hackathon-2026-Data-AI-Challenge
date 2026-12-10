"""Photos réelles prudentes, plusieurs photos, dates de devis, sécurité."""
from datetime import date, timedelta
import pytest
from PIL import Image
from backend import ingest, vision
from backend.agents import image, pdf
from backend.errors import ExtractionFailed
from tests.test_api import api, depot, PHOTO  # noqa: F401
from tests.test_perturbations import go


def jpg(path, day=None):
    im = Image.effect_noise((400, 300), 90).convert("RGB")
    exif = Image.Exif()
    if day:
        exif.get_ifd(0x8769)[0x9003] = day.replace("-", ":") + " 10:00:00"
    im.save(path, exif=exif)
    return path


def seen(monkeypatch, conf):
    monkeypatch.setattr(vision, "ready", lambda: True)
    monkeypatch.setattr(vision, "calibration", lambda: {"sure": .55, "auto": .7, "validated": True})
    monkeypatch.setattr(vision, "detect", lambda p: [{"name": "bosse", "conf": conf, "box": [0, 0, 1, 1]}])


@pytest.mark.parametrize("conf, severity", [(.4, "uncertain"), (.6, "uncertain"), (.69, "uncertain"), (.7, "moderate"), (.95, "moderate")])
def test_seuil_pour_payer(tmp_path, monkeypatch, conf, severity):
    seen(monkeypatch, conf)
    assert image.photo(jpg(tmp_path / "a.jpg"), 1).attributes["severity"] == severity


def test_date_de_la_photo(tmp_path):
    assert vision.taken(jpg(tmp_path / "a.jpg", "2026-03-04")) == "2026-03-04"
    assert vision.taken(jpg(tmp_path / "b.jpg")) is None
    (tmp_path / "c.jpg").write_bytes(b"x")
    assert vision.taken(tmp_path / "c.jpg") is None


@pytest.mark.parametrize("day, route", [("2026-11-01", "fraud_review"), ("2026-11-17", "automatic"), (None, "automatic")])
def test_photo_avant_le_sinistre(tmp_path, monkeypatch, day, route):
    seen(monkeypatch, .9)
    claim, _ = ingest.load_official()[0]
    docs = [f for f in claim["files"] if not str(f).endswith(".svg")]
    c = go({"files": [*docs, str(jpg(tmp_path / "a.jpg", day))]})
    assert c.decision.route == route
    if day and route != "automatic":
        assert not any(x.get("state") for x in c.attempts if not x["valid"])   # citations acceptées
        assert "Photo antérieure" in " ".join(c.decision.fraud_signals)


def test_une_photo_ratee_ne_perd_pas_les_autres(tmp_path):
    bad = tmp_path / "vide.svg"
    bad.write_text("<svg></svg>")
    claim, _ = ingest.load_official()[0]
    assert go({"files": [str(bad), *claim["files"]]}).decision.route == "automatic"
    assert go({"files": [str(bad)]}).decision.route == "human_review"


@pytest.mark.parametrize("text, day", [
    ("Estimation établie le 03/05/2026\nTotal TTC : 10 EUR", "2026-05-03"),
    ("Réf 12, 03/05/2026\nTotal TTC : 10 EUR", "2026-05-03"),
    ("Accident le 03/05/2026\nTotal TTC : 10 EUR", None),
    ("Valable jusqu'au 03/05/2026\nTotal TTC : 10 EUR", None),
    ("03/05/2026 et 04/05/2026\n05/05/2026\nTotal TTC : 10 EUR", "2026-05-03"),
])
def test_date_du_devis(tmp_path, text, day):
    f = tmp_path / "d.txt"
    f.write_text(text, "utf-8")
    e = pdf.extract(f, *pdf.pages_of(f))
    if "04/05" in text:                     # plusieurs dates : on ne choisit pas
        assert "estimate_date" not in e.attributes
    else:
        assert e.attributes.get("estimate_date") == day


def test_sinistre_futur_refuse(api):  # noqa: F811
    assert depot(api, [("p.svg", PHOTO)], incident_date=(date.today() + timedelta(days=9)).isoformat()).status_code == 422


def test_entetes(api):  # noqa: F811
    assert api.get("/me").headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("text", ["Rien n'est cassé sur cette photo.", "It isn't dented.", "Free from any dent.", "Zéro rayure.", "Nothing is broken.", "Carrosserie d'avant l'accident.", "Nul impact à signaler.", "Choc annoncé mais invisible.", "Le client parle d'un choc.",
                                  "Photo prise avant le choc.", "Dégâts inventés ?", "Neither dent nor scratch.", "Dommages inexistants.", "Les rayures ont été effacées.", "Absence de choc.",
                                  "Pare-brise et essuie-glaces.", "La bosse a disparu.", "Il y a peut-être une bosse.",
                                  "Dommage réparé.", "No visible sign of damage.", "Ce phare n'a jamais été cassé."])
def test_negation_ne_prouve_jamais_un_dommage(text):
    assert image.damaged(text) is not True


@pytest.mark.parametrize("text", ["Total TTC : 18 500 MAD", "Total TTC : 18 500 DH", "Total TTC : $ 1850", "Total TTC 1850,00 dirhams"])
def test_autre_devise_refusee(tmp_path, text):
    f = tmp_path / "d.txt"
    f.write_text("Date : 2026-11-18\n" + text + "\n", "utf-8")
    with pytest.raises(ExtractionFailed):
        pdf.extract(f, *pdf.pages_of(f))


BON = "Date : 2026-11-18\nTotal TTC : 1850 EUR\n"


@pytest.mark.parametrize("text, change", [
    ("AVOIR\n" + BON, {}), ("DEVIS ANNULÉ\n" + BON, {}), ("Date : 2026-11-18\nTotal TTC : -1850 EUR\n", {}),
    ("Date : 2030-11-18\nTotal TTC : 1850 EUR\n", {}), (BON, {"amount_eur": 200}),
    (BON, {"description": "On m'a volé ma voiture, choc à l'avant"}),
    (BON, {"description": "Choc contre un mur, je l'ai fait exprès"}),
    (BON, {"description": "Accident, j'avais bu de l'alcool"}),
    (BON, {"description": "J'avais trop bu, accident."}),
    (BON, {"description": "J'ai embouti sa voiture exprès."}),
    (BON, {"description": "Course de rue, j'ai percuté un mur."}),
    (BON, {"description": "J'ai bu, puis j'ai percuté un arbre"}),
])
def test_cas_louches_vont_chez_un_humain(tmp_path, text, change):
    f = tmp_path / "d.txt"
    f.write_text(text, "utf-8")
    claim, _ = ingest.load_official()[0]
    svg = [x for x in claim["files"] if str(x).endswith(".svg")]
    assert go({"files": [*svg, str(f)]}).decision.route in ("automatic", "human_review")
    assert go({"files": [*svg, str(f)], **change}).decision.route == "human_review"
