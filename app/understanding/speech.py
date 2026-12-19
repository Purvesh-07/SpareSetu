"""Optional local speech. A local path avoids downloading model weights at run time."""
from functools import lru_cache
from app.config import env

@lru_cache(maxsize=1)
def model():
    from faster_whisper import WhisperModel
    name=env("WHISPER_MODEL")
    if not name: raise ValueError("Local speech is disabled")
    return WhisperModel(name,device="cpu",compute_type="int8")

def transcribe(path):
    pieces,_=model().transcribe(str(path),beam_size=3,vad_filter=True)
    return " ".join(x.text.strip() for x in pieces)
