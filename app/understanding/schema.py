"""Validated extraction contract. The caller must still obtain user confirmation."""
from dataclasses import dataclass
from app.knowledge.catalogue import CATALOGUE,resolve

@dataclass(frozen=True)
class Reading:
    method: str
    candidates: tuple
    category: str="unknown"
    readability: str="uncertain"
    hint: str=""

    @classmethod
    def from_model(cls,obj):
        code=resolve(obj["visible_code"]) if obj["code_status"]=="clear" else None
        return cls("Gemini",(code,) if code else (),obj["category"],obj["code_status"])

def inspect(path,voice=False,cloud=False):
    if cloud:
        from app.understanding.vision import analyze_photo
        return Reading.from_model(analyze_photo(path,voice))
    hint=""
    if voice:
        from app.understanding.speech import transcribe
        from app.knowledge.catalogue import scan
        codes=scan(transcribe(path))
        method="Whisper"
    else:
        from app.understanding.ocr import extract
        codes,hint=extract(path,CATALOGUE)
        method="Tesseract"
    return Reading(method,tuple(codes),CATALOGUE[codes[0]]["category"] if len(codes)==1 else "unknown",
                   "candidate" if codes else "unreadable",hint)
