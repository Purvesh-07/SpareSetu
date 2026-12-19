"""local OCR and conservative, catalogue-backed part identification."""

import os
import re
from pathlib import Path
import shutil
import subprocess


def find_tesseract():
    configured = os.environ.get("TESSERACT_CMD")
    if configured:
        found = shutil.which(configured)
        if found:
            return found
        if Path(configured).is_file():
            return configured
        raise RuntimeError("TESSERACT_CMD does not point to Tesseract.")
    found = shutil.which("tesseract")
    if found:
        return found
    for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if root:
            candidate = Path(root) / "Tesseract-OCR" / "tesseract.exe"
            if candidate.is_file():
                return str(candidate)
    raise RuntimeError("Tesseract is not installed or is not on PATH.")


def match_catalogue(text, part_numbers):
    from app.knowledge.catalogue import scan
    known=set(part_numbers)
    return [code for code in scan(text) if code in known]


def read_ocr(image_path, psm):
    process = subprocess.run(
        [find_tesseract(), str(image_path), "stdout", "-l", "eng", "--psm", str(psm)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25,
        check=True,
    )
    return process.stdout


def identify_photo(image_path, part_numbers):
    return extract(image_path,part_numbers)[0]


def extract(image_path, part_numbers):
    """Run sparse-text OCR; try a second layout only when no code was found."""
    parts = tuple(part_numbers)
    hint=""
    for psm in (11,6,7):
        text=read_ocr(image_path,psm)
        if re.search(r"(?<!\w)6[023]\d{2}[ -]*(?:22|Z2|2Z)(?!\w)",text.upper()):
            hint="Check whether the last two marks are letters Z or digits 2. Type the full code."
        matches=match_catalogue(text,parts)
        if matches:
            return matches,""
    return [],hint
