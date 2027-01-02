"""Genera el escenario de Wet Pixels que dibuja la calle y a los luchadores (res://wet_pixels).
Uso, desde la raiz del juego y con Godot cerrado:  python tools/make_wet_stage.py
Hay que repetirlo si cambian la calle, player_mitiko.png, enemy.png o boss_brute.png.
Necesita Wet Pixels 0.2.0 en .claude/skills/pixel. Las luces se ajustan en scripts/background.gd (LIGHTS)."""
import json, os, runpy, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
SKILL = os.path.join(ROOT, '.claude', 'skills', 'pixel', 'scripts')
if not os.path.isdir(SKILL): sys.exit('Falta Wet Pixels en .claude/skills/pixel')
W, H, SY = 1280, 224, 118
OUT = tempfile.mkdtemp(prefix='calle_')
u8 = lambda a: (np.clip(a, 0, 1) * 255).round().astype(np.uint8)
def save(a, name): Image.fromarray(u8(a) if a.dtype != np.uint8 else a).save(os.path.join(OUT, name))

# ---------- la calle sin iluminar, separada en piezas (reutiliza el dibujo de make_rain_night.py) ----------
argv, sys.argv = sys.argv, ['make_rain_night.py', tempfile.mkdtemp(), '--abandonada']
G = runpy.run_path(os.path.join(ROOT, 'tools', 'make_rain_night.py')); sys.argv = argv
day = np.array(G['day']).astype(np.float32) / 255; sky, neon, emis = G['sky'], G['neon'], G['emis']
tubo, luz = neon.max(2) > 0, emis.max(2) > 0
paint = day.copy(); paint[luz] = emis[luz]; paint[tubo] = neon[tubo]
# mapas de respuesta: rojo = brillo, verde = luz propia, azul = cuanto se moja
resp = np.zeros_like(day); resp[..., 0] = .12; resp[..., 2] = .55; resp[luz] = (.1, .55, 0); resp[tubo] = (0, 1, 0)
suelo = np.zeros_like(day); suelo[..., 0] = .35; suelo[..., 2] = np.clip(G['water'], 0, 1)
cielo = np.zeros((SY, W, 3)); cielo[..., 1] = .85
save(G['skyc'][:SY], 'cielo.png'); save(cielo, 'cielo_r.png')
save(np.dstack([u8(paint), np.where(sky, 0, 255).astype(np.uint8)])[:SY], 'fachada.png'); save(resp[:SY], 'fachada_r.png')
save(day[SY:], 'suelo.png'); save(suelo[SY:], 'suelo_r.png')
halo = G['blur'](neon, 2.2) * 1.5 + G['blur'](neon, 7) * 1.8                 # resplandor de los tubos (capa 2D)
farola = Image.new('RGBA', (14, 116)); q = ImageDraw.Draw(farola); INK, ED = (52, 44, 66), (96, 84, 120)
q.rectangle([6, 17, 7, 113], fill=INK); q.line([6, 19, 6, 111], fill=ED)
for a, b, w in ((109, 115, 4), (105, 109, 2), (75, 77, 2), (27, 29, 2)): q.rectangle([6 - w, a, 7 + w, b], fill=INK)
q.rectangle([5, 0, 8, 1], fill=INK); q.rectangle([3, 2, 10, 3], fill=INK); q.rectangle([1, 4, 12, 5], fill=INK)
q.polygon([(1, 6), (12, 6), (9, 16), (4, 16)], fill=(255, 200, 112)); q.rectangle([5, 7, 8, 13], fill=(255, 244, 204))
q.line([1, 6, 4, 16], fill=INK); q.line([12, 6, 9, 16], fill=INK); q.rectangle([4, 16, 9, 18], fill=INK)
farola.save(os.path.join(OUT, 'farola.png'))

