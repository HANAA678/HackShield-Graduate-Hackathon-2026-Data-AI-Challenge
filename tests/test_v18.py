"""Et si ?, demande de pièces, pièces déjà vues, vote OCR."""
import asyncio
import pytest
from PIL import Image, ImageDraw
from backend import counterfactual, ingest, ocr, prints, recovery
from backend.agents import pdf
from backend.errors import AgentError
from backend.orchestrator import process
from tests.test_api import DEVIS, PHOTO, api, depot  # noqa: F401

DOSSIERS = {c["claim_id"]: (c, p) for c, p in ingest.load_official()}


def case(i, **kw):
    c, p = DOSSIERS[i]
    return asyncio.run(process({**c, **kw}, p))


def test_et_si_piece_manquante():
    r = asyncio.run(counterfactual.explain(case("CLM-SYN-002")))
    assert r["status"] == "open" and r["ways"][0]["decision"] == "covered"
    assert len(r["ways"][0]["changes"]) == 2          # il manque le devis ET une photo du dommage


def test_et_si_dossier_suspect():
    r = asyncio.run(counterfactual.explain(case("CLM-SYN-003")))
    assert any("devis" in c for w in r["ways"] for c in w["changes"])


def test_et_si_deja_decide():
    r = asyncio.run(counterfactual.explain(case("CLM-SYN-001")))
    assert r["status"] == "decided" and {x["route"] for x in r["tipping"]} == {"human_review", "fraud_review"}
    assert asyncio.run(counterfactual.explain(case("CLM-SYN-004")))["tipping"] == []


def test_et_si_ne_modifie_rien():
    c = case("CLM-SYN-003")
    before = c.model_dump_json()
    asyncio.run(counterfactual.explain(c))
    assert c.model_dump_json() == before


def test_demande_de_pieces():
    assert {x["code"] for x in recovery.needed(case("CLM-SYN-002"))} == {"devis", "photo_nette"}
    assert recovery.needed(case("CLM-SYN-001")) == [] and recovery.message(case("CLM-SYN-001")) == ""


def test_la_demande_ne_revele_pas_le_soupcon():
    c = case("CLM-SYN-003")
    assert recovery.needed(c) == [] and "fraude" not in recovery.message(c).lower()


def picture(path, seed=0):
    im = Image.new("RGB", (640, 480), "#778899")
    d = ImageDraw.Draw(im)
    for k in range(14):
        x, y = (k * 97 + seed * 53) % 560, (k * 61 + seed * 31) % 400
        d.rectangle([x, y, x + 90, y + 70], fill=((k * 40) % 255, (k * 90 + seed * 60) % 255, (k * 23) % 255))
    im.save(path)
    return path


def test_photo_recompressee_reconnue(tmp_path):
    a = picture(tmp_path / "a.png")
    b = tmp_path / "b.jpg"
    Image.open(a).resize((400, 300)).save(b, quality=45)
    assert prints.seen_before([b], [a])
    assert not prints.seen_before([picture(tmp_path / "c.png", seed=3)], [a])


def test_image_unie_ignoree(tmp_path):
    for n in ("a", "b"):
        Image.new("RGB", (300, 300), "gray" if n == "a" else "silver").save(tmp_path / f"{n}.png")
    assert not prints.seen_before([tmp_path / "a.png"], [tmp_path / "b.png"])


def test_pieces_de_demonstration_ignorees():
    f = ingest.SAMPLE / "repair-estimate.txt"
    assert not prints.seen_before([f], [f])


def test_devis_reutilise(api):  # noqa: F811
    mine = DEVIS + b"\nGarage du test"
    depot(api, [("d.txt", mine), ("damage-left-side.svg", PHOTO)])
    i = depot(api, [("d.txt", mine), ("damage-left-side.svg", PHOTO)]).json()["claim_id"]
    assert api.get(f"/claims/{i}/decision").json()["route"] == "fraud_review"


def test_route_et_si(api):  # noqa: F811
    r = api.get("/claims/CLM-SYN-002/what-if").json()
    assert r["ways"] and "devis" in r["message"]


@pytest.mark.parametrize("other,ok", [("1850,00", True), ("7850,00", False)])
def test_vote_ocr(tmp_path, monkeypatch, other, ok):
    f = tmp_path / "s.pdf"
    f.write_bytes(b"x")
    line = "Montant total TTC : {} EUR\nDate du devis : 2026-11-18"
    monkeypatch.setattr(pdf, "read_pages", lambda p: [""])
    monkeypatch.setattr(ocr, "ready", lambda: True)
    monkeypatch.setattr(ocr, "read_pages",
                        lambda p, scale=2.5: [line.format("1850,00" if scale == 2.5 else other)])
    if ok:
        assert pdf.run({"files": [str(f)]})[0].attributes["amount_eur"] == 1850
    else:
        with pytest.raises(AgentError):
            pdf.run({"files": [str(f)]})
