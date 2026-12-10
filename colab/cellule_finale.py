# À coller dans un NOUVEAU notebook Colab (colab.new), puis Exécuter. Environ 20 minutes, sans GPU.
# Mesure : 1. la recherche de clauses  2. la vision sur de vraies voitures intactes  3. la transcription vocale
# Quand un bouton apparaît, choisissez VeriClaim_V26.zip. À la fin : derniers_resultats.zip
import json, shutil, subprocess, sys, tarfile, urllib.request, zipfile
from pathlib import Path

BASE = Path("/content")
found = sorted(BASE.glob("VeriClaim_V2*.zip"))
if not found:
    from google.colab import files
    print("Choisissez VeriClaim_V26.zip")
    files.upload()
    found = sorted(BASE.glob("VeriClaim_V2*.zip"))
assert found, "Il faut le fichier VeriClaim_V26.zip"
shutil.rmtree(BASE / "p", ignore_errors=True); zipfile.ZipFile(found[-1]).extractall(BASE / "p"); P = BASE / "p/vericlaim"
ETAT = {}

def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=P, text=True, capture_output=True)
    print(r.stdout[-1500:])
    if r.returncode: raise RuntimeError((r.stderr or r.stdout)[-400:])

def step(name, work):
    print("\n=====", name)
    try:
        work(); ETAT[name] = "OK"
    except BaseException as e:
        ETAT[name] = "ÉCHEC : " + str(e)[-300:]
    print(name, ETAT[name])

print("Installation, environ 3 minutes...")
run("-m", "pip", "install", "-q", "-r", "requirements.txt", "ultralytics", "faster-whisper", "sentence-transformers", "kagglehub", "pypdfium2")

def clauses():
    (P / "results/rag.json").unlink(missing_ok=True)
    run("-m", "evaluation.rag_eval")
    assert "minilm+mots" in json.loads((P / "results/rag.json").read_text("utf-8"))["test"], "modèles non téléchargés"

def intactes():
    (P / "results/vision_intactes.json").unlink(missing_ok=True)
    import kagglehub
    root = Path(kagglehub.dataset_download("anujms/car-damage-detection"))
    pick = lambda part, kind: next(d for d in sorted(root.rglob(kind)) if d.is_dir() and d.parent.name == part)
    run("-m", "tools.calibrer_intactes", pick("training", "01-whole"), pick("training", "00-damage"),
        pick("validation", "01-whole"), pick("validation", "00-damage"))

def voix(wanted=60):
    (P / "results/audio.json").unlink(missing_ok=True)
    url = "https://huggingface.co/datasets/google/fleurs/resolve/{}/data/fr_fr/"
    last = None
    for rev in ("main", "4683b04af03d2d9549064c7d72060a9a94bb6046"):
        try:
            lines = urllib.request.urlopen(url.format(rev) + "test.tsv", timeout=60).read().decode("utf-8").splitlines()
            text = {c[1]: c[2] for c in (x.split("\t") for x in lines) if len(c) > 2}
            out = P / "data/audio-test"; out.mkdir(parents=True, exist_ok=True); n = 0
            with tarfile.open(fileobj=urllib.request.urlopen(url.format(rev) + "audio/test.tar.gz", timeout=120), mode="r|gz") as t:
                for m in t:
                    name = Path(m.name).name
                    if m.isfile() and name in text:
                        (out / name).write_bytes(t.extractfile(m).read()); (out / name).with_suffix(".txt").write_text(text[name], encoding="utf-8"); n += 1
                        if n >= wanted: break
            assert n, "aucun enregistrement"
            break
        except Exception as e: last = e
    else: raise RuntimeError(last)
    run("-m", "tools.eval_audio", "FLEURS, français, voix publiques (CC BY 4.0)")

step("Recherche de clauses", clauses); step("Voitures intactes", intactes); step("Transcription vocale", voix)
Z = BASE / "derniers_resultats.zip"
with zipfile.ZipFile(Z, "w") as z:
    for name, key in (("results/rag.json", "Recherche de clauses"), ("results/vision_intactes.json", "Voitures intactes"),
                      ("models/vision_calibration.json", "Voitures intactes"), ("results/audio.json", "Transcription vocale")):
        if ETAT[key] == "OK": z.write(P / name, name)
print("\n========== BILAN =========="); [print(k, ":", v) for k, v in ETAT.items()]
try:
    from google.colab import files; files.download(str(Z))
except ImportError: pass
