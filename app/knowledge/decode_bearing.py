"""Decode only the marking, with no load, bore or compatibility claims."""
import re
def decode(code):
    m=re.fullmatch(r"(6[023])(\d{2})-(2RS|ZZ)",code)
    if not m:
        return None
    return dict(series=m[1],bore_code=m[2],suffix=m[3],base=m[1]+m[2])
