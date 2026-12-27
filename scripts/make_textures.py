"""Builds the Emberbell Hollow texture set (power-of-two PNG: _d diffuse, _n normal, _s specular, _r roughness).
Usage: python make_textures.py <poly_haven_source_dir> <output_dir>
Photographic sources are Poly Haven scans (CC0); everything else is generated here."""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7); random.seed(7)
load = lambda n, s: np.asarray(Image.open(f'{SRC}/{n}_{s}.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS), np.float32) / 255
def save(n, s, a):
    a = np.clip(a, 0, 1)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    Image.fromarray((a * 255).astype(np.uint8)).save(f'{OUT}/ebh_{n}_{s}.png', optimize=True)
def spec(n, rough, gain=1.0):
    r = rough if rough.ndim == 2 else rough.mean(2)
    save(n, 'r', r); g = np.clip((1 - r) * gain, 0, 1); save(n, 's', np.stack([g, np.clip(1 - r, 0, 1), g], 2))

def graded(name, src, dark, mid, light, keep=.25, contrast=1.0, rough=(0, 1), gain=.6):
    """Re-grade a scan through a 3-stop ramp driven by its luminance; 'keep' retains original chroma."""
    d = load(src, 'd'); l = d @ np.array([.3, .59, .11], np.float32)
    lo, hi = np.percentile(l, [2, 98]); t = np.clip((l - lo) / (hi - lo + 1e-6), 0, 1)
    t = np.clip((t - .5) * contrast + .5, 0, 1)[..., None]
    dark, mid, light = (np.array(c, np.float32) for c in (dark, mid, light))
    ramp = np.where(t < .5, dark + (mid - dark) * t * 2, mid + (light - mid) * (t - .5) * 2)
    chroma = d / (l[..., None] + 1e-3)
    save(name, 'd', ramp * (1 - keep + keep * chroma)); save(name, 'n', load(src, 'n'))
    r = load(src, 'r').mean(2); spec(name, rough[0] + (rough[1] - rough[0]) * r, gain)

graded('rock_int', 'rock_face_03', (.10, .09, .10), (.27, .25, .25), (.50, .46, .42), .25)
graded('rock_ext', 'rock_face', (.08, .09, .11), (.22, .24, .28), (.46, .49, .54), .12, 1.1)
graded('basalt', 'dark_rock_02', (.07, .075, .095), (.17, .18, .215), (.36, .37, .41), .15, 1.0, (.1, .8), .8)
graded('snow', 'snow_02', (.70, .77, .88), (.88, .92, .97), (.97, .98, 1.0), .1, 1, (.35, .75), .5)
graded('ice', 'snow_field_aerial', (.28, .47, .62), (.52, .72, .84), (.86, .95, 1.0), .1, 1, (.03, .3), 1)
graded('flagstone', 'marble_01', (.10, .09, .095), (.30, .27, .26), (.44, .39, .35), .2, 1, (.2, .85), .8)
graded('masonry', 'rock_wall_10', (.05, .05, .06), (.27, .25, .24), (.55, .50, .45), .25)
graded('planks', 'old_wood_floor', (.09, .05, .035), (.27, .155, .09), (.48, .31, .19), .2, 1, (.15, .8), .8)
graded('timber', 'rough_wood', (.07, .04, .03), (.28, .165, .10), (.50, .33, .21), .15)
graded('copper', 'rust_coarse_01', (.30, .10, .05), (.72, .33, .17), (.98, .62, .40), .1, 1, (.1, .55), 1)
graded('verdigris', 'metal_plate_02', (.33, .16, .09), (.20, .43, .40), (.45, .70, .62), .1, 1, (.25, .8), .8)
graded('iron', 'metal_plate_02', (.05, .05, .055), (.15, .15, .16), (.30, .29, .29), .15, 1, (.15, .7), .9)
graded('brass', 'rust_coarse_01', (.36, .22, .07), (.76, .54, .20), (.98, .82, .48), .05, 1, (.08, .45), 1)
graded('leather', 'brown_leather', (.13, .04, .09), (.30, .10, .19), (.46, .20, .30), .05, 1, (.1, .8), .9)
graded('cloth', 'quatrefoil_jacquard_fabric', (.60, .58, .55), (.80, .78, .74), (.95, .93, .90), 0, 1, (.6, 1), .3)

N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N
def weave(a, amt=.10):
    w = .5 + .25 * np.sin(xx * N * math.pi / 2) + .25 * np.sin(yy * N * math.pi / 2)
    n = np.asarray(Image.fromarray((rng.random((128, 128)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255
    return a * (1 - amt + amt * w[..., None]) * (.82 + .36 * n[..., None])
# --- hall rug: concentric bands with ringed-bell scallops
r = np.hypot(xx - .5, yy - .5) * 2; th = np.arctan2(yy - .5, xx - .5)
pal = {k: np.array(v) for k, v in dict(plum=(.24, .06, .15), cream=(.80, .70, .52), teal=(.08, .30, .31), gold=(.75, .47, .13), rust=(.52, .17, .07)).items()}
rug = np.zeros((N, N, 3)) + pal['plum']
for a, b, c in ((.93, 1.5, 'gold'), (.86, .93, 'teal'), (.84, .86, 'cream'), (.52, .55, 'cream'), (.0, .52, 'teal'), (.0, .16, 'gold'), (.0, .12, 'plum')):
    rug[(r >= a) & (r < b)] = pal[c]
pet = .33 + .13 * np.abs(np.cos(th * 5)); rug[(r > .17) & (r < pet)] = pal['rust']; rug[(r > pet) & (r < pet + .018)] = pal['cream']
sc = .69 + .10 * np.cos(th * 16); rug[(np.abs(r - sc) < .016) & (r > .55)] = pal['cream']
dots = (np.cos(th * 16) < -.8) & (np.abs(r - .74) < .025); rug[dots] = pal['gold']
save('rug', 'd', weave(rug))
# --- patchwork quilt
q = np.zeros((N, N, 3)); cols = list(pal.values())
for i in range(8):
    for j in range(8):
        c, c2 = random.sample(cols, 2); u, v = xx[i*128:i*128+128, j*128:j*128+128] * 8 % 1, yy[i*128:i*128+128, j*128:j*128+128] * 8 % 1
        m = [(u + v) % .34 < .17, np.hypot(u - .5, v - .5) < .3, (u * 5).astype(int) % 2 == 0, u > v][random.randrange(4)]
        cell = np.where(m[..., None], c, c2 * .8 + .12); st = (np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) < .03); cell[st] *= .45; q[i*128:i*128+128, j*128:j*128+128] = cell
save('quilt', 'd', weave(q))
for n in ('rug', 'quilt'): save(n, 'n', load('quatrefoil_jacquard_fabric', 'n')); spec(n, np.full((64, 64), .92), .3)
# --- 16 book spines
im = Image.new('RGB', (1024, 512)); d = ImageDraw.Draw(im)
for i in range(16):
    c = tuple(int(v * 255 * random.uniform(.6, 1.15)) for v in random.choice([pal['plum'], pal['teal'], pal['rust'], pal['cream'] * .7, np.array((.10, .13, .20)), np.array((.22, .15, .09))]))
    x = i * 64; d.rectangle((x, 0, x + 63, 511), fill=c); g = (200, 150, 62)
    for y in random.sample([30, 44, 90, 380, 420, 470, 484], 4): d.rectangle((x, y, x + 63, y + random.choice([3, 6])), fill=g)
    y0 = random.randint(120, 180); d.rectangle((x + 12, y0, x + 51, y0 + 130), outline=g, width=2)
    for k in range(5): d.line((x + 20, y0 + 20 + k * 22, x + 44, y0 + 20 + k * 22), fill=g, width=3)
    for e in range(8): d.line((x + e, 0, x + e, 511), fill=tuple(int(v * (.5 + e / 16)) for v in c)); d.line((x + 63 - e, 0, x + 63 - e, 511), fill=tuple(int(v * (.5 + e / 16)) for v in c))
a = np.asarray(im, np.float32) / 255 * (.85 + .3 * rng.random((512, 1024, 1))); save('books', 'd', a)
# --- fir branch + garland strip + frosted fir (alpha)
def needles(w, h, paths, dens, frost, seed):
    random.seed(seed); im = Image.new('RGBA', (w, h), (18, 40, 26, 0)); d = ImageDraw.Draw(im)
    for depth in range(3):
        for p, L in paths:
            for (x0, y0), (x1, y1) in zip(p, p[1:]):
                n = max(2, int(math.hypot(x1 - x0, y1 - y0) / dens)); base = math.atan2(y1 - y0, x1 - x0)
                for k in range(n):
                    t = k / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    a = base + random.choice([-1, 1]) * random.uniform(.35, 1.15); l = L * random.uniform(.6, 1.1)
                    s = (.45, .75, 1.05)[depth] * random.uniform(.8, 1.2); c = [int(34 * s), int(82 * s), int(50 * s)]
                    if frost and depth and random.random() < .62: c = [int(200 + 40 * random.random())] * 2 + [250]
                    for ox in (0, w, -w) if w == 1024 and h == 256 else (0,):
                        d.line((x + ox, y, x + ox + math.cos(a) * l, y + math.sin(a) * l), fill=(*c, 255), width=3 if depth < 2 else 2)
    return im
def branch():
    ps = [([(256, 505), (256, 20)], 30)]
    for i in range(11):
        y = 470 - i * 41; s = 215 * (1 - i / 12) + 14
        for sg in (-1, 1): ps.append(([(256, y), (256 + sg * s * .6, y - 40), (256 + sg * s, y - 62)], 21))
    return ps
for n, fr in (('fir', 0), ('fir_snow', 1)): needles(512, 512, branch(), 3.2, fr, 3).save(f'{OUT}/ebh_{n}_d.png')
needles(1024, 256, [([(x, 128 + 22 * math.sin(x / 1024 * 12.566 + ph)) for x in range(0, 1025, 32)], 82) for ph in (0, 2, 4)], 2.0, 0, 5).save(f'{OUT}/ebh_garland_d.png')
# --- flame card, embers, dial, sketches
fx, fy = np.meshgrid(np.linspace(-1, 1, 512), np.linspace(0, 1, 512)); up = 1 - fy; A = np.zeros((512, 512))
for cx, h, w, ph in ((0, .95, .34, 0), (-.45, .66, .24, 1.7), (.42, .72, .25, 3.1), (-.2, .8, .2, 4), (.22, .6, .2, 5)):
    c = cx + .10 * np.sin(up * 9 + ph) * up; ww = w * np.sqrt(np.clip(up + .08, 0, 1)) * np.clip(1 - up / h, 0, 1) ** .75 * 1.5
    A = np.maximum(A, np.clip((ww - np.abs(fx - c)) / .12, 0, 1))
heat = np.clip(A * (1.15 - .75 * up), 0, 1)[..., None]
C = np.where(heat < .5, np.array([.85, .13, .01]) + (np.array([1, .48, .06]) - np.array([.85, .13, .01])) * heat * 2, np.array([1, .48, .06]) + (np.array([1, .86, .45]) - np.array([1, .48, .06])) * (heat - .5) * 2)
Image.fromarray((np.dstack([C, A ** .8]) * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/ebh_flame_d.png')
l = load('dark_rock_02', 'd').mean(2); l = (l - l.min()) / np.ptp(l); nn = np.asarray(Image.fromarray((rng.random((24, 24)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255
e = np.clip((nn - .35) * 2.2, 0, 1)[..., None]; save('ember', 'd', (np.array([.05, .03, .03]) * (1 - e) + np.array([1, .27, .03]) * e) * (.6 + .5 * l[..., None]))
im = Image.new('RGB', (512, 512), (214, 196, 158)); d = ImageDraw.Draw(im); d.ellipse((6, 6, 505, 505), outline=(60, 34, 22), width=14); d.ellipse((60, 60, 451, 451), outline=(120, 40, 30), width=4)
for h in range(12):
    a = h * math.pi / 6; p = lambda q: (256 + math.sin(a) * q, 256 - math.cos(a) * q); d.line((*p(170), *p(218)), fill=(45, 26, 20), width=16 if h % 3 == 0 else 7)
for a, q, w in ((5.9, 120, 14), (.35, 178, 8)): d.line((256, 256, 256 + math.sin(a) * q, 256 - math.cos(a) * q), fill=(30, 20, 20), width=w)
d.ellipse((238, 238, 274, 274), fill=(150, 90, 30)); im.save(f'{OUT}/ebh_dial_d.png')
im = Image.new('RGB', (1024, 512)); d = ImageDraw.Draw(im)   # 4x2 framed drawings: bells, peaks, moons, music-less diagrams
for i in range(8):
    x, y = i % 4 * 256, i // 4 * 256; b = [(206, 188, 150), (52, 66, 82), (190, 170, 140), (70, 38, 52)][i % 4]; d.rectangle((x, y, x + 255, y + 255), fill=b); ink = (60, 36, 26) if sum(b) > 400 else (222, 190, 130)
    if i % 2 == 0:
        s = random.uniform(.7, 1); pts = [(-14, -80), (-46, -58), (-52, 0), (-66, 44), (-92, 74), (92, 74), (66, 44), (52, 0), (46, -58), (14, -80)]
        d.line([(x + 128 + px * s, y + 128 + py * s) for px, py in pts + pts[:1]], fill=ink, width=5); d.ellipse((x + 118, y + 196, x + 138, y + 216), fill=ink); d.line((x + 20, y + 230, x + 236, y + 230), fill=ink, width=2)
    else:
        d.polygon([(x + 10, y + 220), (x + 90, y + 90), (x + 130, y + 150), (x + 180, y + 60), (x + 246, y + 220)], fill=tuple(int(v * .6) for v in ink)); d.ellipse((x + 40, y + 34, x + 78, y + 72), fill=ink)
im.save(f'{OUT}/ebh_pictures_d.png')
# --- colour swatches: one cell per flat paint colour (order is mirrored in build script PALETTE)
sw = [(.42,.05,.06),(.10,.29,.30),(.80,.72,.56),(.78,.48,.12),(.27,.08,.18),(.09,.11,.17),(.88,.87,.84),(.05,.05,.055),(.20,.11,.06),(.45,.27,.14),(.13,.24,.14),(.55,.24,.10),(.45,.60,.62),(.62,.40,.44),(.33,.33,.35),(.72,.62,.20)]
im = Image.new('RGB', (256, 256))
for i, c in enumerate(sw): im.paste(tuple(int(v * 255) for v in c), (i % 4 * 64, i // 4 * 64, i % 4 * 64 + 64, i // 4 * 64 + 64))
im.save(f'{OUT}/ebh_swatch_d.png')
gl = [(1,.62,.24),(1,.16,.08),(.20,.85,.45),(.25,.55,1)]; im = Image.new('RGB', (128, 128))
for i, c in enumerate(gl): im.paste(tuple(int(v * 255) for v in c), (i % 2 * 64, i // 2 * 64, i % 2 * 64 + 64, i // 2 * 64 + 64))
im.save(f'{OUT}/ebh_glow_d.png')
save('gloss', 's', np.full((64, 64), .8)); save('dull', 's', np.full((64, 64), .12))
print(len(os.listdir(OUT)), 'textures')
