"""Luchador 24x52 para Streets of Brawl (mira a la izquierda). Uso: python dibujar.py SALIDA
Dibuja en el lienzo del juego (96x63, pies en 48,62); el recorte 24x52 es x 36..59, y 11..62."""
import sys, math
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/skills/pixel/scripts"))
from wet_pixels import Drawing

PAL = dict(H="#2a2029", h="#54414a", K="#0e0d14", g="#d9b9a4", E="#2a1a18", W="#ffffff",
           L="#ffc794", S="#e09a6c", s="#b5683f", z="#8a4a30", m="#a9745a", r="#b0484c", o="#9c5238",
           T="#2c2b37", t="#4b4a5b", u="#191821", R="#c8283c", M="#c3c7d2",
           j="#b3cbe3", J="#7f9fc4", d="#4f6b96", D="#35476b",
           b="#8b8f9d", B="#5b5e6c", q="#434553", n="#23232d", C="#e6e2da", c="#a3a2ab")
RGB = {k: tuple(bytes.fromhex(c[1:])) + (255,) for k, c in PAL.items()}
FAR = dict(L="S", S="s", s="z", j="J", J="d", d="D", b="B", B="q", C="c", c="q", t="T", T="u")
FW, FH, OX, OY = 96, 63, 36, 11

HEAD = """
...H..HH..H...
..HHhHHhhHHHH.
.HhHHhHHHhHHHH
HHHhHHhHHHhHH.
.LLLSHHhHHHhHH
.LLLSSHHHhHHHH
KKKKKKKKHHHhH.
KgEKgEgKKSHHhH
KggKgggKSoSHHH
.KLLKKKSSoSHhH
LLLsSSSmSSHHH.
.smmmSmmmsHhH.
.rrmSmmmmsHH..
.mSmmmmms.....
..mmmmms......"""
HEAD_HURT = HEAD.replace("KgEKgEgKK", "KEEKEEgKK").replace(".rrmSmmmm", ".KKrSmmmm").replace(".mSmmmmms", ".rrmmmmms")
FIST = ".LS.\nLSLS\nSsSs\n.ss."
SHOE = {"flat": "..BBBB..\nbbBBBBB.\nbBBBBBBB\nnnnnnnnn",
        "toe": "...BBBB.\nbbBBBBB.\nbBBBBBBn\n.nnnnnn.",
        "heel": "...BBBBB\n..BBBBBB\nbbBBBBnn\nnnnnn...",
        "kick": ".bB.\n.bB.\nnbBB\nnBBB\nnBBB\nnBBB\nnBBB\nnBB."}      # suela hacia el rival

LAYERS = ["brazo-lejano", "pierna-lejana", "pierna-cercana", "cuello", "camiseta", "cabeza", "brazo-cercano"]

class Cel:
    """Una pose: una imagen por capa de Wet Pixels, mas los puntos de punos y pies."""
    def __init__(self): self.layers = {n: Image.new("RGBA", (FW, FH)) for n in LAYERS}; self.im = None; self.marks = {}
    def use(self, name): self.im = self.layers[name]
    def flat(self):
        out = Image.new("RGBA", (FW, FH))
        for n in LAYERS: out.alpha_composite(self.layers[n])
        return out
    def dot(self, x, y, k, far=False):
        x, y = round(x) + OX, round(y) + OY
        if 0 <= x < FW and 0 <= y < FH: self.im.putpixel((x, y), RGB[FAR.get(k, k) if far else k])
    def stamp(self, text, x, y, far=False):
        rows = text.strip("\n").split("\n"); assert len({len(q) for q in rows}) == 1, rows
        for i, q in enumerate(rows):
            for c, k in enumerate(q):
                if k != ".": self.dot(round(x) + c, round(y) + i, k, far)
    def limb(self, a, b, ra, rb, ramp, far=False):
        dx, dy = b[0] - a[0], b[1] - a[1]; n = dx * dx + dy * dy or 1
        for y in range(-OY, FH - OY):
            for x in range(-OX, FW - OX):
                t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / n)); r = ra + (rb - ra) * t
                ex, ey = x - a[0] - t * dx, y - a[1] - t * dy
                if ex * ex + ey * ey <= r * r:
                    l = -.75 * ex - .65 * ey
                    self.dot(x, y, ramp[0] if l > r * .42 else ramp[2] if l < -r * .42 else ramp[1], far)

def leg(c, hip, knee, ankle, shoe, far):
    c.limb(knee, ankle, 1.9, 1.5, "LSs", far)
    if shoe == "kick":
        c.stamp("CC\nCC\nCc\ncc", ankle[0] - 1, ankle[1] - 1, far); c.stamp(SHOE[shoe], ankle[0] - 5, ankle[1] - 5, far)
    else:
        c.stamp("CCc", ankle[0] - 1, ankle[1] - 1, far); c.stamp(SHOE[shoe], ankle[0] - 5, ankle[1], far)
    c.limb(hip, (knee[0], knee[1] - .5), 4.1, 3.5, "jJd", far)

