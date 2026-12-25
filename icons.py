"""Raster display and maskable icons consistent with the Android vector."""
from io import BytesIO
from functools import lru_cache
from PIL import Image, ImageDraw

@lru_cache(maxsize=2)
def png(size):
    img = Image.new("RGB", (1080,1080), "#0b392b")
    draw = ImageDraw.Draw(img)
    draw.ellipse((420,270,660,510), fill="#ffc84b")
    for a,b,c,d in [
        ((24,37),(45,38),(53,62),(30,61)),
        ((84,32),(82,53),(56,60),(61,37)),
        ((29,65),(56,72),(80,54),(58,90))]:
        points=[]
        for start,via,end in [(a,b,c),(c,d,a)]:
            for i in range(60):
                t=i/60
                points.append(tuple(10*((1-t)**2*start[k]+2*t*(1-t)*via[k]+t*t*end[k]) for k in range(2)))
        draw.polygon(points,fill="#fff7de")
    draw.polygon([(390,750),(520,770),(630,730),(720,670),(550,850)],fill="#b8dc83")
    out=BytesIO()
    img.resize((size,size), Image.Resampling.LANCZOS).save(out, format="PNG")
    return out.getvalue()
