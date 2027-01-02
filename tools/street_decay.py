"""Convierte la calle recien pintada de make_background.py en un barrio abandonado: ladrillo visto, humedades, moho, grietas,
ventanas rotas, tapiadas o abiertas, escaparates llenos de cosas, pintadas y trastos en la acera.
La usa make_rain_night.py --abandonada.  apply(img, sky) pinta sobre img y devuelve (luz_propia, trastos):
  luz_propia  array H x W x 3 con lo que brilla por si mismo (interiores de tiendas, velas)
  trastos     imagen RGBA 1280 x TR_H con lo que hay tirado en la acera; su borde inferior se apoya en y = TR_Y"""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

W, H, SY = 1280, 224, 118
TR_H, TR_Y = 46, 135
FIRES = (252, 706, 1128)                           # x de los bidones encendidos (misma lista que las fogatas de background.gd)
INK, HOLE, HOLE2 = (14, 12, 20), (20, 17, 28), (34, 28, 42)
GLASS = (0x2a, 0x36, 0x50)
# ---- medidas de la calle ----
WINS = [(96, 51, 12, 16, 'rota'), (217, 51, 12, 16, 'tablas'), (373, 51, 12, 16, 'vela'), (410, 51, 12, 16, 'quemada'), (448, 51, 12, 16, 'abierta'),
        (794, 51, 12, 16, 'quemada'), (1202, 40, 13, 16, 'rota'), (1242, 40, 14, 16, 'abierta'),
        (510, 43, 8, 16, 'reja_rota'), (546, 43, 8, 16, 'tablas'), (582, 43, 8, 16, 'reja_luz'), (618, 43, 8, 16, 'reja_rota'),
        (508, 86, 14, 20, 'tablas'), (540, 86, 14, 20, 'rota'), (620, 86, 14, 20, 'vela'),
        (446, 83, 16, 18, 'bloques'), (760, 83, 16, 18, 'rota'), (983, 83, 16, 18, 'reja_luz'), (134, 45, 8, 8, 'bloques'), (164, 45, 8, 8, 'rota')]
BALC = [(70, 73, 20, 'hueco'), (265, 73, 20, 'persiana'), (304, 73, 20, 'tablas'), (342, 73, 20, 'trapo'), (673, 56, 24, 'hueco'), (719, 56, 24, 'trapo'),
        (768, 73, 20, 'persiana'), (950, 73, 20, 'hueco'), (991, 73, 20, 'tablas'), (1033, 73, 20, 'luz'), (1075, 73, 20, 'persiana'), (1114, 73, 20, 'hueco')]
DOORS = [(63, 'tablas'), (216, 'pintada'), (409, 'rota'), (793, 'tablas'), (827, 'entreabierta'), (865, 'pintada'), (902, 'rota'), (942, 'bloques'), (1107, 'pintada')]
SHOPS = [(293, 'bar'), (331, 'teles'), (368, 'carne'), (1022, 'recreativos'), (1064, 'empenos')]
GARAGES = [(93, 80, 18, 28), (256, 80, 18, 28)]
SIGNS = [(498, 58, 645, 80), (652, 62, 735, 84), (660, 84, 702, 118), (1162, 42, 1262, 118), (700, 84, 737, 118), (0, 50, 17, 118)]


