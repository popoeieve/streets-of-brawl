"""Noche de lluvia y neones sobre la calle de make_background.py. Uso: python tools/make_rain_night.py [carpeta]
Genera cuatro capas de 1280x224 (o del suelo) que junta scripts/background.gd:
  calle_lluvia.png          calle en penumbra, con farolas y ventanas
  calle_lluvia_neon.png     luz de los neones (se suma y parpadea)
  calle_lluvia_reflejo.png  lo que refleja el suelo mojado, y = 118..223 (se suma con ondas)
  calle_lluvia_agua.png     cuanto refleja cada pixel del suelo (charcos en blanco)"""
import math, os, random, runpy, sys, tempfile, types
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'assets/backgrounds'
W, H, SY, CY = 1280, 224, 118, 138
LAMPS = [90, 330, 580, 820, 1020, 1240]          # misma lista que scripts/background.gd
rnd = random.Random(77); nrs = np.random.RandomState(77)

# ---------- calle de dia: se captura justo antes de la pasada nocturna antigua ----------
got = {}
fake = types.ModuleType('night_pass')
def _grab(img, w, h, sy, cy, sky, glass, *a):
    got.update(img=img.copy(), sky=sky, glass=glass); return img
fake.apply = _grab
sys.modules['night_pass'] = fake
argv = sys.argv; sys.argv = ['make_background.py', os.path.join(tempfile.mkdtemp(), 'x.png')]
runpy.run_path(os.path.join(HERE, 'make_background.py'), run_name='__main__'); sys.argv = argv
day = got['img'].convert('RGB'); d = ImageDraw.Draw(day)
arr = np.array(day); sky = np.zeros((H, W), bool)
for c in list(got['sky']) + [(0xa6, 0xbe, 0xd2), (0x93, 0xac, 0xc4)]: sky |= (arr == np.array(c)).all(axis=2)
sky[SY:] = False
decay, trastos = None, None                       # --abandonada: fachadas en ruinas (tools/street_decay.py); lo usa make_wet_stage.py
if '--abandonada' in sys.argv:
    sys.path.insert(0, HERE); import street_decay
    decay, trastos = street_decay.apply(day, sky); d = ImageDraw.Draw(day); nueva = np.array(day)
    sky &= (nueva == arr).all(2); arr = nueva      # antenas y hierbajos dejan de ser cielo
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

# ---------- letras de neon ----------
F = {'A': '01110 10001 10001 11111 10001 10001 10001', 'B': '11110 10001 10001 11110 10001 10001 11110',
     'C': '01111 10000 10000 10000 10000 10000 01111', 'E': '11111 10000 10000 11110 10000 10000 11111',
     'F': '11111 10000 10000 11110 10000 10000 10000', 'H': '10001 10001 10001 11111 10001 10001 10001',
     'J': '00111 00010 00010 00010 00010 10010 01100', 'L': '10000 10000 10000 10000 10000 10000 11111',
     'M': '10001 11011 10101 10101 10001 10001 10001', 'N': '10001 11001 10101 10011 10001 10001 10001',
     'O': '01110 10001 10001 10001 10001 10001 01110', 'P': '11110 10001 10001 11110 10000 10000 10000',
     'R': '11110 10001 10001 11110 10100 10010 10001', 'S': '01111 10000 10000 01110 00001 00001 11110',
     'T': '11111 00100 00100 00100 00100 00100 00100', 'U': '10001 10001 10001 10001 10001 10001 01110',
     'V': '10001 10001 10001 10001 01010 01010 00100', '_': '00000 00000 00000 00000 00000 00000 11111', ' ': '00000 ' * 7}
neon = np.zeros((H, W, 3), np.float32)            # tubos encendidos
RED, PINK, CYAN = (1, .16, .22), (1, .22, .62), (.15, .9, 1)
GREEN, AMBER, VIOLET = (.2, 1, .45), (1, .62, .18), (.55, .35, 1)
TUBE = (0x3a, 0x26, 0x3c)
def dot(x, y, col):
    if 0 <= x < W and 0 <= y < H: neon[y, x] = col; day.putpixel((x, y), TUBE)
