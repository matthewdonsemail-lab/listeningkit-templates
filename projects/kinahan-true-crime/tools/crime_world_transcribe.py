"""Word-timed transcripts of the Crime World (Nicola Tallant) videos for the red bust intro voiceover (matt, 2026-12-02).

    python tools/crime_world_transcribe.py [id ...]      (no ids = every media/redBust/crimeWorld/*.m4a without a .words.json)

faster-whisper small.en (already in the Hugging Face cache), CPU int8, audio decoded by ffmpeg. Writes media/redBust/crimeWorld/<id>.words.json
(segments with word timings) and <id>.txt (one line per segment, start time first).
"""
import json, subprocess, sys
import numpy as np
from pathlib import Path
from faster_whisper import WhisperModel

HERE = Path(__file__).resolve().parent.parent
DIR = HERE / "media" / "redBust" / "crimeWorld"


def audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)

if __name__ == "__main__":
    ids = sys.argv[1:] or sorted(p.stem for p in DIR.glob("*.m4a") if not (DIR / f"{p.stem}.words.json").exists())
    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    for i in ids:
        segs, _ = model.transcribe(audio(DIR / f"{i}.m4a"), word_timestamps=True, vad_filter=True)
        out = []
        with open(DIR / f"{i}.txt", "w", encoding="utf-8") as txt:
            for s in segs:
                out.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                            "words": [{"start": w.start, "end": w.end, "word": w.word} for w in s.words]})
                txt.write(f"{s.start:8.2f} {s.text.strip()}\n")
                txt.flush()
        json.dump(out, open(DIR / f"{i}.words.json", "w", encoding="utf-8"))
        print(f"{i}: {len(out)} segments", flush=True)
