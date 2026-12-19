"""Draft simple rows from a printed two-column ledger. Never commit from OCR."""
import re
from app.knowledge.catalogue import resolve,clean
from app.understanding.ocr import read_ocr

def drafts(text):
    rows=[]
    for line in text.splitlines():
        if not line.strip(): continue
        m=re.fullmatch(r"(.+?)[\s,|]+(\d{1,6})",clean(line))
        code=resolve(m[1]) if m else None
        rows.append({"read":line[:100],"code":code or "","qty":int(m[2]) if code else 0,
                     "review":"check quantity" if code else "transcribe manually"})
    return rows

def read_ledger(path):
    return drafts(read_ocr(path,6))