def torso(c, sh, hip):
    top, bot = round(sh[1]) - 2, round(hip[1]) + 1
    for y in range(top, bot + 1):
        t = (y - top) / (bot - top); cx = sh[0] + (hip[0] - sh[0]) * t
        front = 3 + 3.2 * min(1, t * 3) + .8 * math.sin(math.pi * t); back = 3 + 2.4 * min(1, t * 5)
        a, b = round(cx - front), round(cx + back)
        for x in range(a, b + 1):
            k = "t" if x == a and t > .12 else "u" if x >= b - 1 or y == bot else "T"
            c.dot(x, y, k)
    x, y = round(sh[0]) - 5, round(sh[1])
    c.stamp("..R..R\n.RMRMR\nRRRRR.\n.R.RR.", x, y + 3)      # estampado
    for px, py in ((0, -2), (1, 0), (2, 2), (5, -1), (4, 1), (3, 3), (3, 4)): c.dot(x + px + 1, y + py, "M")

def arm(c, sh, el, fi, far):
    c.limb(sh, el, 2.3, 2.0, "LSs", far); c.limb(el, fi, 2.0, 1.5, "LSs", far)
    m = (sh[0] + (el[0] - sh[0]) * .5, sh[1] + (el[1] - sh[1]) * .5)
    c.limb(sh, m, 3.0, 2.8, "tTu", far)
    c.stamp(FIST, fi[0] - 2, fi[1] - 2, far)

def pose(hip=(13, 33), sh=(13, 17), head=(4, 0), fk=(9, 41), fa=(9, 47), nk=(15, 42), na=(15, 48),
         fs="flat", ns="flat", fe=(5, 27), ff=(3, 20), ne=(17, 27), nf=(8, 23), hurt=False, front=False):
    c = Cel(); add = lambda p, dx, dy: (p[0] + dx, p[1] + dy)
    c.use("brazo-lejano"); arm(c, add(sh, -4, 2), fe, ff, True)
    c.use("pierna-lejana"); leg(c, add(hip, -2, 0), fk, fa, fs, True)
    c.use("pierna-cercana"); leg(c, add(hip, 1.4, 0), nk, na, ns, False)
    c.use("cuello")
    c.limb(add(sh, -.5, -3), add(sh, -.5, -1), 2.6, 2.6, "Sms")
    c.use("camiseta"); torso(c, sh, hip)
    c.use("cabeza"); c.stamp(HEAD_HURT if hurt else HEAD, *head)
    c.use("brazo-cercano"); arm(c, add(sh, 3, 2), ne, nf, False)
    at = lambda p, dx=0, dy=0: (round(p[0]) + OX + dx, round(p[1]) + OY + dy)
    c.marks = {"sockets": {"puno-lejano": at(ff), "puno-cercano": at(nf)},
               "contacts": {n: at(a, -1, 3) for n, a, t in (("pie-lejano", fa, fs), ("pie-cercano", na, ns)) if t in ("flat", "toe") and a[1] >= 47},
               "foot": at(na)}
    return c

def bob(d, **k):
    return pose(hip=(13, 33 + d), sh=(13, 17 + d), head=(4, d), fk=(9 - d, 41), nk=(15 - d, 42), **k)

