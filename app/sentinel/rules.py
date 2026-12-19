from statistics import mean,pstdev

def evaluate(history,current):
    """30 baseline windows, then three consecutive deviations."""
    if len(history)<32:
        return {"alert":False,"warming":32-len(history)}
    baseline=history[:30]
    center=mean(baseline)
    spread=max(pstdev(baseline),abs(center)*0.05,0.001)
    last=history[-2:]+[current]
    return {"alert":all((x-center)/spread>=3 for x in last),
            "warming":0,"baseline":center,"z":round((current-center)/spread,3)}
