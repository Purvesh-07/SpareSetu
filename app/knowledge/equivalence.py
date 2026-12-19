from app.knowledge.catalogue import CATALOGUE, resolve
from app.knowledge.decode_bearing import decode

def compare(wanted, available):
    a,b=resolve(wanted),resolve(available)
    if not a or not b:
        return None
    if a==b:
        return "exact","Same catalogue code after formatting normalization"
    x,y=decode(a),decode(b)
    if x and y and x["base"]==y["base"]:
        return "conditional",f"Same base {x['base']}, different suffix {x['suffix']} vs {y['suffix']}. Verify protection, clearance and duty against manufacturer data. Lead only."
    # Belt lengths and cross sections are never inferred from close numbers.
    return None

def alternatives(code):
    return [{"code":p,"reason":rel[1]} for p in CATALOGUE
            if (rel:=compare(code,p)) and rel[0]=="conditional"]