# trastos de la acera (tools/street_decay.py), llama de los bidones y lata que rueda
D = sys.modules['street_decay']; G['trastos'].save(os.path.join(OUT, 'trastos.png'))
D.flames().save(os.path.join(OUT, 'fuego.png')); shutil.copy('assets/sprites/can_roll.png', os.path.join(OUT, 'lata.png'))

# ---------- plan del escenario ----------
actores = [{'name': 'fachada', 'source': 'fachada.png', 'cell': [W, SY], 'pivot': [W // 2, SY], 'at': [W // 2, SY + 1], 'response': 'fachada_r.png', 'casts': False}]
for i, lx in enumerate(G['LAMPS']):
    actores.append({'name': f'farola-{i}', 'source': 'farola.png', 'cell': [14, 116], 'pivot': [7, 116], 'at': [lx + 1, 132], 'material': 'metal', 'inks': {'#ffc870': 'light', '#fff4cc': 'light'}})
actores.append({'name': 'trastos', 'source': 'trastos.png', 'cell': [W, D.TR_H], 'pivot': [W // 2, D.TR_H], 'at': [W // 2, D.TR_Y], 'material': [.15, .06, .6]})
for i, x in enumerate(D.FIRES):
    actores.append({'name': f'fuego-{i}', 'source': 'fuego.png', 'cell': [12, 40], 'count': 6, 'pivot': [6, 40], 'ms': 90, 'loop': True,
                    'at': [x + 6, D.TR_Y + 1], 'material': 'light', 'casts': False})
actores.append({'name': 'lata', 'source': 'lata.png', 'cell': [13, 6], 'count': 8, 'pivot': [6, 6], 'ms': 100, 'loop': False, 'at': [-340, 170], 'material': [.5, .15, .6]})
def hoja(nombre, png, cw, ch, px, py, n=1):
    """Un luchador con todas sus poses; el juego elige la pose por numero de fotograma (100 ms cada una)."""
    im = Image.open(f'assets/sprites/{png}').convert('RGBA'); im.save(os.path.join(OUT, png))
    for i in range(n):
        actores.append({'name': nombre + (f'-{i}' if n > 1 else ''), 'source': png, 'cell': [cw, ch], 'count': (im.width // cw) * (im.height // ch), 'pivot': [px, py],
                        'ms': 100, 'loop': False, 'at': [-300 - 10 * i, 170], 'material': [.12, .34, .6]})   # algo de luz propia para que se lean
hoja('mitiko', 'player_mitiko.png', 96, 63, 48, 62); hoja('punk', 'enemy.png', 96, 63, 48, 62, 5); hoja('bruto', 'boss_brute.png', 128, 85, 64, 83)
plan = {'size': [W, H], 'horizon': SY, 'hour': 23, 'rain': .75, 'wet': 1, 'wind': .15, 'mist': .12,
        'backdrop': {'source': 'cielo.png', 'distant': True, 'response': 'cielo_r.png'}, 'ground': {'source': 'suelo.png', 'response': 'suelo_r.png'},
        'actors': actores, 'bounce': 1, 'shadows': True, 'reflections': True,
        'environment': {'sun_energy': .3, 'sky_energy': [.72, .58, 1.45], 'bounces': 2},
        'lights': [{'name': f'luz-{i}', 'at': [160, 130], 'height': 60, 'color': '#ffffff', 'power': 0, 'range': 90, 'glow': 0} for i in range(8)]}
json.dump(plan, open(os.path.join(OUT, 'calle.json'), 'w'), indent=1)
r = subprocess.run([sys.executable, '-B', '-m', 'wet_pixels', 'godot', 'sync-stage', 'calle', 'calle.json', '--project', ROOT],
                   cwd=OUT, env={**os.environ, 'PYTHONPATH': SKILL}, capture_output=True, text=True)
if r.returncode: sys.exit(r.stdout + r.stderr)
Image.fromarray(u8(halo)).save('wet_pixels/halo.png')
shutil.rmtree(OUT); print('ok res://wet_pixels/stages/calle')
