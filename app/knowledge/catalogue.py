"""Exact lookup for decisions. Similarity is only an aid to manual searches."""
import csv, difflib, re
from app.config import ROOT

with (ROOT/"data/seed_catalogue.csv").open(encoding="utf-8-sig",newline="") as f:
    CATALOGUE={p["code"]:p for p in csv.DictReader(f)}

def clean(text):
    return text.upper().translate(str.maketrans("‑–—−","----")).strip()

def key(text):
    return re.sub(r"[ \t-]","",clean(text))

INDEX={key(c):c for c in CATALOGUE}
if len(INDEX)!=len(CATALOGUE):
    raise RuntimeError("Ambiguous catalogue. Correct the aliases before continuing.")

def resolve(text):
    return INDEX.get(key(text))

def scan(text):
    """Read separated markings and reject longer variants instead of stripping suffixes."""
    matches=[]
    for line in clean(text).splitlines():
        for code in CATALOGUE:
            body=r"[ \t-]*".join(map(re.escape,code.split("-")))
            if re.search(r"(?<![A-Z0-9./_-])"+body+r"(?![A-Z0-9./_-]|\s+(?:C\d|2RS|ZZ|P\d)\b)",line):
                if code not in matches:
                    matches.append(code)
    return matches

def search(text):
    k=key(text)
    exact=resolve(text)
    options=[c for c,p in CATALOGUE.items() if k in key(c) or k in key(p["category"])]
    if not options:
        options=[INDEX[v] for v in difflib.get_close_matches(k,list(INDEX),n=5,cutoff=.66)]
    return [dict(CATALOGUE[c],exact=(c==exact)) for c in options[:20]]
