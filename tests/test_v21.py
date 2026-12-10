import json
from pathlib import Path
from backend import auth, rag, semantic, vision
from backend.agents import image, contract
from backend import ingest
from tests.test_api import api, depot, PHOTO
from tests.test_auth import secure


def test_calibration(tmp_path):
    f = tmp_path/'cal.json'
    for value in ({'sure': .9, 'calibration_valid': False}, {'sure': '0.9', 'calibration_valid': True}, {'sure': 2, 'calibration_valid': True}):
        f.write_text(json.dumps(value))
        assert vision.calibration(f)['validated'] is False
    f.write_text('{bad')
    assert vision.calibration(f)['validated'] is False
    f.write_text(json.dumps({'sure': .65, 'calibration_valid': True}))
    assert vision.calibration(f)['sure'] == .65


def test_photo_non_detection(tmp_path, monkeypatch):
    f = tmp_path/'p.jpg'; f.write_bytes(b'photo fictive')
    monkeypatch.setattr(vision, 'ready', lambda: True)
    monkeypatch.setattr(vision, 'detect', lambda _: [])
    e = image.photo(f, 1)
    assert e.evidence_id.endswith('not-detected') and e.attributes['severity'] == 'uncertain'


def test_photo_non_calibree(tmp_path, monkeypatch):
    f = tmp_path/'p.jpg'; f.write_bytes(b'photo fictive')
    monkeypatch.setattr(vision, 'ready', lambda: True)
    monkeypatch.setattr(vision, 'detect', lambda _: [{'name':'bosse','conf':.99,'box':[0,0,1,1]}])
    monkeypatch.setattr(vision, 'calibration', lambda: {'sure':.5,'validated':False})
    assert image.photo(f, 1).attributes['severity'] == 'uncertain'


def test_rag_trace(monkeypatch):
    c, p = ingest.load_official()[0]
    monkeypatch.setattr(semantic,'ready',lambda name=None: True)
    monkeypatch.setattr(semantic,'choice',lambda:'e5')
    monkeypatch.setattr(semantic,'scores',lambda q,d,name=None:[.5]*len(d))
    ev = contract.run(c,p)
    assert any(e.trace.get('retrieval_mode') == 'e5+mots' for e in ev)
    assert all('retrieval_score' in e.trace for e in ev if e.evidence_id.startswith('ev-clause-'))


def test_empty_rag():
    assert rag.search('test', []) == []


def test_svg_upload_disabled(api, monkeypatch):
    monkeypatch.setenv('VERICLAIM_DEMO_SVG','0')
    assert depot(api,[('p.svg',PHOTO)]).status_code == 422


def test_policy_ownership(secure):
    c = secure('client1')
    assert depot(c,policy_id='POL-SYN-AUTO-004').status_code == 403


def test_no_path_traversal(tmp_path):
    from tools.import_colab import import_archive
    import zipfile, pytest
    f = tmp_path/'evil.zip'
    with zipfile.ZipFile(f,'w') as z:
        z.writestr('../escape.txt','x')
    with pytest.raises(ValueError):
        import_archive(f)
