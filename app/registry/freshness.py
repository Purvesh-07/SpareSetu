import math
def freshness(updated, now):
    """Illustrative seven-day decay. Import age is not proof of availability."""
    return math.exp(-max(0,now-updated)/604800)
