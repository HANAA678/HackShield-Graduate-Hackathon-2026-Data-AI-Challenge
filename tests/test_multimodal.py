"""Lecture du récit, recoupements entre pièces, photos et audio (modèles simulés)."""
import asyncio
import pytest
from backend import ingest, reading, speech, vision
from backend.agents import image, pdf
from backend.errors import AgentError, LowQuality
from backend.orchestrator import process

POLICY = ingest.policies()["POL-SYN-AUTO-001"]
EST = str(ingest.SAMPLE / "repair-estimate.txt")
LEFT = str(ingest.SAMPLE / "damage-left-side.svg")
BASE = {"claim_id": "T", "domain": "auto", "policy_id": "POL-SYN-AUTO-001",
        "incident_date": "2026-11-17", "incident_type": "collision", "description": "",
        "amount_eur": 1850}


def go(files=(EST, LEFT), **kw):
    return asyncio.run(process({**BASE, **kw, "files": list(files)}, POLICY))


# ---------- Récit ----------

@pytest.mark.parametrize("text,kind", [
    ("J'ai eu un choc sur un parking", "collision"),
    ("Engine failure without a collision.", "mechanical_failure"),
    ("Le moteur a lâché, sans aucune collision", "mechanical_failure"),
    ("Panne de moteur après un choc", "mixed"),
    ("Le panneau était tombé", None), ("", None), ("Dommage constaté ce matin", None),
])
def test_type_dans_le_recit(text, kind):
    assert reading.incident_kind(text) == kind


@pytest.mark.parametrize("a,b,clash", [
    (["avant"], ["arriere"], True), (["gauche"], ["droite"], True),
    (["avant", "gauche"], ["gauche"], False), (["arriere"], ["gauche"], False),
    (["avant", "gauche"], ["avant", "droite"], True), ([], ["avant"], False), (["avant", "arriere"], ["arriere"], False),
])
def test_zones_opposees(a, b, clash):
    assert reading.zones_clash(a, b) is clash


def test_avant_de_n_est_pas_une_zone():
    assert reading.zones("avant de partir au travail") == []


def test_panne_apres_choc_n_est_plus_refusee_automatiquement():
    c = go([], incident_type="mechanical_failure",
           description="Le moteur a cassé après un choc contre un trottoir.")
    assert c.decision.route == "human_review" and c.status == "validated"
    assert "ev-form-description" in c.decision.citations


def test_panne_simple_reste_exclue():
    c = go([], incident_type="mechanical_failure", description="Panne moteur, sans choc.")
    assert c.decision.decision == "not_covered"


def test_le_recit_ne_contient_pas_de_texte_brut_au_tableau():
    from backend import board
    c = go(description="<img src=x onerror=alert(1)> choc")
    text = next(t["text"] for t in board.make(c)["r"]["tags"] if t["id"] == "ev-form-description")
    assert "<" not in text


# ---------- Fraude : une contradiction suffit (C-04) ----------

@pytest.mark.parametrize("kw", [{"amount_eur": 9000}, {"incident_date": "2026-11-19"}])
def test_une_seule_contradiction(kw):
    c = go(**kw)
    assert c.decision.route == "fraud_review" and c.decision.decision == "undetermined"
    assert c.store.fraud.score >= .6 and "C-04" in c.decision.citations


def test_zone_differente(tmp_path):
    d = tmp_path / "devis.txt"
    d.write_text("Zone: hayon arriere\nMontant total TTC: 1850 EUR\nDate du devis: 2026-11-18")
    front = tmp_path / "damage-front-bumper.svg"
    front.write_text("<svg><desc>Pare-chocs avant enfonce</desc></svg>")
    c = go([str(d), str(front)])
    assert c.decision.route == "fraud_review" and c.status == "validated"
    assert "ev-image-front-bumper-damage" in c.decision.citations


# ---------- Devis ----------

@pytest.mark.parametrize("text,amount,date", [
    ("Total à payer : 1 850,00 €\nDevis établi le 18/11/2026", 1850, "2026-11-18"),
    ("Montant total HT: 1500 EUR\nMontant total TTC: 1800 EUR\nDate: 18 novembre 2026", 1800, "2026-11-18"),
    ("TOTAL TTC EUR 2.340,50", 2340.5, None),
])
def test_devis_varies(tmp_path, text, amount, date):
    f = tmp_path / "d.txt"
    f.write_text(text, encoding="utf-8")
    a = pdf.run({"files": [str(f)]})[0].attributes
    assert a["amount_eur"] == amount and a.get("estimate_date") == date


