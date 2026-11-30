"""Membuat peta dasar offline Sumatera Barat (gaya mirip Google Maps) untuk mode peta offline.
Daratan/laut dari paket global-land-mask (resolusi ~1 km); jalan utama dan danau digambar perkiraan.
Jalankan sekali:  python tools/make_basemap.py  -> assets/basemap_sumbar.png
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from global_land_mask import globe

ROOT = Path(__file__).resolve().parents[1]
LON0, LON1, LAT0, LAT1 = 99.80, 100.80, -1.12, 0.02     # batas peta
W = 1400
H = int(W * (LAT1 - LAT0) / (LON1 - LON0))
S = 2                                                     # supersampling


def xy(lat, lon, s=S):
    return ((lon - LON0) / (LON1 - LON0) * W * s, (LAT1 - lat) / (LAT1 - LAT0) * H * s)


# --- daratan & laut
gw, gh = 900, int(900 * H / W)
lat = np.linspace(LAT1, LAT0, gh); lon = np.linspace(LON0, LON1, gw)
LA, LO = np.meshgrid(lat, lon, indexing="ij")
land = globe.is_land(LA, LO).astype(np.uint8) * 255
mask = Image.fromarray(land).resize((W * S, H * S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(34))
mask = mask.point(lambda v: 255 if v > 128 else 0)
img = Image.new("RGB", (W * S, H * S), "#AADAFF")
img.paste(Image.new("RGB", img.size, "#F3F1EC"), mask=mask)
d = ImageDraw.Draw(img)

# danau Maninjau & Singkarak (perkiraan)
for (la0, lo0, la1, lo1) in [(-0.40, 100.155, -0.25, 100.245), (-0.71, 100.53, -0.53, 100.63)]:
    a, b = xy(la0, lo0), xy(la1, lo1)
    d.ellipse([a[0], b[1], b[0], a[1]], fill="#AADAFF")
# kawasan hijau (Bukit Barisan, perkiraan)
for (la, lo, r) in [(-0.38, 100.48, 70), (-0.85, 100.55, 90), (-0.15, 100.30, 60), (-0.60, 100.42, 55)]:
    cx, cy = xy(la, lo); rr = r * S
    d.ellipse([cx - rr, cy - rr * .8, cx + rr, cy + rr * .8], fill="#DDEFD8")
mask2 = mask.filter(ImageFilter.MinFilter(3))
sea = Image.new("RGB", img.size, "#AADAFF"); img.paste(sea, mask=Image.eval(mask2, lambda v: 255 - v))
d = ImageDraw.Draw(img)

# jalan utama (perkiraan)
roads = {
    "lintas": [(-1.05, 100.38), (-0.95, 100.36), (-0.88, 100.35), (-0.80, 100.30), (-0.675, 100.295), (-0.57, 100.30),
               (-0.53, 100.33), (-0.49, 100.35), (-0.46, 100.41), (-0.40, 100.40), (-0.305, 100.37), (-0.20, 100.33), (-0.05, 100.30)],
    "pariaman": [(-0.675, 100.295), (-0.645, 100.20), (-0.626, 100.12)],
    "pantai": [(-0.88, 100.35), (-0.80, 100.27), (-0.72, 100.19), (-0.626, 100.12), (-0.52, 100.06), (-0.40, 100.00)],
    "maninjau": [(-0.305, 100.37), (-0.30, 100.28), (-0.32, 100.25)],
    "solok": [(-0.95, 100.36), (-0.92, 100.45), (-0.82, 100.55), (-0.79, 100.65)],
    "batusangkar": [(-0.46, 100.41), (-0.47, 100.50), (-0.46, 100.60)],
}
for name, pts in roads.items():
    p = [xy(a, b) for a, b in pts]
    main = name == "lintas"
    d.line(p, fill="#E3B341" if main else "#CFCFCF", width=(11 if main else 8) * S // 2 * 2, joint="curve")
    d.line(p, fill="#FDE293" if main else "#FFFFFF", width=(7 if main else 5) * S // 2 * 2, joint="curve")

# label
try:
    f_city = ImageFont.truetype("DejaVuSans-Bold.ttf", 30 * S)
    f_town = ImageFont.truetype("DejaVuSans.ttf", 22 * S)
    f_sea = ImageFont.truetype("DejaVuSans-Oblique.ttf", 30 * S)
except OSError:
    f_city = f_town = f_sea = ImageFont.load_default()


def label(text, lat, lon, font, fill, dx=10, dy=-8, halo="#FFFFFF"):
    x, y = xy(lat, lon)
    d.text((x + dx * S, y + dy * S), text, font=font, fill=fill, stroke_width=3 * S // 2, stroke_fill=halo)


for t, la, lo in [("Padang Panjang", -0.46, 100.41), ("Lubuk Alung", -0.675, 100.295), ("Solok", -0.79, 100.65),
                  ("Batusangkar", -0.46, 100.60)]:
    x, y = xy(la, lo); d.ellipse([x - 4 * S, y - 4 * S, x + 4 * S, y + 4 * S], fill="#9AA0A6")
    label(t, la, lo, f_town, "#5F6368")
label("Danau\nManinjau", -0.33, 100.20, f_town, "#1A73E8", dx=-45, dy=-10, halo="#AADAFF")
label("Danau\nSingkarak", -0.62, 100.58, f_town, "#1A73E8", dx=-50, dy=-10, halo="#AADAFF")
label("Samudra Hindia", -0.95, 99.88, f_sea, "#5B8DB8", dx=0, dy=0, halo="#AADAFF")
for t, la, lo, dx, dy in [("Padang", -0.95, 100.36, 28, -18), ("Pariaman", -0.626, 100.12, 40, -4), ("Bukittinggi", -0.305, 100.37, 28, -18)]:
    label(t, la, lo, f_city, "#202124", dx=dx, dy=dy)
img = img.resize((W, H), Image.LANCZOS)
d = ImageDraw.Draw(img)
d.text((10, H - 26), "Peta ilustrasi offline · garis pantai: global-land-mask · jalan & danau perkiraan", fill="#7A8794",
       font=ImageFont.truetype("DejaVuSans.ttf", 16))
out = ROOT / "assets" / "basemap_sumbar.png"
img.save(out, optimize=True)
json.dump({"lon0": LON0, "lon1": LON1, "lat0": LAT0, "lat1": LAT1}, open(ROOT / "assets" / "basemap_sumbar.json", "w"))
print("saved", out, img.size)
