"""Agent audio (facultatif) : transcrit le message, puis repère la date et le type de sinistre."""
from .. import config, reading, speech
from ..errors import ExtractionFailed
from ..evidence import sha256_file
from ..ingest import AUDIO, files_of
from ..models import Evidence


def run(claim):
    files = files_of(claim, AUDIO)
    if not files:
        return []
    if not speech.ready():
        raise ExtractionFailed("Transcription non installée : audio non analysé")
    text, sure = speech.transcribe(files[0])
    return [Evidence(evidence_id="ev-audio-statement", source_type="audio",
                     source_ref=files[0].name, confidence=sure, claim=f"Message vocal : « {text} »",
                     attributes={"text": text,
                                 "zones": reading.zones(text),
                                 "dates": reading.dates(text, claim["incident_date"][:4]),
                                 "incident_type": reading.incident_kind(text)},
                     trace={"method": "Transcription Whisper, puis règles de lecture",
                            "document": files[0].name, "sha256": sha256_file(files[0]),
                            "model_version": "faster-whisper " + config.get("WHISPER_MODEL", "small"),
                            "excerpt": text})]
