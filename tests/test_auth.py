"""Connexion et droits : contrôlés par le serveur, interdits par défaut."""
import pytest
from backend import auth, main
from tests.test_api import DEVIS, PHOTO, api, depot  # noqa: F401


@pytest.fixture
def secure(api, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(auth, "enabled", lambda: True)
    monkeypatch.setattr(auth, "ACCOUNTS", tmp_path / "comptes.json")
    monkeypatch.setattr(auth, "NOTE", tmp_path / "note.txt")
    monkeypatch.setattr(auth, "SESSIONS", {})
    monkeypatch.setattr(auth, "FAILS", {})
    auth.accounts()
    codes = dict(x.split(" : ") for x in auth.NOTE.read_text("utf-8").splitlines() if " : " in x)

    def enter(name):
        api.cookies.clear()
        assert api.post("/login", json={"name": name, "password": codes[name]}).status_code == 200
        return api
    return enter


@pytest.mark.parametrize("path", ["/claims", "/claims/CLM-SYN-001", "/reviews", "/metrics",
                                  "/rejected", "/evidence-lab", "/claims/CLM-SYN-001/trace", "/ai"])
def test_sans_connexion(secure, api, path):  # noqa: F811
    assert api.get(path).status_code == 401
    assert api.get("/").status_code == 200 and api.get("/me").json()["role"] is None


def test_client_ne_voit_que_ses_dossiers(secure):
    a = secure("client1")
    mine = depot(a, [("d.txt", DEVIS), ("damage-left-side.svg", PHOTO)], amount_eur="9000",
                 ).json()["claim_id"]
    assert [c["claim_id"] for c in a.get("/claims").json()] == [mine]
    assert a.get("/claims/CLM-SYN-001").status_code == 404
    b = secure("client2")
    assert b.get("/claims").json() == []
    for path in ("", "/letter", "/files/0"):
        assert b.get(f"/claims/{mine}{path}").status_code == 404
    assert b.post(f"/claims/{mine}/contest").status_code == 404
    g = secure("gestionnaire")
    assert len(g.get("/claims").json()) == 6 and g.get(f"/claims/{mine}").json()["decision"]["fraud_score"]


def test_client_ne_voit_ni_score_ni_signal(secure):
    a = secure("client1")
    mine = depot(a, [("d.txt", DEVIS), ("damage-left-side.svg", PHOTO)], amount_eur="9000").json()["claim_id"]
    case = a.get("/claims/" + mine)
    assert "fraud_review" not in case.text and "fois" not in case.text and "C-04" not in case.text
    assert case.json()["decision"]["fraud_score"] is None


@pytest.mark.parametrize("method,path", [
    ("get", "/reviews"), ("get", "/metrics"), ("post", "/bench"), ("get", "/rejected"),
    ("get", "/claims/X/trace"), ("post", "/claims/X/review"), ("post", "/claims/X/simulate"),
    ("get", "/claims/X/evidence-store"), ("get", "/claims/X/decision"), ("post", "/claims/X/chat")])
def test_client_interdit(secure, method, path):
    a = secure("client1")
    mine = depot(a).json()["claim_id"]
    r = getattr(a, method)(path.replace("X", mine), **({"json": {}} if method == "post" else {}))
    assert r.status_code in (403, 404)


def test_mauvais_mot_de_passe(secure, api):  # noqa: F811
    for _ in range(auth.MAX_FAILS):
        assert api.post("/login", json={"name": "client1", "password": "x"}).status_code == 401
    assert api.post("/login", json={"name": "client1", "password": "x"}).status_code == 429


def test_deconnexion(secure):
    a = secure("gestionnaire")
    a.post("/logout")
    assert a.get("/claims").status_code == 401


def test_mots_de_passe_non_stockes_en_clair(secure):
    note = auth.NOTE.read_text("utf-8").split(" : ")[1].split()[0]
    assert note not in auth.ACCOUNTS.read_text("utf-8")


@pytest.mark.parametrize("name,data", [
    ("x.pdf", b"MZ\x90\x00programme"), ("x.jpg", b"<html><script>alert(1)</script>"),
    ("x.svg", b"<svg><script>alert(1)</script></svg>")])
def test_fichier_dangereux(api, name, data):  # noqa: F811
    assert depot(api, [(name, data)]).status_code == 422


def test_photo_reutilisee(api):  # noqa: F811
    photo = PHOTO + b"<!-- photo de ce client -->"
    files = [("d.txt", DEVIS), ("damage-left-side.svg", photo)]
    first = depot(api, files).json()["claim_id"]
    second = depot(api, files).json()["claim_id"]
    get = lambda i: api.get(f"/claims/{i}/decision").json()  # noqa: E731
    assert get(first)["route"] == "automatic" and get(second)["route"] == "fraud_review"
    api.post(f"/claims/{first}/documents", files=[("files", ("p.svg", photo))])
