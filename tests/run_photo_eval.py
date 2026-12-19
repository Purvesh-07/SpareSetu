"""Evaluate labels locally. UNKNOWN denotes a deliberate rejection case."""
import csv
from app.config import ROOT
from app.understanding.schema import inspect
from app.knowledge.catalogue import resolve

def evaluate(folder):
    total=known=one=three=negative=reject=uncertain=errors=0
    with (folder/"truth.csv").open(encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            label=row["expected"].strip()
            expected=resolve(label)
            if not expected and label!="UNKNOWN": raise ValueError("Unknown ground truth code")
            total+=1
            path=(folder/row["filename"]).resolve()
            if folder.resolve() not in path.parents: raise ValueError("Invalid test path")
            if expected: known+=1
            else: negative+=1
            try: found=inspect(path).candidates
            except Exception as exc:
                print(row["filename"],type(exc).__name__)
                errors+=1
                continue
            if expected:
                one+=expected in found[:1]
                three+=expected in found[:3]
            elif not found: reject+=1
            uncertain+=len(found)!=1
            print(row["filename"],label,found)
    if not total: raise ValueError("No labelled photographs")
    print(f"N={total} | top-1 {one}/{known} | top-3 {three}/{known} | correct rejection {reject}/{negative} | zero or multiple hits {uncertain} | errors {errors}")
    return one==known and reject==negative and not errors

if __name__=="__main__":
    import sys
    from pathlib import Path
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"data/test_photos"
    raise SystemExit(0 if evaluate(folder) else 1)