def build():
    A = {}
    A["idle"] = [bob(0), bob(0, ff=(3, 21), fe=(5, 27)), bob(1, ff=(3, 21), fe=(5, 28), nf=(8, 24), ne=(17, 28)),
                 bob(1, ff=(3, 20), fe=(5, 28), nf=(8, 23), ne=(17, 28))]
    A["walk"] = [
        pose(hip=(12, 34), sh=(12, 18), head=(3, 1), fk=(7, 42), fa=(6, 48), fs="toe", nk=(16, 42), na=(19, 47), ns="heel", fe=(9, 28), ff=(11, 33), ne=(12, 28), nf=(5, 31)),
        pose(hip=(12, 33), sh=(12, 17), head=(3, 0), fk=(11, 42), fa=(11, 48), nk=(11, 41), na=(15, 46), ns="heel", fe=(7, 27), ff=(5, 32), ne=(15, 28), nf=(11, 33)),
        pose(hip=(12, 34), sh=(12, 18), head=(3, 1), fk=(14, 41), fa=(18, 46), fs="heel", nk=(8, 42), na=(6, 48), ns="toe", fe=(4, 27), ff=(2, 31), ne=(18, 27), nf=(17, 33)),
        pose(hip=(12, 33), sh=(12, 17), head=(3, 0), fk=(9, 40), fa=(13, 45), fs="heel", nk=(13, 42), na=(13, 48), fe=(6, 27), ff=(4, 32), ne=(16, 28), nf=(12, 33))]
    A["attack1"] = [
        bob(1, ff=(6, 23), fe=(8, 28), nf=(10, 24), ne=(19, 27)),
        pose(hip=(11, 33), sh=(9, 18), head=(-1, 1), fk=(5, 41), fa=(4, 47), nk=(15, 42), na=(17, 48), fe=(-3, 20), ff=(-13, 19), ne=(14, 27), nf=(5, 24)),
        pose(hip=(12, 33), sh=(11, 17), head=(1, 0), fk=(7, 41), fa=(6, 47), nk=(15, 42), na=(16, 48), fe=(1, 24), ff=(-4, 20), ne=(16, 27), nf=(7, 24))]
    A["hurt"] = [
        pose(hip=(13, 33), sh=(16, 17), head=(9, 1), hurt=True, fe=(8, 26), ff=(5, 30), ne=(20, 26), nf=(14, 29)),
        pose(hip=(14, 34), sh=(18, 19), head=(12, 3), hurt=True, fk=(8, 41), fe=(9, 26), ff=(3, 26), nk=(16, 42), ne=(23, 27), nf=(18, 32))]
    down = pose(hip=(13, 33), sh=(13, 17), head=(4, 0), hurt=True, fe=(6, 26), ff=(6, 32), ne=(15, 27), nf=(15, 34), fa=(10, 47), na=(15, 47))
    lying = Cel(); box = down.flat().getbbox()                     # tumbado: la pose de pie girada 90 grados, capa a capa
    for n, im in down.layers.items():
        body = im.crop(box).transpose(Image.Transpose.ROTATE_270)
        lying.layers[n].paste(body, (48 - body.width // 2, FH - body.height))
    fall = pose(hip=(15, 37), sh=(24, 24), head=(19, 9), hurt=True, fk=(8, 41), fa=(5, 47), fs="toe", nk=(12, 44), na=(12, 48), ns="toe", fe=(15, 27), ff=(9, 22), ne=(31, 32), nf=(33, 40))
    A["dead"] = [fall, lying]
    # segundo golpe: cruzado con el brazo cercano, girando el tronco
    A["attack2"] = [
        pose(hip=(14, 34), sh=(15, 18), head=(6, 1), fk=(9, 41), nk=(16, 42), na=(16, 48), fe=(6, 27), ff=(4, 21), ne=(24, 25), nf=(20, 20)),
        pose(hip=(11, 34), sh=(7, 19), head=(-2, 2), fk=(4, 42), fa=(4, 48), nk=(14, 42), na=(18, 47), ns="heel", fe=(1, 28), ff=(3, 23), ne=(0, 21), nf=(-12, 21)),
        pose(hip=(12, 33), sh=(11, 17), head=(2, 0), fk=(7, 41), fa=(6, 47), nk=(15, 42), na=(16, 48), fe=(3, 27), ff=(1, 20), ne=(12, 26), nf=(2, 23))]
    # tercer golpe: patada frontal, recoge la rodilla antes de estirar
    A["attack3"] = [
        pose(hip=(12, 34), sh=(12, 18), head=(3, 1), fk=(9, 42), fa=(10, 48), nk=(14, 42), na=(18, 47), ns="heel", fe=(5, 27), ff=(2, 21), ne=(16, 28), nf=(8, 24)),
        pose(hip=(13, 33), sh=(15, 17), head=(7, 0), fk=(12, 41), fa=(13, 48), nk=(5, 32), na=(8, 40), ns="toe", fe=(8, 27), ff=(5, 21), ne=(20, 27), nf=(13, 23)),
        pose(hip=(12, 33), sh=(18, 18), head=(11, 1), fk=(13, 41), fa=(14, 48), nk=(2, 29), na=(-9, 27), ns="kick", fe=(11, 27), ff=(7, 22), ne=(25, 27), nf=(26, 34)),
        pose(hip=(12, 33), sh=(14, 17), head=(5, 0), fk=(12, 41), fa=(13, 48), nk=(5, 36), na=(4, 45), ns="toe", fe=(7, 27), ff=(4, 21), ne=(19, 27), nf=(11, 23))]
    # salto: impulso, subida, rodillas recogidas y caida (este se mantiene al bajar)
    A["jump"] = [
        pose(hip=(14, 38), sh=(12, 23), head=(3, 6), fk=(7, 43), fa=(9, 47), nk=(13, 44), na=(15, 48), fe=(9, 32), ff=(13, 36), ne=(20, 31), nf=(22, 37)),
        pose(hip=(13, 32), sh=(12, 16), head=(3, -1), fk=(10, 40), fa=(13, 46), fs="heel", nk=(15, 40), na=(18, 46), ns="heel", fe=(4, 20), ff=(-1, 14), ne=(13, 26), nf=(5, 21)),
        pose(hip=(13, 32), sh=(12, 17), head=(3, 0), fk=(5, 36), fa=(8, 43), fs="toe", nk=(9, 38), na=(14, 44), ns="heel", fe=(3, 24), ff=(-2, 19), ne=(17, 27), nf=(10, 23)),
        pose(hip=(13, 33), sh=(13, 17), head=(4, 0), fk=(8, 40), fa=(6, 46), fs="toe", nk=(16, 40), na=(17, 47), ns="toe", fe=(4, 22), ff=(-3, 18), ne=(22, 23), nf=(26, 17))]
    return A

MS = {"idle": 167, "walk": 125, "attack1": 100, "hurt": 200, "dead": 150, "attack2": 100, "attack3": 100, "jump": 110}
IMPACT = {"attack1": (1, "puno-lejano"), "attack2": (1, "puno-cercano"), "attack3": (2, "pie")}   # tiempos que usa fighter.gd

def drawing(clip, cels):
    d = Drawing(FW, FH, count=len(cels), ms=MS[clip], pivot=(48, 62), clip=clip, loop=clip in ("idle", "walk"))
    for n in LAYERS: d.add_layer(n)
    d.layers = [a for a in d.layers if a.name != "ink"]
    for i, c in enumerate(cels):
        for n in LAYERS: d.layer(n).images[i] = c.layers[n]
        d.frames[i].sockets = c.marks.get("sockets", {}); d.frames[i].contacts = c.marks.get("contacts", {})
    if clip in IMPACT:
        i, part = IMPACT[clip]; x, y = cels[i].marks["foot"] if part == "pie" else d.frames[i].sockets[part]
        d.frames[i].events = ["impacto"]; d.frames[i].boxes = {"golpe": (x - 6, y - 6, 6, 9) if part == "pie" else (x - 3, y - 3, 6, 6)}
    return d

BG = (104, 122, 138, 255)
def strip(fr):
    s = Image.new("RGBA", (24 * len(fr), 52))
    for i, f in enumerate(fr): s.paste(f.crop((OX, OY, OX + 24, OY + 52)), (24 * i, 0))
    return s

if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); D = {n: drawing(n, c) for n, c in build().items()}
    for n, d in D.items(): d.save(out / "editable" / n)
    A = {n: [d.flatten(i) for i in range(d.count)] for n, d in D.items()}      # todo sale ya de Wet Pixels
    sheet = Image.new("RGBA", (FW * 4, FH * len(A)))
    for r, fr in enumerate(A.values()):
        for i, f in enumerate(fr): sheet.paste(f, (i * FW, r * FH))
    sheet.save(out / "player_mitiko.png")
    for n in ("idle", "walk"): strip(A[n]).save(out / f"mitiko_{n}_24x52.png")
    for n in ("idle", "walk"):
        for i, f in enumerate(A[n]):
            b = f.getbbox()
            if b[0] < OX or b[2] > OX + 24 or b[1] < OY: print("FUERA de 24x52:", n, i, (b[0] - OX, b[1] - OY, b[2] - OX, b[3] - OY))
    v = Image.new("RGBA", sheet.size, BG); v.alpha_composite(sheet); v.resize((FW * 16, FH * 4 * len(A)), 0).save(out / "vista.png")
    seq = [(f, 167) for f in A["idle"] * 2] + [(f, 125) for f in A["walk"] * 3] + [(f, d) for f, d in zip(A["attack1"] + A["attack2"] + A["attack3"], (90, 130, 90, 90, 140, 90, 80, 90, 190, 110))] + [(A["idle"][0], 250)]
    def up(f, z):
        o = Image.new("RGBA", (FW, FH + 24)); o.alpha_composite(f, (0, 24 - z)); return o
    seq += [("salto", up(A["jump"][k], z), 70) for k, z in ((0, 0), (1, 9), (1, 16), (2, 21), (2, 24), (3, 22), (3, 17), (3, 9), (0, 0))]
    seq += [(f, 180) for f in A["hurt"]] + [(A["dead"][0], 160), (A["dead"][1], 900)]
    seq = [(q[1], q[2]) if len(q) == 3 else (up(q[0], 0), q[1]) for q in seq]; g = []
    for f, _ in seq:
        b = Image.new("RGBA", f.size, BG); b.alpha_composite(f); g.append(b.resize((f.width * 5, f.height * 5), 0).convert("RGB"))
    pal = v.convert("RGB").quantize(64); g = [x.quantize(palette=pal, dither=0) for x in g]
    g[0].save(out / "mitiko.gif", save_all=True, append_images=g[1:], duration=[d for _, d in seq], loop=0)