def apply(img, sky):
    rnd = random.Random(1991); nr = np.random.RandomState(1991); d = ImageDraw.Draw(img); px = img.load()
    emis = np.zeros((H, W, 3), np.float32); YY, XX = np.mgrid[0:H, 0:W]
    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H: px[x, y] = tuple(int(max(0, min(255, v))) for v in c)
    def box(x0, y0, x1, y1, c):
        if x1 > x0 and y1 > y0: d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=c)
    def mul(x, y, k):
        if 0 <= x < W and 0 <= y < H: put(x, y, [v * m for v, m in zip(px[x, y], k if isinstance(k, tuple) else (k, k, k))])
    def glow(x, y, c, k=1.0):
        """Pixel con luz propia."""
        if 0 <= x < W and 0 <= y < H: put(x, y, c); emis[y, x] = np.array(c) / 255 * k
    def gbox(x0, y0, x1, y1, c, k=1.0):
        for y in range(y0, y1):
            for x in range(x0, x1): glow(x, y, c, k)
    def noise(sy, sx):
        a = ndimage.gaussian_filter(nr.randn(H, W), (sy, sx), mode='wrap'); return a / a.std()
    bayer = np.tile((np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16, (H // 4, W // 4))

    # ---------- que es pared ----------
    keep = np.zeros((H, W), bool)
    def guard(x0, y0, x1, y1): keep[max(0, y0):y1, max(0, x0):x1] = True
    for x, y, w, h, _ in WINS: guard(x - 5, y - 4, x + w + 5, y + h + 3)
    for cx, fy, w, _ in BALC: guard(cx - w // 2 - 1, fy - 27, cx + w // 2 + 2, fy + 3)
    for x, _ in DOORS: guard(x - 2, 75, x + 16, 109)
    for x, _ in SHOPS: guard(x - 3, 76, x + 27, 109)
    for x, y, w, h in GARAGES: guard(x - 1, y - 1, x + w + 1, y + h)
    for s in SIGNS: guard(*s)
    guard(129, 79, 167, 102); guard(181, 37, 197, 70); guard(586, 82, 622, 118)
    face = ~sky & (YY < SY); wall = face & ~keep; wall[:29] = False
    cypress = (XX > 12) & (XX < 32) & (YY > 26) & (YY < 110); wall &= ~cypress
    plaster = wall & (YY < 109) & ~((XX >= 496) & (XX < 648)) & ~((XX >= 1146) & (XX < 1170) & (YY > 62)) & (XX > 52)

    # ---------- revoco: apagado, con costras de mugre en escalones ----------
    a = np.array(img).astype(np.float32); lum = a.mean(2, keepdims=True)
    dull = lum + (a - lum) * .72; a = np.where(face[..., None], dull * [.80, .78, .76], a)
    grime = noise(7, 11) + .7 * noise(2.2, 3.5) + .35 * noise(.7, .7)
    for lim, k in ((.35, .88), (.95, .80), (1.6, .74)):
        m = face & (grime + (bayer - .5) * .55 > lim); a[m] *= np.array([k, k * .99, k * .95])
    m = face & (noise(5, 8) + (bayer - .5) * .5 < -1.35); a[m] = a[m] * 1.10                     # calvas mas claras

    # ---------- ladrillo visto donde se ha caido el revoco ----------
    brick = np.zeros((H, W, 3), np.float32)
    tones = np.array([(150, 74, 52), (128, 60, 46), (168, 90, 60), (106, 52, 44), (138, 82, 66), (92, 48, 44)], np.float32)
    for r in range(H // 4 + 1):
        off = (r % 2) * 4
        for c in range(-1, W // 8 + 1):
            x0, y0 = c * 8 + off, r * 4; t = tones[rnd.randrange(6)] * rnd.uniform(.82, 1.08)
            if rnd.random() < .05: t = np.array([38, 28, 32], np.float32)                         # falta el ladrillo
            X0, X1 = max(0, x0), min(W, x0 + 8)
            if X1 <= X0: continue
            brick[y0:y0 + 4, X0:X1] = t; brick[y0:y0 + 1, X0:X1] = t * 1.22
            brick[y0 + 3:y0 + 4, X0:X1] = (52, 42, 44)
            if 0 <= x0 + 7 < W: brick[y0:y0 + 4, x0 + 7] = (52, 42, 44)
            for _ in range(3):                                                                    # desportillado
                xx, yy = x0 + rnd.randrange(7), y0 + rnd.randrange(3)
                if 0 <= xx < W and yy < H: brick[yy, xx] = t * rnd.choice((.6, .72, 1.3))
    fall = noise(5.5, 9) + .55 * noise(1.8, 2.6) + .22 * noise(.6, .8) + .5 * np.clip((YY - 84) / 24, 0, 1)
    bare = plaster & (fall > 1.0); bare = ndimage.binary_opening(bare, np.ones((2, 2))) & plaster
    a[bare] = brick[bare]
    def sh(m, dy, dx): return np.roll(np.roll(m, dy, 0), dx, 1)
    lip = plaster & ~bare & (sh(bare, 1, 0) | sh(bare, 0, 1)); a[lip] = a[lip] * 1.16 + 12          # canto del revoco
    lip2 = plaster & ~bare & (sh(bare, -1, 0) | sh(bare, 0, -1)); a[lip2] *= .62
    under = bare & (sh(plaster & ~bare, 1, 0) | sh(plaster & ~bare, 0, 1)); a[under] *= .48        # sombra bajo el canto
    # ladrillo de Casa El Cateto y La Cueva: piezas ennegrecidas, rotas o que faltan
    old = wall & (((XX >= 496) & (XX < 648)) | ((XX >= 1146) & (XX < 1280) & (YY > 44)))
    for _ in range(420):
        x, y = rnd.choice((rnd.randrange(496, 646), rnd.randrange(1146, 1278))), rnd.randrange(28, 116)
        k = rnd.choice((.5, .62, .7, 1.2)); w = rnd.randrange(3, 8)
        m = old[y:y + 3, x:x + w]; a[y:y + 3, x:x + w][m] *= k
    for _ in range(26):
        x, y = rnd.choice((rnd.randrange(498, 640), rnd.randrange(1146, 1276))), rnd.randrange(30, 112)
        m = old[y:y + 3, x:x + 6]; a[y:y + 3, x:x + 6][m] = (26, 20, 26)
        m = old[y + 3:y + 4, x:x + 6]; a[y + 3:y + 4, x:x + 6][m] *= 1.3

    # ---------- humedad que sube del suelo, con moho y cerco de salitre ----------
    hgt = np.interp(np.arange(W), np.arange(0, W + 24, 24), [rnd.uniform(5, 34) for _ in range(W // 24 + 2)]) + ndimage.gaussian_filter1d(nr.randn(W), 1.6) * 5
    lvl = SY - 6 - hgt[None]; wet = wall & (YY > lvl + bayer * 5) & (XX > 52)
    a[wet] = a[wet] * [.56, .62, .55] + [4, 9, 6]
    moss = wet & (noise(1.3, 2) + (YY - 96) / 14 > .9); a[moss] = a[moss] * .55 + np.array([24, 40, 20])
    salt = wall & ~wet & (YY > lvl - 1.5) & (XX > 52) & (bayer > .35); a[salt] = a[salt] * .82 + 36

    # ---------- chorretones: bajo aleros, alfeizares y balcones ----------
    def drip(x, y, n, w=1, tint=(.55, .55, .58), stop=None):
        for i in range(w):
            ln = int(n * (1 - abs(i - (w - 1) / 2) / max(1, w) * .9)); xx = x + i
            for k in range(ln):
                yy = y + k
                if not (0 <= xx < W and yy < SY - 1): break
                if not wall[yy, xx]: continue
                t = k / max(1, ln)
                if t < .55 or (xx + yy) % 2 == 0: a[yy, xx] *= np.array(tint) + (1 - np.array(tint)) * t * .6
    tops = [int(np.argmax(wall[:, x])) for x in range(W)]
    for x in range(54, W - 4):
        if tops[x] and rnd.random() < .22: drip(x, tops[x], rnd.choice((7, 12, 18, 30, 46)), rnd.choice((1, 1, 2, 3)), rnd.choice(((.5, .5, .54), (.6, .58, .56), (.5, .6, .5))))
    for x, y, w, h, _ in WINS:
        for xx in (x - 3, x - 1, x + w - 1, x + w + 1, x + rnd.randrange(w)): drip(xx, y + h + 3, rnd.randrange(8, 30), rnd.choice((1, 2)), (.46, .46, .48))
    for cx, fy, w, _ in BALC:
        for _ in range(6): drip(cx - w // 2 + rnd.randrange(w), fy + 3, rnd.randrange(6, 30), rnd.choice((1, 2)), rnd.choice(((.5, .48, .5), (.72, .46, .32))))   # mugre y oxido
    img.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))); d = ImageDraw.Draw(img); px = img.load()
    def onwall(x, y): return 0 <= x < W and 0 <= y < H and wall[y, x]

    # ---------- grietas ----------
    def crack(x, y, n, dx, depth=0):
        for _ in range(n):
            if not onwall(int(x), y): return
            mul(int(x), y, .28)
            if onwall(int(x) + 1, y): mul(int(x) + 1, y, 1.14)
            y += 1 if rnd.random() < .85 else 0; x += dx + rnd.uniform(-.9, .9)
            if depth < 2 and rnd.random() < .09: crack(x, y, n // 2, -dx + rnd.uniform(-.5, .5), depth + 1)
    for _ in range(64): crack(rnd.randrange(54, W - 6), rnd.randrange(32, 96), rnd.randrange(10, 38), rnd.uniform(-.55, .55))
    # ---------- tejados: tejas que faltan, hierbajos, antenas ----------
    for x in range(52, W - 8):
        t = tops[x]
        if rnd.random() < .05 and t > 30:
            for yy in range(t - rnd.choice((4, 6, 8)), t - 2):
                for xx in range(x, x + rnd.choice((3, 3, 6))):
                    if xx < W and yy > 20 and not sky[yy, xx]: put(xx, yy, (40, 24, 28) if rnd.random() < .8 else (96, 50, 38))
        if rnd.random() < .035 and not sky[min(H - 1, t), x]:
            y = next((k for k in range(10, 70) if not sky[k, x]), 30)
            for s in range(rnd.randrange(3, 6)): put(x + rnd.choice((-1, 0, 0, 1)), y - s, rnd.choice(((58, 82, 46), (84, 98, 52), (104, 92, 54))))
    def roof(x): return next((k for k in range(4, 80) if not sky[k, x]), 30)
    for x, kind in ((78, 'a'), (236, 'a'), (284, 'p'), (352, 'a'), (460, 'p'), (700, 'a'), (778, 'a'), (1096, 'a'), (1130, 'p'), (1196, 'a')):
        y = roof(x); c = (62, 56, 70)
        if kind == 'a':
            lean = rnd.choice((-1, 0, 1)); box(x, y - 13, x + 1, y, c)
            for k, l in ((13, 5), (10, 4), (7, 3)): d.line([x - l, y - k + lean, x + l, y - k - lean], fill=c)
        else:
            d.ellipse([x - 5, y - 11, x + 3, y - 3], fill=(122, 112, 112), outline=(54, 48, 60)); d.line([x - 1, y - 7, x + 5, y - 11], fill=c); d.line([x, y - 4, x, y], fill=c); put(x - 3, y - 5, (128, 70, 44))

    # ---------- ventanas ----------
    def jag(x, y, w, h):
        """Cristal roto: hueco negro y esquirlas pegadas al marco."""
        box(x, y, x + w, y + h, HOLE)
        for yy in range(y + h // 2, y + h):
            for xx in range(x, x + w):
                if (xx + yy) % 3 == 0: put(xx, yy, HOLE2)
        for cx, cy, sx, sy in ((x, y, 1, 1), (x + w - 1, y, -1, 1), (x, y + h - 1, 1, -1), (x + w - 1, y + h - 1, -1, -1)):
            n, m = rnd.randrange(2, max(3, w // 2 + 1)), rnd.randrange(3, max(4, h // 2 + 1))
            for i in range(m):
                e = max(0, int(n * (1 - i / m) + rnd.uniform(-.6, .9)))
                for j in range(e): put(cx + sx * j, cy + sy * i, (74, 96, 128) if j < e - 1 else (188, 214, 226))
    def planks(x, y, w, h, n=4):
        box(x, y, x + w, y + h, HOLE)
        for i in range(n):
            yy = y + 1 + i * (h - 2) // n; sl = rnd.choice((-2, -1, 0, 1, 2)); c = rnd.choice(((124, 88, 58), (104, 74, 52), (140, 104, 70), (92, 70, 56))); t = max(2, (h - 2) // n - 1)
            for xx in range(x - 2, x + w + 2):
                o = round(sl * (xx - x) / w)
                for k in range(t): put(xx, yy + o + k, [v * (1.2 if k == 0 else .68 if k == t - 1 else (.86 if rnd.random() < .22 else 1)) for v in c])
            put(x - 1, yy + 1, (40, 34, 38)); put(x + w, yy + sl + 1, (40, 34, 38))
    def blocks(x, y, w, h):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                r = (yy - y) // 4; edge = (yy - y) % 4 == 3 or (xx - x + (r % 2) * 3) % 6 == 5
                put(xx, yy, (58, 54, 60) if edge else [v * rnd.choice((.9, 1, 1, 1.08)) for v in (118, 112, 110)])
        d.line([x, y, x + w - 1, y], fill=INK)
    def soot(x, y, w, n):
        for k in range(n):
            for xx in range(x - 2 - k // 6, x + w + 2 + k // 6):
                if onwall(xx, y - k) and rnd.random() < 1 - k / n * .8: mul(xx, y - k, .30 + .5 * k / n)
    def lit(x, y, w, h, c=(255, 176, 84)):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                t = 1 - .55 * (yy - y) / h; glow(xx, yy, [v * t for v in c], .9)
    def curtain(x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if yy < y + h - rnd.randrange(1, 5): put(xx, yy, [v * (.7 if (xx - x) % 3 == 2 else 1) for v in c]); emis[yy, xx] = 0
    def bars(x, y, w, h, gap=3, bent=True):
        for xx in range(x + 1, x + w, gap):
            o = 0; cut = rnd.randrange(h // 2) + h // 3 if bent and rnd.random() < .35 else h
            for k in range(cut):
                if bent and rnd.random() < .07: o += rnd.choice((-1, 1))
                put(xx + o, y + k, (70, 44, 40) if rnd.random() < .3 else (34, 28, 36)); emis[y + k, min(W - 1, xx + o)] = 0
    for x, y, w, h, kind in WINS:
        if kind == 'quemada': soot(x, y - 3, w, 20)
        if kind in ('rota', 'quemada'): jag(x, y, w, h)
        if kind == 'quemada':
            for xx in range(x - 3, x + w + 3): mul(xx, y - 2, .4); mul(xx, y + h + 1, .5)
        elif kind == 'tablas': planks(x, y, w, h)
        elif kind == 'bloques': blocks(x, y, w, h)
        elif kind == 'vela':
            lit(x, y, w, h); curtain(x, y, 4, h - 2, (126, 74, 74)); curtain(x + w - 3, y, 3, h - 6, (126, 74, 74))
            cx = x + w // 2                                                                       # alguien mira a la calle
            for yy in range(y + h - 9, y + h):
                for xx in range(cx - 3, cx + 4):
                    if (yy < y + h - 5 and abs(xx - cx) <= 1) or yy >= y + h - 5: put(xx, yy, (40, 24, 30)); emis[yy, xx] = 0
            d.line([x + w - 4, y + 2, x + w - 1, y + 7], fill=(255, 230, 190))
        elif kind == 'abierta':
            box(x, y, x + w, y + h, HOLE); box(x + 2, y + h - 5, x + w - 2, y + h, HOLE2)
            for sx, s in ((x - 1, -1), (x + w, 1)):                                               # hojas abiertas hacia fuera
                for i in range(5):
                    for yy in range(y - 1 + i // 2, y + h + 1 + i // 2):
                        put(sx + s * i, yy, (176, 168, 156) if i in (0, 4) or (yy - y) % 8 == 7 else (66, 84, 112))
            for k in range(15):                                                                   # visillo al viento
                o = round(math.sin(k * .5) * 2)
                for i in range(5 - k // 5): put(x + 1 + i + o + k // 3, y + h // 2 + k, (204, 196, 184) if i % 3 else (150, 140, 136))
        elif kind == 'reja_rota': jag(x, y, w, h); bars(x, y, w, h)
        elif kind == 'reja_luz': lit(x, y, w, h, (255, 150, 70)); bars(x, y, w, h)

    # ---------- balcones: contraventanas vencidas, macetas secas, trapos ----------
    for cx, fy, w, kind in BALC:
        x0, x1, y0, y1 = cx - w // 2 + 4, cx + w // 2 - 4, fy - 23, fy - 8
        for yy in range(fy - 15, fy - 6):
            for xx in range(cx - w // 2, cx + w // 2 + 1):
                r, g, b = px[xx, yy]
                if g > r * 1.25 and g > b or r > g * 2.3: put(xx, yy, rnd.choice(((92, 74, 44), (70, 60, 40), (54, 66, 38))))
        if kind in ('hueco', 'luz'):
            m = (x0 + x1) // 2
            (lit if kind == 'luz' else (lambda *q: box(q[0], q[1], q[0] + q[2], q[1] + q[3], HOLE)))(m, y0, x1 - m, y1 - y0)
            for k in range(y1 - y0): put(m - 1 - k // 7, y0 + k, (38, 28, 30))                     # hoja descolgada
            if kind == 'luz': curtain(m, y0, 2, 12, (120, 60, 90))
        elif kind == 'tablas': planks(x0, y0, x1 - x0, y1 - y0, 3)
        elif kind == 'persiana':
            for k in range(0, y1 - y0, 2):
                for xx in range(x0, x1):
                    if rnd.random() < .3: put(xx, y0 + k + (xx - x0) // 5, HOLE)
        elif kind == 'trapo':
            c = rnd.choice(((150, 60, 58), (96, 104, 140), (150, 132, 96)))
            for yy in range(fy - 7, fy + 7 + rnd.randrange(4)):
                for xx in range(cx - 7, cx + 3):
                    if yy < fy + 5 or rnd.random() < .6: put(xx, yy, [v * (.7 if (xx + yy // 4) % 4 == 0 else 1) for v in c])
        for _ in range(3):                                                                         # enredadera colgando
            xx = cx - w // 2 + rnd.randrange(w)
            if rnd.random() < .6:
                for k in range(rnd.randrange(5, 17)):
                    xx += rnd.choice((0, 0, 0, -1, 1)); put(xx, fy + k - 1, rnd.choice(((44, 66, 36), (62, 84, 42), (36, 50, 34))))

    # ---------- puertas, garajes ----------
    FONT = {'A': '010101111101101', 'C': '011100100100011', 'D': '110101101101110', 'E': '111100110100111', 'F': '111100110100100', 'I': '111010010010111', 'J': '001001001101010',
            'K': '101101110101101', 'L': '100100100100111', 'N': '110101101101101', 'O': '010101101101010', 'R': '110101110101101', 'S': '011100010001110', 'T': '111010010010010',
            'U': '101101101101111', 'V': '101101101101010', 'X': '101101010101101', 'Z': '111001010100111', 'G': '011100101101011', 'M': '101111111101101', 'P': '110101110100100'}
    def tag(s, x, y, c, k=2, force=False):
        """Pintada a spray: letras torcidas que chorrean."""
        for i, ch in enumerate(s):
            oy = rnd.choice((-1, 0, 1))
            for j, v in enumerate(FONT.get(ch, '0' * 15)):
                if v == '1':
                    for p in range(k):
                        for q in range(k):
                            X, Y = x + i * (3 * k + 1) + (j % 3) * k + p + (4 - j // 3) // 2, y + oy + (j // 3) * k + q
                            if force or onwall(X, Y): put(X, Y, [e * (.82 if q else 1.08) for e in c])
            if rnd.random() < .7:
                X = x + i * (3 * k + 1) + rnd.randrange(3) * k
                for q in range(rnd.randrange(3, 8)):
                    if force or onwall(X, y + 5 * k + q): put(X, y + 5 * k + q, [e * .8 for e in c])
    for x, kind in DOORS:
        y, w, h = 79, 14, 29
        for _ in range(60): mul(x + rnd.randrange(w), y + rnd.randrange(h), rnd.choice((.55, .7, 1.25)))
        if kind == 'tablas':
            for s in (1, -1):
                for k in range(-2, 17):
                    for t in range(3): put(x - 1 + k, (y + 5 if s > 0 else y + 21) + s * k + t, [v * (1.15 if t == 0 else .7 if t == 2 else 1) for v in (128, 94, 62)])
        elif kind == 'rota':
            for yy in range(y + 14, y + h - 1):
                for xx in range(x + 2 + rnd.randrange(2), x + w - 2 - rnd.randrange(3)): put(xx, yy, HOLE)
        elif kind == 'entreabierta':
            lit(x + 8, y, 5, h - 1, (255, 140, 70)); box(x + 7, y, x + 8, y + h, INK)
        elif kind == 'bloques': blocks(x, y, w, h)
        elif kind == 'pintada': tag(rnd.choice(('ZK', 'OX', 'VA')), x + 1, y + 8, rnd.choice(((214, 74, 128), (84, 186, 190), (214, 190, 80))), 2, True)
    blocks(131, 81, 12, 20); planks(153, 81, 12, 20, 4); box(183, 39, 196, 62, HOLE); planks(183, 44, 13, 14, 2)
    for i, (x, y, w, h) in enumerate(GARAGES):
        for _ in range(90):
            xx, yy = x + rnd.randrange(w), y + rnd.randrange(h); put(xx, yy, rnd.choice(((112, 66, 46), (70, 72, 78), (92, 58, 46))))
        for yy in range(y + h - 7, y + h):
            for xx in range(x, x + w):
                if rnd.random() < .5: put(xx, yy, (96, 56, 42))
        tag(('KO', 'TX')[i], x + 2, y + 7, ((96, 196, 120), (226, 92, 140))[i], 2, True)
        if i: box(x + 1, y + h - 6, x + w - 1, y + h, HOLE)
    for s, x, y, c in (('CAOS', 168, 88, (196, 62, 70)), ('SIN LEY', 142, 62, (74, 150, 160)), ('FUERA', 224, 74, (190, 176, 86)), ('NADA', 424, 90, (184, 72, 128)), ('TAJO', 14, 90, (150, 50, 60)),
                       ('ROTO', 836, 76, (82, 164, 110)), ('KAOS', 878, 92, (196, 78, 70)), ('NO', 1094, 92, (86, 150, 190)), ('FIN', 960, 88, (196, 90, 130)), ('ZONA X', 530, 100, (76, 158, 150))): tag(s, x, y, c)
    # carteles arrancados, unos sobre otros
    for x in (86, 120, 171, 244, 282, 322, 359, 400, 432, 470, 528, 560, 574, 744, 784, 812, 846, 884, 922, 966, 1006, 1052, 1096, 1128, 1150):
        for _ in range(rnd.randrange(1, 4)):
            X, Y, w, h = x + rnd.randrange(-3, 5), rnd.randrange(80, 96), rnd.randrange(6, 10), rnd.randrange(8, 13); c = rnd.choice(((190, 180, 156), (176, 148, 74), (150, 74, 84), (90, 122, 138), (168, 164, 158)))
            ok = lambda X, Y: onwall(X, Y)
            for yy in range(h):
                for xx in range(w):
                    if ok(X + xx, Y + yy) and not (xx + yy < rnd.randrange(4) or (w - xx) + (h - yy) < rnd.randrange(3, 7)): put(X + xx, Y + yy, [v * (.62 if yy in (2, 5, 7) and 1 < xx < w - 2 else rnd.choice((.9, 1, 1))) for v in c])

    # ---------- escaparates ----------
    def scene(x, kind):
        y, w, h = 84, 22, 24; yb = y + h
        bg = {'bar': (150, 74, 34), 'teles': (26, 46, 72), 'carne': (150, 44, 36), 'recreativos': (76, 26, 92), 'empenos': (140, 96, 40)}[kind]
        for yy in range(y, yb):
            for xx in range(x, x + w): glow(xx, yy, [v * (1.15 - .6 * (yy - y) / h) * (.86 if (xx // 2 + yy) % 2 else 1) for v in bg], .62)
        for xx in range(x + 1, x + w - 1, 4): glow(xx, y, (255, 226, 150)); glow(xx + 1, y, (255, 168, 70), .8)   # ristra de bombillas
        D = lambda x0, y0, x1, y1, c: [(put(i, j, c), emis.__setitem__((j, i), 0)) for j in range(y0, y1) for i in range(x0, x1)]
        if kind == 'bar':
            for s in (y + 7, y + 13):
                D(x + 1, s, x + w - 1, s + 1, (60, 32, 26))
                for xx in range(x + 2, x + w - 2, 2):
                    c = rnd.choice(((110, 230, 130), (255, 210, 90), (240, 90, 80), (130, 200, 255), (250, 240, 220))); t = rnd.randrange(3, 5)
                    gbox(xx, s - t + 1, xx + 1, s, c, .95); glow(xx, s - t, [v * .7 for v in c], .8)
            D(x, yb - 7, x + w, yb, (72, 38, 28)); D(x, yb - 7, x + w, yb - 6, (150, 92, 52))
            D(x + 5, yb - 13, x + 9, yb - 9, (34, 20, 26)); D(x + 3, yb - 9, x + 11, yb - 4, (34, 20, 26)); gbox(x + 13, yb - 10, x + 15, yb - 7, (255, 220, 110))
        elif kind == 'teles':
            for X, Y, W_, H_, c in ((1, 14, 10, 9, (120, 220, 255)), (11, 15, 10, 8, (255, 90, 170)), (2, 5, 8, 8, (200, 220, 230)), (11, 6, 9, 8, (110, 255, 150))):
                D(x + X, y + Y, x + X + W_, y + Y + H_, (44, 38, 48)); D(x + X, y + Y, x + X + W_, y + Y + 1, (96, 86, 98))
                for yy in range(Y + 1, Y + H_ - 2):
                    for xx in range(X + 1, X + W_ - 2): glow(x + xx, y + yy, [v * rnd.choice((.45, .75, 1, 1)) for v in c])
                glow(x + X + W_ - 1, y + Y + 2, (255, 120, 60))
        elif kind == 'carne':
            D(x, y + 3, x + w, y + 4, (190, 190, 196))
            for xx, c, l in ((2, (196, 84, 74), 9), (7, (150, 50, 48), 7), (11, (214, 110, 92), 10), (16, (164, 60, 54), 8)):
                put(x + xx + 1, y + 4, (200, 200, 206))
                for k in range(l):
                    t = 1 + int(2.2 * math.sin(math.pi * (k + 1) / (l + 1)))
                    for i in range(-t + 1, t + 1): glow(x + xx + i, y + 5 + k, (240, 214, 196) if i == -t + 1 or k in (0, l - 1) else c, .85)
            D(x, yb - 6, x + w, yb, (168, 160, 158)); D(x, yb - 6, x + w, yb - 5, (226, 222, 216))
            for xx in range(x + 2, x + w - 2, 5): D(xx, yb - 9, xx + 3, yb - 6, (184, 60, 56))
            for _ in range(7): put(x + rnd.randrange(w), yb - rnd.randrange(1, 6), (122, 30, 34))
        elif kind == 'recreativos':
            for X, c, b in ((1, (255, 90, 190), (50, 70, 170)), (12, (90, 255, 220), (170, 60, 60))):
                D(x + X, y + 4, x + X + 9, yb, b); D(x + X, y + 4, x + X + 1, yb, [v * 1.5 for v in b]); D(x + X + 8, y + 4, x + X + 9, yb, [v // 2 for v in b])
                gbox(x + X + 1, y + 5, x + X + 8, y + 7, (255, 232, 120)); D(x + X + 1, y + 8, x + X + 8, y + 15, (16, 12, 24))
                for yy in range(9, 14):
                    for xx in range(2, 7): glow(x + X + xx, y + yy, c if rnd.random() < .45 else [v * .3 for v in c])
                D(x + X + 1, y + 16, x + X + 8, y + 18, (40, 34, 48)); glow(x + X + 3, y + 16, (255, 70, 60)); glow(x + X + 6, y + 16, (255, 226, 80))
        else:
            D(x + 1, y + 12, x + w - 1, y + 13, (70, 44, 30)); D(x, yb - 4, x + w, yb, (74, 46, 32))
            for k in range(13): glow(x + 5, y + 2 + k, (230, 190, 130), .8)                          # guitarra
            for yy, t in ((13, 2), (14, 3), (15, 2), (16, 2), (17, 3), (18, 4), (19, 3)):
                for i in range(-t, t + 1): glow(x + 5 + i, y + yy, (216, 96, 50) if abs(i) < t else (110, 46, 34), .9)
            put(x + 5, y + 17, INK)
            for yy in range(-3, 4):                                                                  # reloj
                for xx in range(-3, 4):
                    if xx * xx + yy * yy <= 10: glow(x + 14 + xx, y + 6 + yy, (250, 240, 210) if xx * xx + yy * yy < 7 else (160, 110, 50))
            put(x + 14, y + 5, INK); put(x + 14, y + 6, INK); put(x + 15, y + 6, INK)
            D(x + 11, y + 14, x + 20, y + 20, (58, 52, 62)); gbox(x + 12, y + 15, x + 15, y + 18, (120, 240, 200)); glow(x + 17, y + 16, (255, 90, 70)); glow(x + 18, y + 18, (255, 210, 90))
        # luna rajada, con un trozo caido, mugre abajo y pegatinas
        cx, cy = x + rnd.randrange(5, w - 5), y + rnd.randrange(8, 17)
        for q in range(7):
            an = q * .9 + rnd.uniform(-.3, .3); X, Y = cx, cy
            for k in range(rnd.randrange(4, 12)):
                X += math.cos(an); Y += math.sin(an); an += rnd.uniform(-.25, .25)
                if x <= X < x + w and y < Y < yb: glow(int(X), int(Y), (206, 222, 232), .55)
        s = rnd.choice((0, 1))
        for k in range(6):
            for i in range(7 - k + rnd.randrange(2)):
                xx = x + i if s else x + w - 1 - i; put(xx, yb - 1 - k, HOLE); emis[yb - 1 - k, xx] = 0
            put(xx, yb - 1 - k, (186, 206, 216))
    for x, kind in SHOPS: scene(x, kind)
    for x in range(331 + 15, 353): [put(x, y, (56, 52, 60)) or emis.__setitem__((y, x), 0) for y in range(85, 108) if (x + y) % 4 == 0 or (x - y) % 4 == 0]   # reja de tijera
    for x, _ in SHOPS:                                                                               # toldos raidos
        for xx in range(x - 3, x + 27):
            for yy in range(76, 84):
                if px[xx, yy][0] > 90: mul(xx, yy, rnd.choice((.62, .7, .8, .8)))
            if rnd.random() < .22:
                for yy in range(83 - rnd.randrange(1, 6), 84): put(xx, yy, INK)
            if rnd.random() < .16:
                for yy in range(84, 84 + rnd.randrange(2, 5)): put(xx, yy, (120, 44, 46)); emis[yy, xx] = 0
    # ---------- canalones que pierden agua ----------
    for x, y0 in ((112, 62), (280, 46), (392, 70), (809, 58), (1005, 60), (1090, 52)):
        box(x - 1, y0, x + 4, y0 + 3, HOLE)
        for y in range(y0 + 3, 116):
            for i in range(-1, 4): mul(x + i, y, (.62, .7, .72))
            put(x + 1 + round(math.sin(y * .35)), y, (150, 190, 214) if y % 5 < 3 else (92, 128, 152))
            if y % 7 == 0: put(x + 2, y, (214, 236, 244))
    # rotulos: mugre, oxido y roturas
    for x0, y0, x1, y1 in SIGNS[:5]:
        for _ in range((x1 - x0) * (y1 - y0) // 7): mul(rnd.randrange(x0, x1), rnd.randrange(y0, y1), rnd.choice((.6, .75, .85)))
        for _ in range((x1 - x0) // 9):
            X, n = rnd.randrange(x0, x1), rnd.randrange(5, 18)
            for k in range(n): mul(X, y0 + 1 + k, (.68, .6, .55))
    for cx, cy in ((688, 101), (1186, 74), (1240, 100)):                                             # pedradas
        for q in range(8):
            an = q * .8; X, Y = cx, cy
            for k in range(rnd.randrange(4, 11)): X += math.cos(an); Y += math.sin(an) * .9; put(int(X), int(Y), (190, 206, 216))
        box(cx - 1, cy - 1, cx + 2, cy + 2, INK)

    # ---------- acera y calzada ----------
    g = np.array(img).astype(np.float32); gr = YY >= SY
    gn = noise(2, 9) + .6 * noise(.8, 2.5)
    for lim, k in ((.3, .86), (1.0, .72), (1.7, .58)): m = gr & (gn + (bayer - .5) * .5 > lim); g[m] *= k
    img.paste(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))); d = ImageDraw.Draw(img); px = img.load()
    for _ in range(46):                                                                              # losas hundidas y socavones
        x, y = rnd.randrange(4, W - 24), rnd.choice((rnd.randrange(121, 134), rnd.randrange(146, 218))); w, h = rnd.randrange(6, 20), rnd.randrange(2, 5)
        for yy in range(-h, h + 1):
            for xx in range(-w, w + 1):
                r = (xx / w) ** 2 + (yy / h) ** 2 + rnd.uniform(-.18, .18)
                if r < .8 and y + yy >= SY: put(x + xx, y + yy, rnd.choice(((44, 38, 42), (52, 46, 48), (36, 32, 38))))
                elif r < 1 and y + yy >= SY: put(x + xx, y + yy, (128, 120, 112) if yy > 0 else (30, 26, 32))
    for _ in range(90):                                                                              # grietas largas del suelo
        x, y = float(rnd.randrange(W)), float(rnd.randrange(120, 222)); an = rnd.choice((-.5, .5, .2, -.2))
        for k in range(rnd.randrange(10, 50)):
            x += 1; y += an + rnd.uniform(-.6, .6)
            if SY <= y < H: mul(int(x), int(y), .42); mul(int(x), int(y) + 1, 1.15)
    for _ in range(70):                                                                              # hierbajos en las juntas
        x, y = rnd.randrange(W), rnd.choice((118, 119, 127, 137, 138))
        for k in range(rnd.randrange(3, 7)): put(x + rnd.randrange(-2, 3), y - rnd.randrange(0, 3), rnd.choice(((58, 88, 44), (82, 104, 50), (44, 64, 38))))

    return emis, props(rnd)


# ---------- trastos de la acera ----------
def props(rnd):
    T = Image.new('RGBA', (W, TR_H)); d = ImageDraw.Draw(T); B = TR_H
    def R(x0, y0, x1, y1, c): d.rectangle([x0, B - y1, x1 - 1, B - y0 - 1], fill=c)                   # y medida desde el suelo
    def P(x, y, c):
        if 0 <= x < W and 0 <= y < TR_H: T.putpixel((x, B - 1 - y), tuple(int(min(255, v)) for v in c) + (255,))
    def rubble(x, w, h):
        for xx in range(w):
            t = h * math.sin(math.pi * (xx + .5) / w) + rnd.uniform(-1.5, 1.5)
            for y in range(max(1, int(t))): P(x + xx, y, rnd.choice(((130, 70, 54), (104, 56, 48), (118, 110, 106), (84, 78, 80), (60, 52, 58))) if y < t - 1.5 else (164, 150, 138))
        for _ in range(w // 4): bx, by = x + rnd.randrange(w), rnd.randrange(max(1, h // 2)); R(bx, by, bx + 4, by + 2, rnd.choice(((158, 84, 60), (126, 64, 50)))); R(bx, by + 2, bx + 4, by + 3, (190, 116, 86))
    def bag(x, w=11, h=10, c=(40, 38, 50)):
        for yy in range(h):
            t = math.sqrt(max(0, 1 - ((yy - h * .38) / (h * .66)) ** 2)) * w / 2
            for xx in range(int(-t), int(t) + 1): P(x + xx, yy, [v * (1.9 if xx < -t * .3 and yy > h * .5 and (xx + yy) % 3 == 0 else .7 if xx > t * .5 else 1) for v in c])
        P(x, h, (110, 106, 120)); P(x + 1, h + 1, (80, 76, 90)); P(x - 1, h + 1, (80, 76, 90))
    def crate(x, w, h, c=(150, 112, 72)):
        R(x, 0, x + w, h, c); R(x, h - 1, x + w, h, tuple(int(v * 1.25) for v in c)); R(x + w - 2, 0, x + w, h, tuple(int(v * .6) for v in c))
        R(x + w // 2 - 1, 0, x + w // 2 + 1, h, tuple(int(v * .78) for v in c)); R(x + 2, h // 2, x + 6, h // 2 + 2, (96, 66, 46))
    def tyre(x, y=0):
        d.ellipse([x, B - y - 11, x + 10, B - y - 1], fill=(38, 36, 44), outline=(74, 70, 82)); d.ellipse([x + 3, B - y - 8, x + 7, B - y - 4], fill=(16, 14, 20))
    def barrel(x):
        R(x, 0, x + 12, 18, (112, 62, 44)); R(x, 0, x + 2, 18, (150, 90, 60)); R(x + 9, 0, x + 12, 18, (66, 38, 36))
        for y in (5, 11, 17): R(x, y, x + 12, y + 1, (74, 44, 40)); R(x, y + 1, x + 12, y + 2, (156, 96, 66))
        for _ in range(22): P(x + rnd.randrange(12), rnd.randrange(18), (74, 40, 36))
    def wreck(x):
        """Coche desguazado, sin ruedas, sobre ladrillos."""
        c, l, k = (104, 66, 62), (150, 104, 92), (58, 38, 42)
        for X in (8, 50): R(x + X, 0, x + X + 9, 4, (132, 74, 56)); R(x + X, 2, x + X + 9, 3, (70, 46, 44))
        R(x, 5, x + 70, 14, c); R(x + 1, 14, x + 69, 17, c); R(x + 1, 16, x + 69, 17, l); R(x, 5, x + 70, 7, k)
        for i in range(10):
            a, b = x + 16 + i * 7 // 10, x + 56 - i // 2; R(a, 17 + i, b, 18 + i, c)
        R(x + 23, 27, x + 52, 28, l)
        for a, b in ((20, 35), (38, 51)):
            for i in range(8): R(x + a + max(0, (7 - 0) * 0 + i * 6 // 10 if a == 20 else 0), 18 + i, x + b, 19 + i, (22, 18, 28))
        R(x + 36, 7, x + 37, 26, k); R(x + 54, 7, x + 55, 17, k)
        d.ellipse([x + 7, B - 11, x + 19, B - 1], fill=(22, 18, 26)); d.ellipse([x + 49, B - 11, x + 61, B - 1], fill=(22, 18, 26))
        for X in (8, 50): R(x + X, 0, x + X + 9, 4, (132, 74, 56)); R(x + X, 2, x + X + 9, 3, (70, 46, 44))
        R(x, 10, x + 2, 13, (210, 196, 150)); R(x + 68, 10, x + 70, 13, (170, 50, 48))
        for _ in range(150):
            X, Y = x + rnd.randrange(70), rnd.randrange(5, 28)
            if T.getpixel((X, B - 1 - Y))[:3] in (c, l): P(X, Y, rnd.choice(((138, 78, 50), (84, 54, 52), (122, 84, 76))))
        for X, Y in ((24, 24), (25, 23), (47, 24), (46, 23), (33, 19), (34, 20)): P(x + X, Y, (176, 200, 212))
    def cart(x):
        m = (150, 152, 166)
        for k in range(9): R(x + k // 4, 6 + k, x + 17, 7 + k, (0, 0, 0, 0)); [P(x + i, 6 + k, m) for i in range(k // 4, 17) if i % 3 == 0 or k in (0, 4, 8)]
        R(x + 16, 14, x + 20, 15, (180, 60, 56)); R(x + 3, 3, x + 16, 4, m); P(x + 4, 1, INK); P(x + 4, 0, INK); P(x + 14, 1, INK); P(x + 14, 0, INK)
    def mattress(x):
        for i in range(26): R(x + i, i // 9, x + i + 1, 20 + i // 9, (158, 148, 136) if i % 5 else (120, 110, 104))
        for _ in range(60): P(x + rnd.randrange(26), 2 + rnd.randrange(18), (122, 98, 74))
    def tv(x):
        R(x, 0, x + 14, 12, (74, 62, 62)); R(x + 1, 2, x + 10, 11, (24, 26, 36)); R(x, 11, x + 14, 12, (116, 100, 96)); R(x + 11, 7, x + 13, 9, (170, 150, 120))
        for X, Y in ((3, 9), (4, 8), (5, 7), (6, 7), (7, 5), (4, 6), (8, 8)): P(x + X, Y, (170, 190, 204))
    for x, w, h in ((54, 26, 7), (176, 30, 9), (232, 18, 5), (420, 24, 7), (470, 30, 10), (556, 20, 5), (742, 26, 9), (806, 20, 6), (922, 26, 8), (1000, 18, 5), (1092, 22, 7), (1142, 24, 10)): rubble(x, w, h)
    wreck(126); wreck(874)
    for x in FIRES + (266, 1142): barrel(x)
    for x in (40, 49, 208, 284, 436, 447, 457, 520, 648, 657, 800, 958, 968, 1082, 1160): bag(x, rnd.randrange(9, 13), rnd.randrange(8, 12), rnd.choice(((40, 38, 50), (40, 38, 50), (46, 58, 54))))
    crate(360, 14, 11); crate(364, 11, 20, (134, 98, 66)); crate(600, 16, 12); crate(1052, 14, 12); crate(1066, 12, 9, (128, 94, 64)); crate(950, 12, 9)
    for x, y in ((214, 0), (222, 0), (218, 9), (536, 0), (760, 0), (768, 0), (1102, 0)): tyre(x, y)
    cart(390); cart(980); mattress(484); tv(304); tv(840); tv(1030)
    return T


def flames(n=6):
    """Llama de los bidones: n fotogramas de 12x40; los 18 px de abajo son el hueco del bidon."""
    rnd = random.Random(5); S = Image.new('RGBA', (12 * n, 40))
    for f in range(n):
        a = 2 * math.pi * f / n
        for x in range(1, 11):
            t = 3 + 11 * math.sin(math.pi * x / 11) * (.72 + .28 * math.sin(a + x * 1.1)) + rnd.uniform(-1, 1.5)
            for y in range(max(1, int(t))):
                sx = x + round(math.sin(a + y * .45) * y / 9)
                if 0 <= sx < 12: S.putpixel((f * 12 + sx, 21 - y), ((255, 244, 180) if y < t * .35 else (255, 190, 72) if y < t * .68 else (255, 104, 40)) + (255,))
        for _ in range(2): S.putpixel((f * 12 + rnd.randrange(2, 10), rnd.randrange(2, 9)), (255, 150, 60, 255))   # chispas
    return S