def test_totaux_differents(tmp_path):
    f = tmp_path / "d.txt"
    f.write_text("Montant total TTC: 1800 EUR\nNet à payer: 900 EUR", encoding="utf-8")
    with pytest.raises(AgentError):
        pdf.run({"files": [str(f)]})


def test_devis_sans_date_va_chez_un_humain(tmp_path):
    f = tmp_path / "d.txt"
    f.write_text("Montant total TTC: 1850 EUR")
    c = go([str(f), LEFT])
    assert c.decision.route == "human_review" and c.status == "validated"


@pytest.mark.parametrize("text,hit", [
    ("Tole froissee a gauche", True), ("Carrosserie intacte", False), ("Aucune rayure", False),
    ("Pare-chocs intact mais portiere enfoncee", None), ("Vue du vehicule", None),
])
def test_description_image(text, hit):
    assert image.damaged(text) is hit


# ---------- Photos (YOLO simulé) ----------

@pytest.fixture
def photo(tmp_path, monkeypatch):
    f = tmp_path / "auto.jpg"
    f.write_bytes(b"x")
    monkeypatch.setattr(vision, "ready", lambda: True)
    monkeypatch.setattr(vision, "calibration", lambda: {"sure": .5, "validated": True})

    def use(*conf):
        monkeypatch.setattr(vision, "detect", lambda p: [
            {"name": "rayure", "conf": c, "box": [.1, .2, .5, .6]} for c in conf])
        return go([EST, str(f)])
    return use


def test_photo_dommage(photo):
    c = photo(.8)
    assert c.decision.decision == "covered" and "ev-image-photo-1-damage" in c.decision.citations
    assert c.audit["ev-image-photo-1-damage"].zone == [.1, .2, .5, .6]


def test_photo_incertaine(photo):
    c = photo(.35)
    assert c.decision.route == "human_review" and c.status == "validated"


def test_photo_sans_dommage(photo):
    assert photo().decision.route == "human_review"


def test_photo_illisible(tmp_path):
    bad = tmp_path / "x.jpg"
    bad.write_bytes(b"pas une image")
    with pytest.raises(LowQuality):
        vision._detect(str(bad), 0, 0)


# ---------- Audio (Whisper simulé) ----------

def voice(monkeypatch, tmp_path, text, **kw):
    f = tmp_path / "v.mp3"
    f.write_bytes(b"x")
    monkeypatch.setattr(speech, "ready", lambda: True)
    monkeypatch.setattr(speech, "transcribe", lambda p: (text, .9))
    return go([EST, LEFT, str(f)], **kw)


def test_audio_concordant(monkeypatch, tmp_path):
    c = voice(monkeypatch, tmp_path, "Un choc le 17 novembre")
    assert c.decision.decision == "covered" and c.store.get("ev-audio-statement")


@pytest.mark.parametrize("text,kw", [
    ("Un choc le 12 novembre", {}),
    ("Un choc le 17 novembre", {"incident_type": "mechanical_failure"}),
])
def test_audio_contradictoire(monkeypatch, tmp_path, text, kw):
    c = voice(monkeypatch, tmp_path, text, **kw)
    assert c.decision.route == "human_review" and c.status == "validated"
    assert "ev-audio-statement" in c.decision.citations


def test_audio_en_panne(tmp_path):
    f = tmp_path / "v.mp3"
    f.write_bytes(b"x")
    assert go([EST, LEFT, str(f)]).decision.route == "human_review"      # message non lu


@pytest.mark.parametrize("kw", [{"incident_date": "17 novembre"}, {"amount_eur": -5}])
def test_champs_invalides(kw):
    c = go(**kw)
    assert c.decision.needs_human_review and "invalid_input" in c.states


# ---------- PDF scannés (OCR simulé) ----------

@pytest.mark.parametrize("amount,route", [(1850, "automatic"), (1800, "human_review"),
                                          (9000, "fraud_review")])
