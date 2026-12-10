"""Qualité de la transcription : python -m tools.eval_audio

Placez dans data/audio-test/ des paires voix1.mp3 + voix1.txt (le texte exact lu à voix haute).
Enregistrez un texte fictif. Ce dossier ne va pas sur Git : une voix est une donnée personnelle."""
import json
import sys
import time
from backend import reading, speech
from backend.errors import AgentError
from backend.ingest import AUDIO, ROOT


def wer(reference, heard):
    """Word Error Rate : mots ajoutés, oubliés ou changés, divisés par les mots de référence."""
    a, b = (__import__("re").findall(r"[a-z0-9]+", reading.plain(t)) for t in (reference, heard))
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1] / max(1, len(a))


def main():
    folder, rows = ROOT / "data/audio-test", []
    for f in sorted(folder.glob("*")) if folder.exists() else []:
        ref = f.with_suffix(".txt")
        if f.suffix.lower() in AUDIO and ref.exists():
            t = time.perf_counter()
            try:
                text, _ = speech.transcribe(f)
            except AgentError:
                text = ""                   # inaudible : tous les mots comptent comme ratés
            rows.append({"fichier": f.name, "mots": len(ref.read_text("utf-8").split()), "wer": round(wer(ref.read_text("utf-8"), text), 3),
                         "secondes": round(time.perf_counter() - t, 1), "entendu": text})
            print(rows[-1], flush=True)
    if not rows:
        raise SystemExit("Aucune paire trouvée dans data/audio-test/ (voix1.mp3 et voix1.txt).")
    words = sum(r["mots"] for r in rows)
    out = {"enregistrements": len(rows), "mots": words,
           "wer_global": round(sum(r["wer"] * r["mots"] for r in rows) / words, 3),
           "secondes_moyennes": round(sum(r["secondes"] for r in rows) / len(rows), 1),
           "modele": "faster-whisper " + speech.config.get("WHISPER_MODEL", "small"),
           "source": sys.argv[1] if len(sys.argv) > 1 else "enregistrements de l'équipe"}
    (ROOT / "results/audio.json").write_text(json.dumps(out, indent=2), "utf-8")
    print(out)


if __name__ == "__main__":
    main()
