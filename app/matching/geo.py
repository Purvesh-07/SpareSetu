from math import radians, sin, cos, asin, sqrt

def point(lat,lon):
    lat,lon=float(lat),float(lon)
    if not (-90<=lat<=90 and -180<=lon<=180):
        raise ValueError("Invalid latitude or longitude")
    return lat,lon

def distance(a,b):
    u,v=map(radians,point(*a))
    x,y=map(radians,point(*b))
    h=sin((x-u)/2)**2 + cos(u)*cos(x)*sin((y-v)/2)**2
    return 12742*asin(sqrt(min(1,h)))

def maps(lat,lon):
    a,b=point(lat,lon)
    return f"https://www.google.com/maps/search/?api=1&query={a:.6f},{b:.6f}"