def test_devis_scanne(tmp_path, monkeypatch, amount, route):
    from backend import ocr
    f = tmp_path / "scan.pdf"
    f.write_bytes(b"x")
    monkeypatch.setattr(pdf, "read_pages", lambda p: [""])
    monkeypatch.setattr(ocr, "ready", lambda: True)
    monkeypatch.setattr(ocr, "read_pages", lambda p, scale=1: [
        "Montant total TTC : 1850,00 EUR\nDate du devis : 2026-11-18"])
    c = go([str(f), LEFT], amount_eur=amount)
    assert c.decision.route == route and c.status == "validated"
    assert "OCR" in c.audit["ev-pdf-estimate-amount"].method


def test_ocr_mots_colles():
    from backend import ocr
    text = ocr.repair("MontantHT:1541,67EUR\nMontanttotalTTC:1850,00EUR\nDatedudevis:2026-11-18")
    assert "Montant total TTC :1850,00EUR" in text and "Date du devis :2026-11-18" in text


# ---------- V17 : négations, plusieurs documents, constat ----------

@pytest.mark.parametrize("text,hit", [
    ("Aucune bosse visible.", False), ("La portière n'est pas endommagée", False),
    ("Rien de cassé", False), ("Sans la moindre rayure", False), ("Rétroviseur pendant", True),
    ("Le pare-chocs ne ferme plus", True), ("Ni choc ni rayure", False),
])
def test_negations(text, hit):
    assert image.damaged(text) is hit


@pytest.mark.parametrize("text,level", [("Légère rayure", "minor"), ("Aile arrachée", "severe"),
                                        ("Porte enfoncée", "moderate")])
def test_gravite(text, level):
    assert image.severity_of(text) == level


def test_pieces_du_vehicule():
    assert set(reading.parts("Portière et rétroviseur gauches")) == {"portière", "rétroviseur"}


def doc(tmp_path, name, text):
    f = tmp_path / name
    f.write_text(text, encoding="utf-8")
    return str(f)


def test_deux_devis_differents(tmp_path):
    other = doc(tmp_path, "b.txt", "Montant total TTC: 2900 EUR\nDate du devis: 2026-11-19")
    c = go([EST, other, LEFT])
    assert c.decision.route == "human_review" and "ev-pdf-estimate-other" in c.decision.citations
    same = doc(tmp_path, "c.txt", "Montant total TTC: 1850 EUR\nDate du devis: 2026-11-18")
    assert go([EST, same, LEFT]).decision.decision == "covered"


def test_constat(tmp_path):
    good = doc(tmp_path, "constat.txt", "CONSTAT AMIABLE\nDate de l'accident : 17/11/2026\nCirconstances : choc à gauche")
    c = go([EST, LEFT, good])
    assert c.decision.decision == "covered" and c.store.get("ev-pdf-statement")
    bad = doc(tmp_path, "constat2.txt", "CONSTAT AMIABLE\nDate de l'accident : 03/10/2026")
    assert go([EST, LEFT, bad]).decision.route == "human_review"


def test_zone_racontee_differente():
    c = go(description="Choc sur le côté droit")
    assert c.decision.route == "human_review" and "ev-form-description" in c.decision.citations


def test_devis_eleve_pour_une_rayure(tmp_path):
    d = doc(tmp_path, "d.txt", "Montant total TTC: 7000 EUR\nDate du devis: 2026-11-18")
    i = doc(tmp_path, "damage-left-side.svg", "<svg><desc>Rayure sur la portiere gauche</desc></svg>")
    c = go([d, i], amount_eur=7000)
    assert c.decision.route == "human_review" and c.status == "validated"


def test_rag_depend_du_dossier():
    from backend.agents import contract
    a = contract.questions({"incident_type": "collision", "files": []})
    b = contract.questions({"incident_type": "mechanical_failure", "files": [EST, LEFT]})
    assert a != b and any("repair estimate" in q for q in a)


@pytest.mark.parametrize("cite", ["ev-clause-c-02", "ev-form-description", "C-03", "C-04"])
def test_citation_reelle_mais_hors_sujet(cite):
    from backend import citations
    c = go(description="Choc à gauche")
    d = c.decision.model_copy(update={"citations": [*c.decision.citations, cite]})
    _, v = citations.verify(d, c.store)
    assert not v.valid and (cite in v.irrelevant or cite in v.unknown)


def test_document_illisible_a_cote_d_un_devis(tmp_path):
    bad = doc(tmp_path, "autre.txt", "Facture sans total lisible")
    c = go([EST, bad, LEFT])
    assert c.decision.route == "human_review" and c.status == "validated"
    assert image.damaged("Pare-chocs avant non endommagé.") is False