def write(s, x, y, col, step=7, vertical=False):
    for i, ch in enumerate(s):
        for r, row in enumerate(F[ch].split()):
            for c, v in enumerate(row):
                if v == '1': dot(x + (0 if vertical else i * step) + c, y + r + (i * 9 if vertical else 0), col)
def frame(x0, y0, x1, y1, col):
    for x in range(x0 + 1, x1): dot(x, y0, col); dot(x, y1, col)
    for y in range(y0 + 1, y1): dot(x0, y, col); dot(x1, y, col)
def panel(x0, y0, x1, y1, c=(0x1c, 0x12, 0x26)):
    d.rectangle([x0, y0, x1, y1], fill=c); sky[y0:y1 + 1, x0:x1 + 1] = False
def hanging(s, x, y, col, rim):
    h = 9 * len(s) + 3
    d.line([x + 4, y - 3, x + 4, y], fill=(0x10, 0x0e, 0x18))
    panel(x, y, x + 10, y + h); frame(x, y, x + 10, y + h, rim); write(s, x + 3, y + 3, col, vertical=True)

hanging('HOSTAL', 121, 36, CYAN, VIOLET)
for (x, y) in [(x, y) for y in range(-6, 7) for x in range(-6, 7)]:      # cruz de farmacia
    inside = (abs(x) <= 2 and abs(y) <= 6) or (abs(y) <= 2 and abs(x) <= 6)
    if inside:
        day.putpixel((207 + x, 55 + y), (0x10, 0x20, 0x1c)); sky[55 + y, 207 + x] = False
        n = [(abs(x + a) <= 2 and abs(y + b) <= 6) or (abs(y + b) <= 2 and abs(x + a) <= 6) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if not all(n) or (x == 0 and abs(y) < 4) or (y == 0 and abs(x) < 4): dot(207 + x, 55 + y, GREEN)
hanging('BAR', 396, 42, CYAN, PINK)
panel(508, 61, 632, 77, (0x26, 0x12, 0x1c)); frame(508, 61, 632, 77, AMBER); write('CASA EL CATETO', 515, 66, RED, 8)
panel(656, 63, 701, 80, (0x0e, 0x1c, 0x2c)); write('APP_', 662, 68, CYAN, 9)
panel(1170, 62, 1258, 83, (0x30, 0x0c, 0x18)); frame(1170, 62, 1258, 83, PINK); write('LA CUEVA ROJA', 1176, 69, RED, 6)
panel(1165, 46, 1183, 64, (0x24, 0x0c, 0x1a))                             # dado de rol
for a in range(120):
    dot(round(1174 + 9 * math.cos(a * math.pi / 60)), round(54 + 8 * math.sin(a * math.pi / 60)), PINK)
for t in np.linspace(0, 1, 12):
    for (ax, ay), (bx, by) in (((1174, 49), (1169, 57)), ((1174, 49), (1179, 57)), ((1169, 57), (1179, 57))):
        dot(round(ax + (bx - ax) * t), round(ay + (by - ay) * t), AMBER)
hanging('TAPAS', 1006, 37, AMBER, RED)
# rotulo de azotea sobre las casas bajas
for x in range(836, 894, 10): d.line([x, 56, x, 63], fill=(0x18, 0x14, 0x24)); sky[56:63, x:x + 1] = False
panel(832, 43, 894, 57, (0x1a, 0x10, 0x28)); frame(832, 43, 894, 57, VIOLET); write('FLAMENCO', 836, 47, PINK, 7)
if decay is not None:                              # letras fundidas: queda el tubo apagado
    for x0, y0, x1, y1 in ((124, 66, 129, 73), (878, 47, 883, 54), (595, 66, 600, 73), (1009, 58, 1014, 65)): neon[y0:y1, x0:x1] = 0

# ---------- luces ----------
alb = np.array(day).astype(np.float32) / 255
lum = (alb * [.3, .59, .11]).sum(2, keepdims=True)
alb = lum + (alb - lum) * 1.15
def blur(a, s): return np.stack([ndimage.gaussian_filter(a[..., k], s) for k in range(3)], 2)
L = np.zeros((H, W, 3), np.float32) + np.array([.17, .155, .36], np.float32)
L *= (.75 + .45 * np.clip(YY / SY, 0, 1))[..., None]                       # mas oscuro bajo los aleros
WARM = np.array([1, .62, .27], np.float32)
for lx in LAMPS:
    dx, dy = XX - lx, YY - 27; r = np.hypot(dx, dy) + .01
    cone = np.clip((dy / r - .35) / .65, 0, 1)
    L += (cone * 1.25 / (1 + (r / 46) ** 2))[..., None] * WARM
    pool = np.clip(1 - np.hypot(dx / 74, (YY - 134) / 24), 0, 1) ** 1.3 * (YY >= SY)
    L += (pool * .8)[..., None] * WARM
glass = (arr == np.array(got['glass'])).all(2) & (YY < SY)
lab, n = ndimage.label(ndimage.binary_closing(glass, iterations=2)); emis = np.zeros_like(alb) if decay is None else decay.copy()
shops = [(292, 316), (331, 353), (367, 390), (1026, 1050), (1063, 1086), (1172, 1236)]
for i, sl in enumerate(ndimage.find_objects(lab), 1):
    m = (lab[sl] == i) & glass[sl]
    if m.sum() < 25: continue
    cx, cy = (sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2
    shop = any(a <= cx <= b for a, b in shops) and cy > 80
    if not shop and rnd.random() > .5: continue
    col = np.array(rnd.choice([(1, .66, .28), (1, .74, .4), (.95, .5, .3)] + ([] if shop else [(.35, .6, .95)])), np.float32)
    t = (YY[sl] - sl[0].start) / max(1, sl[0].stop - sl[0].start)
    emis[sl][m] = (col * (1.0 - .45 * t)[..., None])[m]
    k = .75 if shop else .35; s = 30 if shop else 18
    L += (np.exp(-(((XX - cx) / s) ** 2 + ((YY - cy) / s) ** 2)) * k)[..., None] * col
    if shop: L += (np.exp(-(((XX - cx) / 22) ** 2 + ((YY - 126) / 9) ** 2)) * .7 * (YY >= SY))[..., None] * col
scr = (XX >= 660) & (XX < 700) & (YY >= 84) & (YY < SY); emis[scr] = np.maximum(emis[scr], alb[scr] * [.55, .75, .95])   # escaparate de APP
scr = (XX >= 1172) & (XX < 1258) & (YY >= 88) & (YY < 123); emis[scr] = np.maximum(emis[scr], alb[scr] * [.95, .7, .62])  # La Cueva Roja
L += (np.exp(-(((XX - 1214) / 48) ** 2 + ((YY - 116) / 22) ** 2)) * .6)[..., None] * np.array([1, .5, .4], np.float32)

def tone(a): return 1 - np.exp(-a * 1.45)
base = tone(alb * L); on = emis.max(2) > 0; base[on] = np.maximum(base[on], emis[on])

# ---------- cielo, silueta de la ciudad ----------
g = np.array([(.05, .04, .16), (.11, .06, .26), (.23, .09, .38), (.42, .15, .47), (.62, .24, .50)], np.float32)
t = np.clip(YY / 62, 0, .999) * 4; i0 = t.astype(int)
skyc = g[i0] * (1 - (t - i0))[..., None] + g[np.minimum(i0 + 1, 4)] * (t - i0)[..., None]
cl = ndimage.gaussian_filter(nrs.randn(H, W), (3, 26)); cl /= cl.std()
skyc += (np.clip(cl - .5, 0, 1.2) * .09)[..., None] * np.array([1, .5, 1.1])
for layer, (col, lo, hi, p) in enumerate((((.20, .09, .34), 26, 50, .10), ((.12, .06, .24), 12, 32, .16))):
    x = 0
    while x < W:
        bw, bh = rnd.randint(9, 24), rnd.randint(lo, hi); top = 64 - bh
        skyc[top:SY, x:x + bw] = col; skyc[top, x:x + bw] = np.array(col) * 1.7
        if rnd.random() < .3: skyc[max(0, top - rnd.randint(4, 9)):top, x + bw // 2] = col
        for yy in range(top + 3, SY - 2, 4):
            for xx in range(x + 2, min(x + bw - 2, W), 3):
                if rnd.random() < p * 1.6: skyc[yy:yy + 2, xx] = rnd.choice([(1, .62, .35), (.95, .4, .6), (.5, .65, 1)])
        x += bw + rnd.randint(0, 3)
def tower(cx):                                                             # campanario iluminado
    stone = np.array([.78, .46, .30])
    for y0, y1, w in ((30, SY, 8), (28, 30, 9), (18, 28, 6), (16, 18, 7), (10, 16, 4), (5, 10, 2), (1, 5, 0)):
        for yy in range(y0, y1):
            for xx in range(-w, w + 1): skyc[yy, cx + xx] = stone * (1.05 - .5 * (xx + w) / (2 * w + 1)) * (1.1 - .3 * (yy > 46))
    for xx in (-4, 0, 4): skyc[20:27, cx + xx] = (.16, .07, .2)
    for yy in range(36, SY, 9): skyc[yy:yy + 4, cx - 1:cx + 2] = (.25, .11, .22)
tower(911)
base[sky] = np.clip(skyc, 0, 1)[sky]
rim = np.zeros((H, W), bool); rim[1:] = sky[:-1] & ~sky[1:]                 # filo humedo en los tejados
base[rim] += np.array([.30, .20, .42])

# ---------- farolas de forja ----------
im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)); q = ImageDraw.Draw(im); INK, EDGE = (0x10, 0x0d, 0x1a), (0x3c, 0x30, 0x52)
for lx in LAMPS:
    q.rectangle([lx, 34, lx + 1, 130], fill=INK); q.line([lx, 36, lx, 128], fill=EDGE)
    for a, b, w in ((126, 131, 4), (122, 126, 2), (92, 94, 2), (44, 46, 2)): q.rectangle([lx - w, a, lx + 1 + w, b], fill=INK)
    q.line([lx - 4, 126, lx + 5, 126], fill=EDGE)
    q.rectangle([lx - 1, 17, lx + 2, 18], fill=INK); q.rectangle([lx - 3, 19, lx + 4, 20], fill=INK); q.rectangle([lx - 5, 21, lx + 6, 22], fill=INK)
    q.polygon([(lx - 5, 23), (lx + 6, 23), (lx + 3, 33), (lx - 2, 33)], fill=(0xff, 0xc8, 0x70)); q.rectangle([lx - 1, 24, lx + 2, 30], fill=(0xff, 0xf4, 0xcc))
    q.line([lx - 5, 23, lx - 2, 33], fill=INK); q.line([lx + 6, 23, lx + 3, 33], fill=INK); q.rectangle([lx - 2, 33, lx + 3, 35], fill=INK)
for _ in range(13):                                                        # cables
    xa = rnd.randint(-20, W - 80); xb = xa + rnd.randint(90, 240); ya = rnd.randint(8, 30); sag = rnd.randint(4, 9)
    for x in range(max(0, xa), min(W, xb)):
        k = (x - xa) / (xb - xa); q.point((x, int(ya + sag * 4 * k * (1 - k))), fill=(0x0c, 0x09, 0x16))
base = np.array(im).astype(np.float32) / 255
for lx in LAMPS:                                                           # halo
    r = np.hypot(XX - lx - .5, YY - 28)
    base += (np.exp(-(r / 9) ** 2) * .42 + np.exp(-(r / 26) ** 2) * .22)[..., None] * WARM

# ---------- suelo mojado ----------
def noise(sy, sx):
    a = ndimage.gaussian_filter(nrs.randn(H, W), (sy, sx), mode='wrap'); return a / a.std()
ground = YY >= SY; road = YY >= CY + 2
smooth = blur(base, 1.1); base[road] = (base * .85 + smooth * .15)[road] * [.92, .88, 1.02]
base[ground & ~road] *= [.72, .68, .80]
pud = noise(2.6, 17) + .45 * noise(1.2, 7) + .25 * np.clip((YY - CY) / 60, 0, 1)
water = np.where(road, .30, .24) + .06 * noise(.6, 2.5)
wetm = (pud > .80) & road; water[wetm] = .9
water[(pud > 1.15) & ground & ~road] = .6
edge = wetm & ~ndimage.binary_erosion(wetm, np.ones((3, 1)))
base[wetm] *= .55; base[edge] += np.array([.05, .05, .11])
base[CY - 1:CY + 1] += np.array([.10, .07, .12])                           # brillo del bordillo
base *= (1 - .38 * np.clip((YY - 176) / 48, 0, 1) ** 1.3)[..., None]

# ---------- capa de neon: tubo + halo + luz en la pared y el suelo ----------
def gain(sig, k): return blur(neon, sig) * k
core = neon * .75 + (neon.max(2, keepdims=True) > 0) * .16
wall = (gain(9, 3.6) + gain(22, 9)) * (alb * 1.0 + .10); wall[sky] = (gain(9, 2.0) + gain(22, 3))[sky] * .5
spill = np.zeros_like(neon); cols = neon[:SY].sum(0)
for k in range(3): spill[..., k] = ndimage.gaussian_filter1d(cols[:, k], 20)[None, :]
spill *= (np.exp(-((YY - 126) / 17) ** 2) * ground)[..., None] * (alb + .1) * .13
glow = np.clip(core + gain(1.6, 1.1) + wall + spill, 0, 1)

# ---------- reflejo: la fachada invertida, corrida en vertical ----------
full = np.clip(base + glow, 0, 1); n_r = H - SY; src = full[:SY][::-1][:n_r]
refl = np.zeros((n_r, W, 3), np.float32)
s1, s2 = blur(src, (1.0, .5)), blur(src, (4.5, .8)); k = np.linspace(0, 1, n_r)[:, None, None]
refl = s1 * (1 - k * .6) + s2 * k * .6
refl = refl ** 1.25 * 1.05 + blur(neon[:SY][::-1][:n_r], (5, .9)) * .9
yy = np.arange(n_r)[:, None]
for lx in LAMPS:                                                           # estela de cada farola
    w = 1.6 + yy * .045; st = np.exp(-((np.arange(W)[None] - lx - .5) / w) ** 2) * np.clip((yy - 14) / 10, 0, 1) * (1 - yy / n_r * .45)
    refl += (st * .85)[..., None] * np.array([1, .66, .3]) + (st ** 4 * .35)[..., None]

# ---------- acabado: niveles contados con trama Bayer ----------
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16 - .5
def finish(a, lv):
    h, w = a.shape[:2]; b = np.tile(B4, (h // 4 + 1, w // 4 + 1))[:h, :w]
    if a.ndim == 3: b = b[..., None]
    return (np.clip(np.round(np.clip(a, 0, 1) * lv + b * .5) / lv, 0, 1) * 255).astype(np.uint8)
os.makedirs(OUT, exist_ok=True)
for name, a, lv in (('', base, 26), ('_neon', glow, 26), ('_reflejo', refl, 24), ('_agua', np.clip(water, 0, 1)[SY:], 12)):
    Image.fromarray(finish(a, lv)).save(os.path.join(OUT, f'calle_lluvia{name}.png'))
prev = np.clip(finish(base, 26) / 255. + finish(glow, 26) / 255., 0, 1); prev[SY:] = np.clip(prev[SY:] + refl * np.clip(water, 0, 1)[SY:][..., None] * .8, 0, 1)
if '--preview' in argv: Image.fromarray((prev * 255).astype(np.uint8)).save(os.path.join(OUT, 'vista.png'))
