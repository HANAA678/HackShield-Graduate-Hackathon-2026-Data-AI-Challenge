# À coller dans une NOUVELLE cellule du même notebook Colab. Mesure Whisper sur 50 voix françaises publiques (10 min environ).
import json, math, re, subprocess, sys, time, unicodedata
from pathlib import Path
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper", "datasets"], check=True)
from datasets import Audio, load_dataset
from faster_whisper import WhisperModel

D = Path("/content/voix"); D.mkdir(exist_ok=True); clips, SOURCE = [], None
for name, cfg, split, key, label in (
        ("google/fleurs", "fr_fr", "test", "raw_transcription", "FLEURS, français (CC BY 4.0)"),
        ("facebook/multilingual_librispeech", "french", "test", "transcript", "Multilingual LibriSpeech, français (CC BY 4.0)"),
        ("facebook/voxpopuli", "fr", "test", "raw_text", "VoxPopuli, français (CC0)"),
        ("PolyAI/minds14", "fr-FR", "train", "transcription", "MInDS-14, français (CC BY 4.0)")):
    for rev in (None, "refs/convert/parquet"):
        try:
            clips = []
            ds = load_dataset(name, cfg, split=split, streaming=True, revision=rev).cast_column("audio", Audio(decode=False))
            for x in ds:
                data, ref = x["audio"].get("bytes"), (x.get(key) or x.get("transcription") or "").strip()
                if data and len(ref.split()) >= 3:
                    f = D / f"{len(clips)}.audio"; f.write_bytes(data); clips.append((f, ref))
                if len(clips) >= 50: break
            assert len(clips) >= 20, f"seulement {len(clips)} voix"
            SOURCE = label; break
        except Exception as e:
            print("Source refusée :", name, "|", repr(e)[:200])
    if SOURCE: break
assert SOURCE, "Aucune source de voix accessible : envoyez une capture de ces lignes"
print("Source :", SOURCE, "|", len(clips), "voix")

def words(t):
    t = unicodedata.normalize("NFD", t.lower().replace("’", "'"))
    return re.findall(r"[a-z0-9]+", "".join(c for c in t if unicodedata.category(c) != "Mn"))

def errors(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1): new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]

model = WhisperModel("small", device="cpu", compute_type="int8"); total = bad = failed = 0; times = []
for n, (f, ref) in enumerate(clips, 1):
    t = time.time()
    try:
        heard = " ".join(s.text for s in model.transcribe(str(f), language="fr", vad_filter=True)[0])
    except Exception as e:
        heard, failed = "", failed + 1; print("illisible :", repr(e)[:120])
    times.append(time.time() - t); a = words(ref); total += len(a); bad += errors(a, words(heard))
    if n % 10 == 0: print(n, "/", len(clips), "WER", round(bad / total, 3))
out = {"enregistrements": len(clips), "mots": total, "wer_global": round(bad / total, 3), "illisibles": failed,
       "secondes_moyennes": round(sum(times) / len(times), 1), "modele": "faster-whisper small", "source": SOURCE}
Path("/content/audio.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print("\n===== RÉSULTAT ====="); print(json.dumps(out, indent=2, ensure_ascii=False))
try:
    from google.colab import files; files.download("/content/audio.json")
except ImportError: pass
