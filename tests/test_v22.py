"""Le kit officiel et les fichiers du notebook doivent marcher sans réglage."""
import json
import zipfile
from backend import auth, vision
from tests.test_api import api, depot, PHOTO
from tools import import_colab


def test_dessin_du_kit_accepte_par_defaut(api, monkeypatch):
    monkeypatch.delenv("VERICLAIM_DEMO_SVG", raising=False)
    assert depot(api, [("p.svg", PHOTO)]).status_code == 201


def test_calibration_du_notebook(tmp_path):
    f = tmp_path / "cal.json"
    f.write_text(json.dumps({"sure": .55, "test_fausses_alertes_pct": 7.0}))
    assert vision.calibration(f)["validated"] is True
    f.write_text(json.dumps({"sure": .55}))
    assert vision.calibration(f)["validated"] is False


def test_import_ignore_les_photos(tmp_path, monkeypatch):
    f = tmp_path / "vision_resultats.zip"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("demo_photos/photo_1.jpg", "x")
        z.writestr("results/vision_metrics.json", "{}")
    monkeypatch.setattr(import_colab, "ROOT", tmp_path / "app")
    assert import_colab.import_archive(f) == ["results/vision_metrics.json"]
    assert not (tmp_path / "app/demo_photos").exists()


def test_contrat_d_un_autre_client():
    assert auth.policy_allowed("client1", "POL-SYN-AUTO-001")
    assert not auth.policy_allowed("client1", "POL-SYN-AUTO-003")
    assert auth.policy_allowed("client1", "INCONNU")      # part en revue humaine
