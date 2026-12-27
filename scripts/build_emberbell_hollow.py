"""
EMBERBELL HOLLOW - mountain home of a reclusive bell-founder. Original environment, game-ready, 1 unit = 1 m.
Run:  blender -b -P build_emberbell_hollow.py            (or open in Blender's Text Editor and Run Script)
Out:  ../emberbell_hollow.blend     Textures are read from ../textures (rebuild with make_textures.py)
South (-Y) = entrance. Ground floor z=0, gallery z=4.6, crow's nest z=8.2.
"""
import bpy, sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() and os.path.exists(__file__) else bpy.path.abspath('//scripts')
sys.path.insert(0, HERE)
import bpy, math, random
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from ebh_core import *
from ebh_props import PROPS, ln, flame, candle, fir_tree
t0 = time.time(); ROOT = os.path.dirname(HERE); rnd = random.Random(4242)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.name = 'Emberbell_Hollow'
SC.unit_settings.system = 'METRIC'; MAT = make_materials(os.path.join(ROOT, 'textures'))
UP, NEST = 4.6, 8.2                                    # floor levels
KC, FC, BC, LC, PC = (20, -1), (-20, -1), (-14.5, 12.5), (14.5, 12.5), (23.5, 7.5)   # kitchen, foundry, bedroom, library, pantry
RI, RO = (8.6, 7.2), (14.2, 12.7)                      # gallery inner / outer ellipse
# ---------------------------------------------------------------- collections
COLS = {}
for n in ('00_Exterior_Structure', '01_Interior_Shell', '02_Architecture', '03_Hall_Props', '04_Kitchen_Props', '05_Foundry_Props', '06_Bedroom_Props', '07_Library_Props', '08_Nest_Gallery_Props', '09_Exterior_Props', '10_Christmas', '11_Lights', '12_Cameras', '90_Collision'):
    c = bpy.data.collections.new('EBH_' + n); SC.collection.children.link(c); COLS[n[:2]] = c
def obj(name, me, col, xf=None):
    o = bpy.data.objects.new(name, me); COLS[col].objects.link(o)
    if xf is not None: o.matrix_world = xf
    return o
def emit(mb, name, col, xf=None, sharp=38): return obj('EBH_' + name, mb.mesh('EBH_' + name, MAT, sharp), col, xf)
CO = {k: MB() for k in ('interior', 'exterior')}       # collision accumulators; material name = surface type
_cache = {}; _cnt = {}
def place(prop, x, y, z=0, rz=0, s=1, col='03', solid=True, rx=0, ry=0, **kw):
    """Instance a prop: one mesh datablock per variant, so it exports as one .ydr with many entities."""
    key = prop + ''.join(f'_{v}' for v in kw.values())
    if key not in _cache: _cache[key] = PROPS[prop](**kw).mesh('ebh_prop_' + key.replace('.', ''), MAT)
    me = _cache[key]; _cnt[key] = _cnt.get(key, 0) + 1; X = T(x, y, z, rz, s, rx, ry); o = obj(f'ebh_{key}.{_cnt[key]:03d}', me, col, X); o['ebh_prop'] = me.name
    if solid:
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lo, hi = co.min(0), co.max(0); hi[2] = min(hi[2], 2.2 / (s if not hasattr(s, '__len__') else s[2]))
        lo[:2] *= .88; hi[:2] *= .88; box(CO['exterior' if col == '09' else 'interior'], (lo + hi) / 2, hi - lo, 'timber', X)
    return o
# ---------------------------------------------------------------- implicit cave
def room(X, Y, Z, c, z0, rx, ry, h, n, q=2.6):
    r = np.hypot((X - c[0]) / rx, (Y - c[1]) / ry); f = ((r ** q + (np.maximum(Z - z0, 0) / h) ** q) ** (1 / q) - 1) * min(rx, ry, h); return np.maximum(f + n, z0 - .25 - Z)
def tunnel(X, Y, Z, a, b, w, h, n, q=3.2):
    d = np.array(b[:2], float) - a[:2]; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1); zf = a[2] + (b[2] - a[2]) * t
    r = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]) / w; f = ((r ** q + (np.maximum(Z - zf, 0) / h) ** q) ** (1 / q) - 1) * min(w, h); return np.maximum(f + n, zf - .25 - Z)
GROUND = [('r', (0, 0), 0, 13, 11.5, 14, 3.4), ('r', KC, 0, 6, 5.5, 4.9), ('r', FC, 0, 6, 5.5, 5.4), ('r', PC, 0, 2.8, 2.6, 3.1), ('t', (0, -8, 0), (0, -20, 0), 3.5, 8.4), ('t', (11, -.6, 0), (16, -1, 0), 1.9, 3.6), ('t', (-11, -.6, 0), (-16, -1, 0), 1.9, 3.6), ('t', (22.2, 2.5, 0), (23.3, 6.5, 0), 1.25, 2.8)]
UPPER = [('r', BC, UP, 4.6, 4.6, 4.8), ('r', LC, UP, 4.6, 4.6, 5.0), ('t', (-8, 6.5, UP), (-12, 10.2, UP), 1.4, 3.1), ('t', (8, 6.5, UP), (12, 10.2, UP), 1.4, 3.1)]
STAIR2 = ('t', (-20, 4.4, 0), (-18.2, 12.2, UP), 1.05, 2.7)
def prim(p, X, Y, Z, n): return room(X, Y, Z, *p[1:6], n, *p[6:]) if p[0] == 'r' else tunnel(X, Y, Z, *p[1:], n)
def f_in(X, Y, Z):
    n = .75 * fbm(X, Y, Z, .17) + .32 * fbm(X, Y, Z, .62, 2); f = None
    for p in GROUND + UPPER + [STAIR2]: d = prim(p, X, Y, Z, n if p[0] == 'r' else n * .45); f = d if f is None else smin(f, d, .5)
    return f
def fin1(x, y, z): return float(f_in(*(np.array([v], np.float32) for v in (x, y, z)))[0])
def wall(c, a, z, inset=0., spread=0, lim=16):
    """Distance from c along heading a (deg) to the rock face; min over a small spread so wide furniture clears it."""
    s = np.arange(.5, lim, .06, dtype=np.float32); best = lim
    for da in ((0,) if not spread else (-spread, 0, spread)):
        for zz in ((z,) if not spread else (z + .2, z + 1.2, z + 2)):
            x, y = c[0] + s * math.cos(math.radians(a + da)), c[1] + s * math.sin(math.radians(a + da)); h = np.nonzero(f_in(x, y, np.full_like(s, zz)) > -.03)[0]; best = min(best, s[h[0]] if len(h) else lim)
    return best - inset
def wpt(c, a, z, inset=0., spread=0): return pol(wall(c, a, z, inset, spread), a, z, c)
V, Q = surface_nets(f_in, (-28, -21, -1.2), (28, 18.8, 15.4), .42, True); Q = Q[V[Q][:, :, 1].min(1) > -16.75]
cen = V[Q].mean(1); shell_mesh = None
zones = {'hall': np.ones(len(Q), bool)}
for k, m in (('kitchen', cen[:, 0] > 13.9), ('foundry', (cen[:, 0] < -13.9) & (cen[:, 2] < 4.4 + 0 * cen[:, 0]) | (cen[:, 0] < -13.9) & (cen[:, 1] < 6.5)), ('bedroom', (cen[:, 0] < -9.9) & (cen[:, 1] > 6.5)), ('library', (cen[:, 0] > 9.9) & (cen[:, 1] > 6.8) & (cen[:, 2] > 3.9))):
    if k != 'library' and k != 'bedroom': m = m & ~((cen[:, 1] > 6.8) & (cen[:, 2] > 3.9))
    zones[k] = m; zones['hall'] &= ~m
zones['foundry'] &= ~zones['bedroom']; shells = [obj('EBH_shell_' + k, np_mesh('EBH_shell_' + k, V, Q[m], MAT['rock_int'], 3.2), '01') for k, m in zones.items()]
colshell = np_mesh('EBH_COL_shell', V, Q, MAT['rock_int'], 3.2, .22)
print('shell', len(Q) * 2, time.time() - t0)
# ---------------------------------------------------------------- floors
def floor(name, prims, z, mat, extra=None, step=1.0):
    m = MB(); g = np.arange(-28, 28, step)
    X, Y = np.meshgrid(g + step / 2, g + step / 2, indexing='ij'); d = np.min([prim(p, X, Y, np.full_like(X, z + .3), 0) for p in prims], 0); keep = (d < 1.35) & (Y > -16.5)
    if extra is not None: keep &= extra(X, Y)
    t = MATS[mat][0]
    for i, j in np.argwhere(keep): x, y = g[i], g[j]; p = [(x, y, z), (x + step, y, z), (x + step, y + step, z), (x, y + step, z)]; quad(m, p, mat, [(a / t, b / t) for a, b, _ in p])
    CO['interior'].merge(m); return emit(m, name, '02')
floor('floor_ground', GROUND, 0, 'flagstone', lambda X, Y: ~((Y > 6) & (X < -14))); floor('floor_upper', UPPER, UP - .006, 'planks', lambda X, Y: (X / 12.6) ** 2 + (Y / 11.1) ** 2 > 1)
def ell(e, t, z=0): return (e[0] * math.cos(math.radians(t)), e[1] * math.sin(math.radians(t)), z)
def ringslab(m, ei, eo, a0, a1, z0, z1, mat, seg):
    t = MATS[mat][0]; A = ln(a0, a1, seg + 1); V = []; F = []; U = []; L = 0
    for i, a in enumerate(A): V += [ell(ei, a, z0), ell(eo, a, z0), ell(eo, a, z1), ell(ei, a, z1)]
    for i in range(seg):
        l = (Vector(ell(ei, A[i])) - Vector(ell(ei, A[i + 1]))).length * 1.2; w = [0, 2.8, 3.0, 5.8, 6.0]
        for k in range(4): F.append((4*i+k, 4*i+(k+1)%4, 4*i+4+(k+1)%4, 4*i+4+k)); U.append([(L/t, w[k]/t), (L/t, w[k+1]/t), ((L+l)/t, w[k+1]/t), ((L+l)/t, w[k]/t)])
        L += l
    F += [(3, 2, 1, 0), (4*seg, 4*seg+1, 4*seg+2, 4*seg+3)]; U += [[(0, 0), (0, 2), (.1, 2), (.1, 0)]] * 2; m.add(V, F, mat, U)
arch = MB(); ci = CO['interior']
for m_ in (arch, ci): ringslab(m_, RI, RO, 118, 422, UP - .22, UP, 'planks', 56 if m_ is arch else 40); ringslab(m_, (8.9, 7.7), RO, 112, 160, NEST - .2, NEST, 'planks', 14)
for m_ in (arch, ci): box(m_, (0, -13.8, UP - .116), (9, 6.6, .22), 'planks')
def curve(e, a0, a1, z, n): return [ell(e, a, z) for a in ln(a0, a1, n)]
tube(arch, curve((8.55, 7.15), 118, 422, UP - .17, 60), .16, 'timber', 6); tube(arch, curve((8.38, 6.98), 118, 422, UP - .17, 60), .045, 'copper', 5); tube(arch, curve((8.85, 7.65), 112, 160, NEST - .15, 14), .13, 'timber', 6)
# ---------------------------------------------------------------- railings: bell-cut panels between turned posts
_panel = bell_outline(.30, .62)
def rail(m, pts, z_from_pts=True, h=1.02, panels=True, coll='interior'):
    P = [Vector(p) for p in pts]; L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    n = max(1, round(L[-1] / .95)); at = lambda s: next((P[i].lerp(P[i + 1], (s - L[i]) / max(L[i + 1] - L[i], 1e-6)) for i in range(len(P) - 1) if s <= L[i + 1] + 1e-6), P[-1]); S = [at(L[-1] * i / n) for i in range(n + 1)]
    for p in S: lathe(m, [(.05, 0), (.03, .12), (.045, .5), (.028, .9), (.05, h), (.055, h + .05), (.02, h + .16)], 'timber', 6, xf=T(*p))
    up = Vector((0, 0, 1)); tube(m, [p + up * h for p in P], .035, 'copper', 6); tube(m, [p + up * .1 for p in P], .022, 'timber', 5)
    for a, b in zip(S, S[1:]):
        d = b - a; sl = d.z / max(math.hypot(d.x, d.y), 1e-6); X = Matrix.Translation(a.lerp(b, .5) + up * .2) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
        if panels:
            for k in (-.24, .24): plate(m, [(x + k, z + (x + k) * sl) for x, z in _panel], [], .025, 'verdigris', X)
        l = math.hypot(d.x, d.y); V = [(s * l / 2, t * .05, z + s * l / 2 * sl - .2) for z in (0, 1.25) for t in (-1, 1) for s in (-1, 1)]; CO[coll].add(V, [(0,2,3,1), (4,5,7,6), (0,1,5,4), (2,6,7,3), (0,4,6,2), (1,3,7,5)], 'iron', None, X)
RR = (8.72, 7.32); rails = MB()
for a, b in ((118.5, 166.5), (179, 223), (236.5, 361), (373.5, 421.5)): rail(rails, curve(RR, a, b, UP, max(4, int((b - a) / 5))))
for a in (118.5, 421.5): p, q = Vector(ell(RR, a, UP)), Vector(ell((11.6, 10.2), a, UP)); rail(rails, [p, q])
rail(rails, curve((9.0, 7.8), 112.5, 159.5, NEST, 12)); rail(rails, [ell((9.0, 7.8), 112.5, NEST), ell((10.8, 9.5), 112.5, NEST)]); rail(rails, [ell((9.0, 7.8), 159.5, NEST), ell((10.0, 8.7), 159.5, NEST)])
# ---------------------------------------------------------------- helical stair round a basalt core
SX, SY = -4.86, -3.63; NS = 24; RISE = UP / NS; stair = MB(); hel = lambda r, a, dz=0: pol(r, 230 + a, dz + a / 360 * UP, (SX, SY))
for i in range(NS):
    a0, a1 = 230 + 15 * i, 230 + 15 * (i + 1) + 1.5; z = RISE * (i + 1); arcslab(stair, (SX, SY, 0), .4, 1.86, a0, a1, z - .07, z, 'timber', 2); arcslab(stair, (SX, SY, 0), 1.80, 1.92, a0, a1, z - .16, z + .012, 'copper', 2); tube(stair, [pol(.4, a0 + 8, z - .32, (SX, SY)), pol(1.2, a0 + 8, z - .1, (SX, SY))], .035, 'copper', 5)
for i in range(7): x, y, _ = pol(.27 if i else 0, 60 * i, 0, (SX, SY)); hexcol(stair, x, y, .165, 0, (6.9, 5.9, 5.5, 6.3, 5.7, 6.5, 6.05)[i], rot=0)
bell(stair, .3, .48, 'copper', 14, T(SX, SY, 6.9), False); ball(stair, (SX, SY, 7.0), .12, 'glow:warm', 8, 5)
for m_ in (stair, ci): arcslab(m_, (SX, SY, 0), .4, 2.45, 230, 277, UP - .2, UP - .004, 'planks', 5)
rail(rails, [hel(1.84, a, RISE) for a in range(14, 353, 12)], panels=False); rail(rails, [pol(.45, 276, UP, (SX, SY)), pol(2.3, 276, UP, (SX, SY))]); rail(rails, [pol(.45, 231, UP, (SX, SY)), pol(.5, 276, UP, (SX, SY))], panels=False)
for i in range(48): a0, a1 = 7.5 * i, 7.5 * (i + 1); q = [hel(.4, a0, .08), hel(1.9, a0, .08), hel(1.9, a1, .08), hel(.4, a1, .08)]; ci.add(q + [(x, y, z - .15) for x, y, z in q], [(0,1,2,3), (7,6,5,4), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)], 'timber')
cyl(ci, (SX, SY, 0), .42, 6.4, 'basalt', 8)
# nest stair hugging the wall, and the foundry-bedroom back stair
def flight(m, A, w, n, z0, z1, mat, inner=None):
    """n treads along polyline function A(t)->(x,y), with a smooth collision ramp."""
    for i in range(n):
        p, q = Vector((*A(i / n), 0)), Vector((*A((i + 1) / n), 0)); d = (q - p); l = d.length; X = Matrix.Translation(((p + q) / 2)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z'); z = z0 + (z1 - z0) * (i + 1) / n; cbox(m, (0, 0, z - .05), (l + .05, w, .1), mat, .012, X); box(m, (-l / 2, 0, z - .14), (.04, w - .1, .16), 'copper', X)
    k = max(1, n // 3); ZR = lambda t: z0 + (z1 - z0) * t + .05
    for i in range(-1, k + (1 if z1 < NEST else 0)):
        t, u = i / k, (i + 1) / k; f = lambda s: A(s) if 0 <= s <= 1 else tuple(np.array(A(min(max(s, 0), 1))) + (np.array(A(1 if s > 1 else .02)) - np.array(A(.98 if s > 1 else 0))) / .02 * (s - (1 if s > 1 else 0)) * (1 if s > 1 else 1)); p, q = np.array(f(t)), np.array(f(u)); d = (q - p) / np.linalg.norm(q - p); s = np.array((-d[1], d[0])) * w / 2; a, b = ZR(max(t, 0)) if t >= 0 else z0 - .1, ZR(min(u, 1))
        if u > 1: b = z1
        C = [(*(p - s), a), (*(q - s), b), (*(q + s), b), (*(p + s), a)]; ci.add(C + [(x, y, z - .2) for x, y, z in C], [(0,1,2,3), (7,6,5,4), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)], 'timber')
NE = (10.6, 9.3); flight(stair, lambda t: ell(NE, 196 - 36 * t)[:2], 1.05, 19, UP, NEST, 'timber'); rail(rails, [ell((10.08, 8.8), 196 - 36 * t, UP + (NEST - UP) * t + .1) for t in ln(.03, 1, 9)], panels=False)
flight(stair, lambda t: (-19.93 + 1.66 * t, 4.75 + 7.1 * t), 1.5, 24, 0, UP, 'timber')
# ---------------------------------------------------------------- bridge
bz = lambda x: UP + .5 * (1 - (x / 8.6) ** 2)
XS = ln(-8.75, 8.75, 29)
for a, b in zip(XS, XS[1:]):
    s = math.degrees(math.atan2(bz(b) - bz(a), b - a)); X = T((a + b) / 2, .9, (bz(a) + bz(b)) / 2 - .05, 0, 1, 0, -s); box(stair, (0, 0, 0), (b - a - .04, 1.5, .08), 'timber', X); box(ci, (0, 0, -.02), (b - a + .02, 1.6, .12), 'timber', X)
for s in (-1, 1): tube(stair, [(x, .9 + s * .68, bz(x) - .19) for x in XS[::2]], .10, 'timber', 6); rail(rails, [(x, .9 + s * .72, bz(x)) for x in ln(-8.45, 8.45, 15)])
for x in (-5.2, -1.8, 1.8, 5.2):
    for s in (-1, 1): tube(stair, [(x, .9 + s * .76, bz(x) - .1), (x * .8, .9 + s * .3, 12.4)], .016, 'iron', 4)
# ---------------------------------------------------------------- hull ribs, posts, braces
dome = lambda z, k=.95: k * (1 - (z / 14) ** 3.4) ** (1 / 3.4)
for a in range(0, 360, 30): a += 15; tube(stair, [(13 * dome(z) * math.cos(math.radians(a)), 11.5 * dome(z) * math.sin(math.radians(a)), z) for z in (4.5, 6, 7.6, 9.2, 10.6, 11.7, 12.5, 13.0)] , [.2, .19, .18, .17, .16, .15, .14, .13], 'timber', 4)
lathe(stair, [(2.6, 12.55), (3.0, 12.55), (3.0, 12.9), (2.6, 12.9)], 'timber', 20, loop=True, rs=(1.05, .95)); cyl(stair, (0, 0, 12.7), 2.7, .12, 'ice', 20); lathe(stair, [(2.55, 12.6), (2.62, 12.6), (2.62, 12.7), (2.55, 12.7)], 'copper', 20, loop=True, rs=(1.05, .95))
for a in (25, 62, 118, 155, 205, 246, 294, 335):
    x, y, _ = ell((8.75, 7.35), a)
    for i in range(4): p = pol(.24 if i else 0, 120 * i + a, 0, (x, y)); hexcol(stair, p[0], p[1], .23, 0, UP - .55 - (rnd.uniform(.6, 2.9) if i else 0), rot=a)
    lathe(stair, [(.22, UP - .6), (.3, UP - .5), (.42, UP - .24)], 'timber', 6, xf=T(x, y)); lathe(stair, [(.24, UP - .66), (.29, UP - .66), (.29, UP - .56), (.24, UP - .56)], 'copper', 6, xf=T(x, y), loop=True); cyl(ci, (x, y, 0), .42, UP, 'basalt', 6)
    for s in (-1, 1): q = ell((8.62, 7.2), a + s * 9, UP - .26); tube(stair, [(x, y, UP - 1.7), Vector((x, y, UP - .8)).lerp(Vector(q), .45), q], .06, 'timber', 5)
for a in (118, 136, 154): p = ell((8.95, 7.75), a, NEST - .2); q = wpt((0, 0), math.degrees(math.atan2(p[1], p[0])), 6.6, -.1); tube(stair, [q, Vector(q).lerp(Vector(p), .6) + Vector((0, 0, -.35)), p], .09, 'timber', 6)
# ---------------------------------------------------------------- bell-silhouette portals and doors
def portal(m, x, y, z, rz, w, h, hw, top, th=.45, mat='masonry', cm=None):
    X = T(x, y, z, rz); o = bell_outline(w, h); out = [(-hw, -.3), (hw, -.3), (hw, top), (-hw, top)]; hole = [(a, b + .002) for a, b in o]
    plate(m, out, [hole], th, mat, X); plate(cm or ci, out, [hole], th, 'masonry', X)
    for s in (-1, 1): tube(m, [(a, s * (th / 2 + .01), b) for a, b in o], .055, 'copper', 6, xf=X)
    bell(m, .11, .18, 'brass', 10, X @ T(0, -th / 2 - .12, h + .1))
port = MB(); portal(port, 13.75, -.8, 0, 90, 2.5, 3.05, 3.1, 4.7); portal(port, -13.75, -.8, 0, 90, 2.5, 3.05, 3.1, 4.7)
portal(port, -10.35, 8.67, UP, 47, 1.9, 2.65, 2.3, 4.0); portal(port, 10.35, 8.67, UP, -47, 1.9, 2.65, 2.3, 4.0); portal(port, 22.75, 4.5, 0, 15, 1.8, 2.4, 2.2, 3.7)
FY = -16.75; fac = MB(); out = [(-7.6, -.8), (7.6, -.8), (7.6, 11.8), (-7.6, 11.8)]; H1, H2 = bell_outline(3.4, 3.75), [(a, b + UP) for a, b in bell_outline(2.7, 3.1)]
plate(fac, out, [H1, H2], .7, 'masonry', T(0, FY)); plate(ci, out, [H1, H2], .7, 'masonry', T(0, FY))
for o, r in ((H1, .13), (H2, .10)):
    for s in (-1, 1): tube(fac, [(a, s * .36, b) for a, b in o], r, 'copper' if r > .11 else 'timber', 7, xf=T(0, FY))
for s in (-1, 1):
    tube(fac, [(s * 2.5, -.42, 0), (s * 2.35, -.42, 2.6), (s * 2.7, -.42, 4.3), (s * 2.3, -.42, 6.6), (s * 1.0, -.42, 8.9), (0, -.42, 9.3)], .17, 'timber', 4, xf=T(0, FY)); tube(fac, [(s * 4.6, -.4, 0), (s * 4.3, -.4, 4), (s * 3.6, -.4, 7.6), (0, -.4, 10)], .14, 'timber', 4, xf=T(0, FY)); tube(fac, [(s * 2.7, -.42, 4.3), (s * 4.3, -.42, 4.2)], .11, 'timber', 4, xf=T(0, FY))
for m_ in (fac, CO['exterior']): box(m_, (0, -17.95, UP - .12), (4.6, 1.8, .2), 'timber')
[tube(fac, [(s * 1.9, -17.1, 3.1), (s * 1.95, -17.7, 3.7), (s * 1.95, -18.7, UP - .2)], .08, 'timber', 6) for s in (-1, 1)]
rail(rails, [(-2.2, -17.15, UP - .02), (-2.2, -18.75, UP - .02), (2.2, -18.75, UP - .02), (2.2, -17.15, UP - .02)], coll='exterior')
leaf = MB(); hp = [(x + 1.7, z) for x, z in bell_outline(3.3, 3.68) if x <= 0]; hp = [(0.05, 0)] + hp[::-1][:-1] + [(1.7 - .012, 0)] if False else [(p[0], p[1]) for p in hp[::-1]] + [(1.688, 0)] if hp[0][0] < 1 else hp
hp = [(.05, 0), (1.688, 0), (1.688, 3.66)] + [(x + 1.7, z) for x, z in [(-w * 3.3 / 2, z * 3.68) for w, z in ((.12, .995), (.34, .97), (.56, .88), (.69, .74), (.75, .56), (.775, .36), (.83, .19), (.93, .07))]]
plate(leaf, hp, [], .12, 'timber'); [tube(leaf, [(x + (0 if i else 0), s * .07, z) for i, (x, z) in enumerate(hp + hp[:1])], .035, 'copper', 5) for s in (-1, 1)]
for z in (.7, 2.0): [box(leaf, (.95, s * .075, z), (1.25, .03, .12), 'verdigris') for s in (-1, 1)]
[tube(leaf, [(1.52 + .09 * math.cos(t), s * .12, 1.3 + .13 * math.sin(t)) for t in ln(0, TAU, 11)[:-1]], .018, 'brass', 5, True) for s in (-1, 1)]
me = leaf.mesh('ebh_door_main', MAT); obj('EBH_door_main_L', me, '02', T(-1.7, FY + .42, .03, 98)); obj('EBH_door_main_R', me, '02', T(1.7, FY + .42, .03, 180 - 74 + 0) )
emit(arch, 'gallery_floors', '02'); emit(rails, 'railings', '02'); emit(stair, 'stairs_bridge_ribs', '02'); emit(port, 'portals', '02'); emit(fac, 'facade', '02')
# ---------------------------------------------------------------- basalt columns inside
bas = MB()
for a in np.arange(0, 360, 3.1):
    a = float(a); t = math.degrees(math.atan2(math.sin(math.radians(a)) / 11.5, math.cos(math.radians(a)) / 13)) % 360
    if min(abs((a - g + 180) % 360 - 180) - w for g, w in ((357, 12), (183, 12), (270, 19), (90, 8))) < 0: continue
    d = wall((0, 0), a, 1); h = max(.4, 2.0 + 1.9 * vnoise(np.array([a * .16]), np.array([.5]), np.array([.5]))[0] + rnd.uniform(-.4, .4))
    for k in range(2): x, y, _ = pol(d + .15 + .55 * k + rnd.uniform(-.1, .1), a + rnd.uniform(-.8, .8)); hexcol(bas, x, y, .42, -.1, min(h + k * .8, 4.2), rot=rnd.choice((0, 0, 30)), tilt=rnd.uniform(-.15, .15))
gx = 1.02
for i in range(-13, 14):
    for j in range(-13, 14):
        x, y = i * gx * .866, (j + .5 * (i % 2)) * gx; r = math.hypot(x / 13, y / 11.5)
        if r > .84: continue
        zc = 14 * (1 - r ** 3.4) ** (1 / 3.4); n = vnoise(np.array([x * .33 + 9]), np.array([y * .33]), np.array([2.2]))[0]; l = (.2 + 1.9 * max(0, n + .15) + rnd.uniform(0, .5)) * (1 if r > .3 else .6)
        if n < -.15: continue
        hexcol(bas, x, y, .57, zc - .3 - l, zc + 1.2)
emit(bas, 'basalt_interior', '01')
# ---------------------------------------------------------------- bell hearth
HX, HY = 0, 8.7; he = MB(); X = T(HX, HY); lathe(he, [(3.0, 0), (3.0, .22), (2.8, .34)], 'masonry', 24, xf=X); lathe(he, [(2.95, .2), (3.08, .2), (3.08, .3), (2.95, .3)], 'copper', 24, xf=X, loop=True); cyl(ci, (HX, HY, 0), 2.9, .34, 'masonry', 14)
prof = lambda z: float(np.interp(z, [.34, .7, 1.4, 2.4, 3.2, 3.9, 4.25, 4.45], [2.35, 2.12, 1.86, 1.68, 1.56, 1.25, .75, .42])); lo = [.34, .7, 1.4, 2.4]; hi = [2.4, 3.2, 3.9, 4.25, 4.45]
shellp = lambda zs: [(prof(z), z) for z in zs] + [(prof(z) - .14, z) for z in zs[::-1]]
lathe(he, shellp(lo), 'copper', 24, -36, 216, xf=X, loop=True); lathe(he, shellp(hi), 'copper', 32, xf=X, loop=True)
for z, r, m_ in ((2.75, .06, 'brass'), (2.95, .03, 'brass'), (3.85, .05, 'verdigris')): lathe(he, [(prof(z) - .02, z - r), (prof(z) + r, z - r * .6), (prof(z) + r, z + r * .6), (prof(z) - .02, z + r)], m_, 32, xf=X, loop=True)
edge = [pol(prof(z) - .06, -36, z) for z in ln(.34, 2.3, 6)] + [pol(prof(2.4) - .04, -36 - 108 * t, 2.4 + .05 * math.sin(math.pi * t)) for t in ln(0, 1, 12)] + [pol(prof(z) - .06, 216, z) for z in ln(2.3, .34, 6)]; tube(he, edge, .10, 'brass', 8, xf=X)
lathe(he, [(1.9, .34), (1.95, .34), (1.95, 2.3), (1.9, 2.3)], 'iron', 16, -20, 200, xf=X, loop=True, rs=(.86, .86)) 
tube(he, [(0, 0, 4.35), (0, 0, 5.4), (.7, .3, 6.4), (.75, .5, 7.9), (-.35, .5, 9.2), (-.3, .3, 10.6), (.2, .3, 13.4)], .4, 'copper', 14, xf=X)
for p in ((0, 0, 4.75), (.35, .15, 5.9), (.74, .43, 7.2), (.2, .5, 8.55), (-.32, .4, 9.9), (.0, .3, 11.9)): ball(he, p, .47, 'verdigris', 14, 6, X, .22)
cyl(he, (0, -.2, .34), 1.25, .07, 'ember', 16, 1.05, xf=X)
for i, (a, x, y, z) in enumerate(((10, -.1, -.35, .5), (-24, .25, .1, .52), (70, -.15, 0, .7), (35, .15, -.2, .83), (-55, 0, -.1, .95))): lathe(he, [(.13, -.75), (.12, .75)], 'timber', 8, xf=X @ T(x, y, z, a, 1, 90, 0) @ T()); 
for x, y, r, h in ((0, -.1, .85, 1.55), (-.45, .1, .5, 1.05), (.45, -.25, .5, 1.15), (.1, -.5, .45, .8)): flame(he, r, h, 3, X @ T(x, y, .42, 25 * x * 10))
for s in (-1, 1):
    for i, (dx, dy, h) in enumerate(((0, 0, 3.75), (.62, .1, 2.9), (.3, .55, 4.3), (.95, .6, 3.3), (.32, -.5, 2.0), (.9, -.42, 1.3), (1.4, .2, .9))): hexcol(he, s * (2.95 + dx), HY + .1 + dy, .35, 0, h, rot=0); 
    box(ci, (s * 3.5, HY + .2, 1.5), (1.7, 1.5, 3), 'basalt'); bell(he, .2, .33, 'brass', 12, T(s * 2.95, HY + .1, 3.76)); m_ = PROPS['lantern'](); he.merge(m_, T(s * 3.27, HY - .4, 2.0, 0, 1.2))
    he.merge(PROPS['mittens'](), T(s * 1.42, 6.95, 3.62, 0, (1.17, 1, 1)))
box(ci, (0, HY + .6, 1.5), (4.2, 3, 3), 'copper'); emit(he, 'bell_hearth', '03')
# ---------------------------------------------------------------- hall furnishing
so = MB(); sp = [(2.75, .12), (3.72, .12), (3.80, .7), (3.98, .98), (3.93, 1.12), (3.76, 1.14), (3.62, 1.0), (3.52, .56), (3.4, .47), (2.82, .47), (2.72, .40)]
for a0, a1 in ((202, 256), (284, 338)):
    lathe(so, sp, 'leather', 14, a0, a1, xf=T(0, 3), loop=True); tube(so, [pol(3.95, a, 1.13, (0, 3)) for a in ln(a0, a1, 14)], .035, 'copper', 6)
    for e in (a0 + 1.2, a1 - 1.2): o = bell_outline(1.32, .98); plate(so, [(x + 3.33, z + .1) for x, z in o], [], .16, 'leather', T(0, 3, 0, e)); [tube(so, [(x + 3.33, s * .085, z + .1) for x, z in o], .022, 'brass', 5, xf=T(0, 3, 0, e)) for s in (-1, 1)]
    for a in ln(a0 + 4, a1 - 4, 5): lathe(so, [(.03, 0), (.06, .05), (.04, .13)], 'brass', 7, xf=T(*pol(3.2, a, 0, (0, 3))))
    for i, a in enumerate(ln(a0 + 8, a1 - 8, 4)): cbox(so, (0, 0, 0), (.44, .15, .4), ('quilt', 'paint:teal', 'quilt', 'paint:amber')[i], .06, T(*pol(3.42, a, .7, (0, 3)), a - 90, 1, -16, 6 * (i % 2 * 2 - 1)))
    arcslab(ci, (0, 3, 0), 2.8, 3.9, a0, a1, 0, 1.1, 'leather', 6)
emit(so, 'hall_curved_sofa', '03')
def rug(n, x, y, z, r, col, t='rug'):
    m = MB(); N = 28; m.add([(r * math.cos(TAU * i / N), r * math.sin(TAU * i / N), 0) for i in range(N)], [tuple(range(N))], t, [[(.5 + .5 * math.cos(TAU * i / N), .5 + .5 * math.sin(TAU * i / N)) for i in range(N)]], closed=False); lathe(m, [(r - .02, -.02), (r + .06, -.02), (r + .03, .004), (r - .02, .006)], 'paint:mustard', N, loop=True); return emit(m, n, col, T(x, y, z + .022))
rug('rug_hall', 0, 3, 0, 3.1, '03'); rug('rug_bed', BC[0] - .2, BC[1] - .6, UP, 2.3, '06'); rug('rug_library', LC[0], LC[1], UP, 2.4, '07')
place('low_table', 0, 3); place('armchair', *pol(3.7, 24, 0, (0, 3))[:2], rz=-60); place('armchair', *pol(3.7, 154, 0, (0, 3))[:2], rz=60); place('stool', 1.5, 4.9); place('woodpile', 4.6, 8.7, rz=-25); place('gift', -1.6, 5.2, seed=8)
def against(prop, c, a, z, depth, spread=4, col='03', solid=True, dz=0, **kw): x, y, _ = pol(wall(c, a, z, depth, spread), a, 0, c); return place(prop, x, y, z + dz, a - 90, col=col, solid=solid, **kw)
place('carillon', -8.1, 6.7, rz=50); place('stool', -7.0, 5.6)
for i, a in enumerate((17, 24.5, 32, 39.5, 47)): against('bookcase', (0, 0), a, 0, .55, 3, seed=i % 4)
against('ladder', (0, 0), 28, 0, 1.15, 2, solid=False)
for i, a in enumerate((331, 338.5)): against('bookcase', (0, 0), a, 0, .55, 3, seed=(i + 2) % 4)
against('sideboard', (0, 0), 208, 0, .75, 5); against('long_clock', (0, 0), 221, 0, .65, 2); against('suitcases', (0, 0), 231, 0, .75, 2); against('globe', (0, 0), 238, 0, .7, 2); against('trunk', (0, 0), 322, 0, .75, 3); against('suitcases', (0, 0), 313, 0, .8, 2); against('barrel', (0, 0), 305, 0, .7, 1)
against('crate', (0, 0), 163, 0, .9, 2); against('barrel', (0, 0), 169, 0, .8, 1); place('globe', 7.3, 6.3); place('armchair', 8.6, 3.2, rz=-65); place('book_stack', 7.7, 2.7, n=9, seed=4, solid=False); place('book_stack', 9.6, 2.2, n=12, seed=6, solid=False); place('stool', 7.9, 4.2)
for a, p, k in ((248, 'trunk', {}), (290, 'crate', {}), (297, 'suitcases', {}), (156, 'sacks', {})): against(p, (0, 0), a, 0, .85, 2, **k)
place('crate', 5.9, -7.6, rz=20); place('crate', 5.95, -7.55, .66, 41, .85, solid=False); place('barrel', 6.8, -7.0); place('gift', 5.2, -8.1, rz=30, seed=2); place('book_stack', -6.9, -7.2, n=12, seed=6, solid=False); place('globe', -6.3, -7.7)
place('skis', -3.05, -11.4, rz=80); place('crate', 2.55, -13.6, rz=12); place('barrel', 2.7, -14.7); place('trunk', -2.6, -13.2, rz=90)
place('chandelier', .4, -2.6, 12.4, solid=False); x, y, _ = wpt((0, 0), 270 + 0, 9.2); a = 3; place('wall_clock', *wpt((0, 0), a, 7.5, .35), a - 90, solid=False, col='08')
# ---------------------------------------------------------------- kitchen
kt = MB(); K = T(*KC); A0, A1 = -78, 38
arcslab(kt, (*KC, 0), 4.05, 6.4, A0, A1, .08, .88, 'timber', 22); arcslab(kt, (*KC, 0), 3.95, 6.4, A0, A1, .88, .95, 'copper', 22); arcslab(kt, (*KC, 0), 4.15, 6, A0, A1, 0, .1, 'basalt', 12); arcslab(ci, (*KC, 0), 3.95, 6.4, A0, A1, 0, .95, 'timber', 10)
for i, a in enumerate(ln(A0 + 6, A1 - 6, 10)):
    X = T(*pol(4.03, a, 0, KC), a - 90); o = bell_outline(.62, .66); plate(kt, [(x, z + .14) for x, z in o], [], .05, 'verdigris' if i % 3 else 'copper', X); tube(kt, [(x, -.03, z + .14) for x, z in o], .014, 'brass', 5, xf=X); ball(kt, (.0, -.05, .5), .026, 'brass', 7, 4, X)
for z, d in ((1.62, 0), (2.12, .1), (2.62, .3)):
    arcslab(kt, (*KC, 0), 5.02 - d, 6.4, -72, 32, z, z + .05, 'timber', 18); arcslab(kt, (*KC, 0), 5.0 - d, 5.03 - d, -72, 32, z - .02, z + .06, 'copper', 18)
    for i, a in enumerate(np.arange(-70, 31, 3.3)):
        r = rnd.random(); X = T(*pol(5.2 - d + rnd.uniform(-.04, .05), a, z + .05, KC), rnd.uniform(0, 360))
        if r < .5: kt.merge(PROPS['jar'](rnd.randrange(6)), X @ T(s=rnd.uniform(.9, 1.4)))
        elif r < .64: [lathe(kt, [(.05, .012 * k), (.12, .012 * k + .016), (.12, .012 * k + .02)], 'enamel:cream', 10, xf=X) for k in range(5)]
        elif r < .78: kt.merge(PROPS['mug'](), X)
        elif r < .86: kt.merge(PROPS['pot'](), X)
        elif r < .92: kt.merge(PROPS['teapot'](), X)
    for a in (-60, -34, -8, 18): tube(kt, [pol(5.9, a, z - .34, KC), pol(5.35, a, z - .12, KC), pol(5.12 - d, a, z, KC)], .03, 'copper', 5)
for a, p, s in ((-64, 'crumb_cake', 1.4), (-52, 'pot', 1.2), (-44, 'teapot', 1), (10, 'kettle', 1), (22, 'lantern', .9), (0, 'jar', 1.5), (-34, 'lantern', .9)): kt.merge(PROPS[p](), T(*pol(4.45, a, .95, KC), a * 3, s))
cbox(kt, (0, 0, .98), (.6, .4, .05), 'timber', .015, T(*pol(4.4, 30, 0, KC), 120)); kt.merge(PROPS['sink'](), T(*pol(4.45, -17, .952, KC), -107, 1.15))
emit(kt, 'kitchen_counter_run', '04')
place('stove', *pol(4.35, -100, 0, KC), -190, 1.1, '04'); place('icebox', *pol(4.35, 50, 0, KC), -40, 1.12, '04'); place('round_table', KC[0] - .3, KC[1] - .1, col='04'); [place('stool', *pol(1.45, a, 0, (KC[0] - .3, KC[1] - .1)), a, col='04', solid=False) for a in (20, 110, 205, 300)]
place('pan_rack', KC[0] + 2.4, KC[1] - 1.6, 4.3, col='04', solid=False); place('lantern', KC[0] - .3, KC[1] - .1, 3.0, col='04', solid=False, s=1.5); place('barrel', *pol(4.5, 118, 0, KC), col='04'); place('sacks', *pol(4.3, 135, 0, KC), 40, col='04')
for i, (a, r) in enumerate(((60, 2.0), (100, 1.95), (20, 1.95), (330, 1.9))): place(('barrel', 'sacks', 'barrel', 'crate')[i], *pol(r, a, 0, PC), a, col='04')
against('wreath', KC, 148, 2.6, .15, 0, '10', False)
# ---------------------------------------------------------------- foundry
place('furnace', -23.7, -1.2, rz=90, col='05'); place('crucible_crane', -21.9, 2.3, rz=-75, col='05', solid=False); cyl(ci, (-21.9, 2.3, 0), .2, 3, 'timber', 6); place('anvil', -19.4, -2.7, rz=30, col='05'); place('workbench', -18.6, -5.0, rz=176, col='05'); place('bell_rack', -16.9, 2.7, rz=-38, col='05')
place('coal_heap', -23.2, -4.0, s=1.3, col='05'); place('barrel', -22.0, -4.9, col='05'); place('stool', -18.2, -3.9, col='05', solid=False); place('bell_rack', -24.0, 2.6, rz=62, s=.85, col='05'); against('ladder', FC, 262, 0, 1.0, 2, '05', False); place('barrel', -15.6, 1.9, col='05'); place('crate', -15.5, -4.1, rz=30, col='05'); place('lantern', -19.8, -1.6, 3.5, col='05', solid=False, s=1.4)
pit = MB(); lathe(pit, [(.75, 0), (1.05, 0), (1.0, .28), (.78, .28)], 'masonry', 16, loop=True); cyl(pit, (0, 0, .04), .77, .08, 'ember', 14); bell(pit, .55, .8, 'iron', 14, T(0, 0, .12)); emit(pit, 'foundry_casting_pit', '05', T(-21.4, .55)); cyl(ci, (-21.4, .55, 0), 1, .6, 'masonry', 8)
# ---------------------------------------------------------------- bedroom / library / nest / gallery
B = lambda p, a, r, rz=None, **k: place(p, *pol(r, a, UP, BC), a - 90 if rz is None else rz, col='06', **k)
B('bed', 95, 2.25); B('wardrobe', 38, wall(BC, 38, UP, .75, 10)); B('trunk', 150, wall(BC, 150, UP, .8, 6)); B('armchair', 262, wall(BC, 262, UP, .9, 6)); B('book_stack', 285, 2.9, n=8, seed=2, solid=False); B('globe', 235, wall(BC, 235, UP, .7, 3)); B('low_table', 5, 3.0, s=.62, solid=True); place('lantern', BC[0], BC[1] - .6, UP + 3.0, col='06', solid=False, s=1.5)
for i, (a, z) in enumerate(((140, 2.3), (155, 1.9), (68, 2.6), (15, 2.1), (270, 2.3), (252, 2.0), (285, 1.8))): against('picture', BC, a, UP + z, .16, 0, '06', False, k=i)
L = lambda p, a, r, rz=None, **k: place(p, *pol(r, a, UP, LC), a - 90 if rz is None else rz, col='07', **k)
for i, a in enumerate((-32, -12, 8, 28, 48, 68, 88, 108, 128)): L('bookcase', a, wall(LC, a, UP, .5, 8), seed=i % 4)
L('desk', 20, .9, rz=-70); L('stool', 20, 1.75, solid=False); L('telescope', 158, 3.0, rz=150); L('globe', 176, 3.2); L('armchair', 285, 2.9); L('book_stack', 262, 3.0, n=12, seed=6, solid=False); L('book_stack', 70, 3.0, n=9, seed=4, solid=False); L('ladder', 58, wall(LC, 58, UP, 1.1, 4), solid=False); place('lantern', LC[0], LC[1], UP + 3.2, col='07', solid=False, s=1.6)
E_ = lambda p, t, e, z, rz=0, **k: place(p, *ell(e, t, z), math.degrees(math.atan2(e[1] * math.sin(math.radians(t)), e[0] * math.cos(math.radians(t)))) - 90 + rz, col='08', **k)
E_('hammock', 140, (10.3, 9.1), NEST, solid=False); E_('telescope', 119, (9.6, 8.35), NEST, 180, solid=False); E_('trunk', 153, (11.1, 9.8), NEST); E_('book_stack', 131, (9.8, 8.6), NEST, n=9, seed=4, solid=False); E_('lantern', 150, (10.6, 9.4), NEST, solid=False)
for p, t, e, k in (('trunk', 205, (11.4, 10), {}), ('suitcases', 213, (11.3, 9.9), {}), ('sideboard', 312, (11.5, 10.1), {}), ('gramophone', 326, (11.6, 10.2), {}), ('crate', 334, (11.6, 10.2), {}), ('armchair', 345, (11.4, 10.0), {}), ('bookcase', 20, (11.75, 10.3), dict(seed=1)), ('bookcase', 28, (11.75, 10.3), dict(seed=2)), ('barrel', 60, (10.4, 9.1), {}), ('crate', 299, (11.3, 9.9), {}), ('gift', 222, (11.3, 9.9), dict(seed=3))): E_(p, t, e, UP, **k)
for i, a in enumerate((248, 296, 318, 332)): against('picture', (0, 0), a, UP + 1.9 + .25 * (i % 2), .2, 0, '08', False, k=i)
# ---------------------------------------------------------------- christmas dressing
place('fir_tree', 4.75, -3.5, s=1.24, col='10', solid=False); cyl(ci, (4.75, -3.5, 0), 1.0, 2.2, 'timber', 8)
for i in range(13): a = i * 360 / 13; r = 1.25 + .55 * (i % 3) / 2; place('gift', 4.75 + r * math.cos(math.radians(a)), -3.5 + r * math.sin(math.radians(a)), 0, a * 3, 1 + .2 * (i % 2), '10', False, seed=i % 7)
def garland(m, pts, w=.2, sag=0):
    P = [Vector(p) for p in pts]; L = 0
    for tw in (0, 90):
        V = []; U = []; L = 0
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); s = t.cross(Vector((0, 0, 1))).normalized(); u = s.cross(t); d = s if tw == 0 else u; L += (p - P[i - 1]).length if i else 0; V += [p - d * w, p + d * w]; U.append(L / (w * 7))
        m.add(V, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P) - 1)], 'garland', [[(U[i], 0), (U[i], 1), (U[i+1], 1), (U[i+1], 0)] for i in range(len(P) - 1)], closed=False)
def swags(m, pts, sag, bulbs=5, w=.17, bells=True):
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); g = [a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in ln(0, 1, 7)]; garland(m, g, w)
        for i in range(bulbs): t = (i + .5) / bulbs; p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t) + .06)); ball(m, tuple(p + Vector((rnd.uniform(-.08, .08), rnd.uniform(-.08, .08), rnd.uniform(-.06, .02)))), .036, 'glow:' + (GLOWS[i % 4]), 5, 3)
        if bells: bell(m, .1, .16, 'brass', 9, T(a.x, a.y, a.z - .28), False)
ga = MB()
for a0, a1, n in ((119, 166, 6), (180, 222, 6), (237, 361, 15), (374, 421, 6)): swags(ga, curve((8.52, 7.12), a0, a1, UP + .02, n), .34)
swags(ga, curve((8.82, 7.62), 113, 159, NEST, 7), .3)
for s in (-1, 1): swags(ga, [(x, .9 + s * .86, bz(x) + .72) for x in ln(-8.2, 8.2, 9)], .3, 4)
for x, y, z, rz, w, h in ((13.45, -.8, 0, 90, 2.5, 3.05), (-13.45, -.8, 0, 90, 2.5, 3.05), (0, FY + .5, 0, 0, 3.4, 3.75), (0, FY - .5, 0, 0, 3.4, 3.75)):
    X = T(x, y, z, rz); p = [X @ Vector((a * 1.1, 0, b * 1.05)) for a, b in bell_outline(w, h)][2:-2]; garland(ga, p, .19); [ball(ga, tuple(q + Vector((0, .08 * k, .02))), .04, 'glow:' + GLOWS[(i + k) % 4], 5, 3) for i, q in enumerate(p) for k in (-1, 1)]
emit(ga, 'garlands_lights', '10'); place('wreath', 0, FY - .75, 4.05, s=.8, col='10', solid=False); place('wreath', 0, 6.98 - .02, 3.05 - .25, s=.9, col='10', solid=False)
print('interior done', time.time() - t0)
# ================================================================= EXTERIOR
sm = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))
def Hm(X, Y):
    fr = Y + 23.5 - .012 * X * X + 1.6 * fbm(X, Y, X * 0 + 3, .09, 2); Zf = X * 0 + 1.7; cone = 60 - 1.02 * np.hypot(X - 4, (Y - 24) * .95) + 15 * (1 - 2 * np.abs(fbm(X, Y, Zf, .035, 4))) - 6
    cliff = 21 * sm(fr / 7) + 1.05 * np.maximum(fr - 5, 0) + 5 * fbm(X, Y, Zf, .11, 3) * sm(fr / 5); flat = sm((9 - np.abs(X)) / 4) * sm((Y + 40) / 4)
    base = -.06 - 1.15 * np.maximum(-Y - 39, 0) ** .92 * .5 - 11 * sm((np.abs(X) - 15) / 15) * sm((-Y - 20) / 9 + .5) + (1 - flat) * .8 * fbm(X, Y, Zf, .2, 3); return np.maximum(base + np.maximum(np.minimum(cliff, cone + 4), 0) * (fr > 0), base)
def H1f(x, y): return float(Hm(np.array([float(x)]), np.array([float(y)]))[0])
MW, MH = 6.7, 10.2
def f_out(X, Y, Z):
    h = Hm(X[:, :, 0], Y[:, :, 0])[:, :, None]; s = sm((h + .2) / 3) * (1 - sm((Z - 40) / 30) * .5); f = (Z - h) * .55 + s * (1.5 * fbm(X, Y, Z, .13, 3) + .5 * fbm(X, Y, Z, .45, 2)); m = np.maximum(tunnel(X, Y, Z, (0, -38, .2), (0, -8, .2), MW, MH, .5 * fbm(X, Y, Z, .3, 2)), Y + 15.9); return -smin(-f, m, 1.0)
V, Q = surface_nets(f_out, (-62, -62, -26), (66, 60, 68), 1.05, False); c = V[Q].mean(1)
Q = Q[~((np.abs(c[:, 0]) < 7.4) & (c[:, 1] > -16.9) & (c[:, 1] < -12) & (c[:, 2] < 11.6) & (c[:, 2] > -.6))]; Q = Q[V[Q][:, :, 2].min(1) > -25.5]
mt = np_mesh('EBH_mountain_rock', V, Q, MAT['rock_ext'], 6, .5); n = len(mt.vertices); co = np.empty(n * 3); mt.vertices.foreach_get('co', co); co = co.reshape(-1, 3); no = np.empty(n * 3); mt.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
off = np.clip((no[:, 2] - .60) * .95 + .22 * fbm(co[:, 0], co[:, 1], co[:, 2], .3, 2), -.5, .5); inm = (np.abs(co[:, 0]) < 7.6) & (co[:, 1] > -27) & (co[:, 1] < -13) & (co[:, 2] < 10.5); off = np.where(inm, off - .9 * sm((co[:, 1] + 25) / 5), off)
sn = co + no * np.array((.35, .35, 1)) * off[:, None]; F = [tuple(p.vertices) for p in mt.polygons]; keep = [f for f in F if max(off[i] for i in f) > 0]; bare = [f for f in F if min(off[i] for i in f) < .12]
def rebuild(name, V, F, mat, tile): return np_mesh(name, V, list(F), MAT[mat], tile)
mt.name = 'tmp_mt'; obj('EBH_mountain_rock', rebuild('EBH_mountain_rock', co, bare, 'rock_ext', 6), '00'); obj('EBH_mountain_snow', rebuild('EBH_mountain_snow', sn, keep, 'snow', 5), '00'); bpy.data.meshes.remove(mt)
near = [f for f in F if co[list(f)][:, 1].min() < 0 and co[list(f)][:, 2].min() < 24]; colm = np_mesh('EBH_COL_mountain', np.where((off > 0)[:, None], sn, co), near, MAT['snow'], 5)
EXBVH = BVHTree.FromPolygons([tuple(v) for v in np.where((off > 0)[:, None], sn, co)], F)
def gz(x, y, top=60): h = EXBVH.ray_cast(Vector((x, y, top)), Vector((0, 0, -1))); return h[0].z if h[0] else -10
print('mountain', len(F), time.time() - t0)
# basalt organ-pipe cliff: hex columns stepping up around the mouth
cl = MB(); pitch = 1.62; mouth = lambda x: MH * max(0, 1 - (abs(x) / MW) ** 3.2) ** (1 / 3.2)
for i in range(-21, 22):
    for j in range(-19, 3):
        x, y = i * pitch * .866, (j + .5 * (i % 2)) * pitch; y0 = -23.5 + .012 * x * x; s = y - y0
        if not -2.2 < s < 6.5 or y > -8: continue
        h = H1f(x, y); r = pitch / math.sqrt(3) * 1.02; top = max(h, 0) + rnd.uniform(.3, 1.7) + 2.3 * max(0, vnoise(np.array([x * .23]), np.array([y * .23]), np.array([7.]))[0]) - (2.0 if s < 0 else 0) + (1.2 if abs(x) > 6 else 0)
        if abs(x) < MW + .9:
            z0 = mouth(min(abs(x), MW * .985)) - rnd.uniform(-.2, .9) if abs(x) < MW else 4.5
            if top < z0 + 1.4 or s < .8: continue
        else:
            z0 = -1.2
            if top < .5 or (s < -.8 and rnd.random() < .35): continue
        hexcol(cl, x, y, r, z0, top, rot=0, tilt=rnd.uniform(-.12, .12)); lathe(cl, [(r * 1.03, -.12), (r * 1.0, .12), (r * .62, .30)], 'snow', 6, xf=T(x, y, top))
        if z0 < 0: cyl(CO['exterior'], (x, y, -1), r, min(top, 6) + 1, 'basalt', 6)
emit(cl, 'basalt_cliff', '00')
# frozen fall, icicles, hanging bell, steps
ic = MB()
for i in range(17):
    x = -13.2 + 3.6 * i / 16; pts = []
    for z in ln(16.5, -.3, 9): y = next((yy for yy in np.arange(-27, -10, .3) if H1f(x, yy) > z - .5), -10); pts.append((x + .15 * math.sin(z + i), min(y, -16) - 2.4 - .5 * math.sin(i * 1.3), z))
    tube(ic, pts, [rnd.uniform(.16, .34) * (1 + .7 * (k / 8) ** 2) for k in range(9)], 'ice', 6)
for i in range(9): x, y = -11.4 + rnd.uniform(-2.2, 2.2), -27.5 + rnd.uniform(-1, 1); ball(ic, (x, y, gz(x, y, 6)), rnd.uniform(.5, .9), 'ice', 8, 4, sz=.4)
emit(ic, 'frozen_fall', '00', sharp=60)
for i, x in enumerate(ln(-4.6, 4.6, 5)): place('icicles', x, -22.6, mouth(x) + .1, 0, col='09', solid=False, seed=i % 3)
for i, x in enumerate((-1.6, 1.6)): place('icicles', x, -18.8, UP - .3, 0, .6, '09', False, seed=i)
hb = MB(); [tube(hb, [(-5.6, y, 7.6), (0, y, 8.6), (5.6, y, 7.6)], .2, 'timber', 6) for y in (-21.4, -22.0)]; tube(hb, [(0, -21.7, 8.7), (0, -21.7, 8.1)], .05, 'iron', 6); bell(hb, 1.25, 1.95, 'verdigris', 24, T(0, -21.7, 6.0)); lathe(hb, [(1.1, 6.32), (1.17, 6.3), (1.13, 6.42), (1.06, 6.42)], 'copper', 24, xf=T(0, -21.7), loop=True); emit(hb, 'great_bell', '09')
pv = MB()
for i in range(120):
    y = -17.3 - i * .195; x = 1.35 * math.sin(i * 2.4) + 1.1 * math.sin(max(0, -y - 24) * .16) ; z = gz(x, y, 5)
    if y < -39.5: break
    hexcol(pv, x, y, .5, z - .5, z + rnd.uniform(.03, .08), 'flagstone', rnd.uniform(0, 60))
box(pv, (0, -17.5, -.14), (3.6, 1.1, .3), 'flagstone'); box(CO['exterior'], (0, -17.2, -.2), (7, 1.7, .4), 'flagstone'); emit(pv, 'path_pavers', '00')
EXP = lambda p, x, y, rz=0, s=1, solid=True, dz=0, **k: place(p, x, y, gz(x, y, 8) + dz, rz, s, '09', solid, **k)
for x, y, rz in ((2.6, -27.5, 180), (-2.7, -32.5, 0), (3.6, -37, 180)): EXP('lamp_post', x, y, rz)
EXP('handcart', 4.6, -26.2, 25); EXP('woodpile', -5.0, -19.4, 78, 1.2, dz=.05); EXP('barrel', 4.9, -19.2); EXP('crate', 4.4, -20.4, 20); EXP('skis', 3.3, -17.9); EXP('sacks', -4.3, -21.2, 30); place('lantern', -2.0, -17.35, 2.9, 0, 1.4, '09', False); place('lantern', 2.0, -17.35, 2.9, 0, 1.4, '09', False)
k = 0
for tr in range(900):
    x, y = rnd.uniform(-48, 52), rnd.uniform(-56, 18); z = gz(x, y); e = [abs(gz(x + a, y + b) - z) for a, b in ((.8, 0), (-.8, 0), (0, .8), (0, -.8))]
    if k >= 46 or max(e) > 1.05 or z < -14 or z > 44 or (abs(x) < 10.5 and -44 < y < -10) or abs(x) < 4 and y < -20: continue
    if -25 < y < -8 and abs(x) < 28 and z < 24: continue
    k += 1; place('outdoor_fir', x, y, z - .35, rnd.uniform(0, 360), rnd.uniform(.55, 1.35), '09', solid=False)
fe = MB(); pf = [(s * 9.6, y) for s in (1,) for y in (-28, -31, -34, -37, -40)] ; pw = [(-9.6, y) for y in (-29, -32, -35, -38, -41)]
for L_ in (pf, pw):
    P3 = [(x, y, gz(x, y, 6)) for x, y in L_]
    for x, y, z in P3: lathe(fe, [(.09, -.4), (.08, 1.2), (.1, 1.25), (.02, 1.42)], 'timber', 6, xf=T(x, y, z)); ball(fe, (x, y, z + 1.42), .13, 'snow', 7, 4, sz=.55)
    swags(fe, [(x, y, z + 1.15) for x, y, z in P3], .3, 5, .13, False); [box(CO['exterior'], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + .5), (.2, abs(a[1] - b[1]), 2.4), 'timber') for a, b in zip(P3, P3[1:])]
emit(fe, 'terrace_fence', '09'); 
ch = MB(); z = gz(1, 2) ; tube(ch, [(1, 2, z - 2), (1, 2, z + 1.6), (1.4, 2, z + 2.6), (1.1, 2, z + 4)], .55, 'copper', 12); lathe(ch, [(.5, 0), (.95, -.1), (.8, .3), (.2, .75)], 'verdigris', 12, xf=T(1.1, 2, z + 4.3)); emit(ch, 'chimney', '09')
# ---------------------------------------------------------------- LOD horizon: ring of far peaks
N = 72; Vb = []; Fb = []
for i in range(N):
    a = TAU * i / N; p = 26 + 40 * abs(vnoise(np.array([math.cos(a) * 3 + 8]), np.array([math.sin(a) * 3 + 8]), np.array([1.5]))[0]) + 16 * abs(math.sin(a * 11)) * (i % 2)
    for r, z in ((215, -34), (250, p * .35 - 20), (285, p * .8 - 12), (310, p - 6)): j = r + 9 * math.sin(i * 2.9 + r); Vb.append((j * math.cos(a), j * math.sin(a), z))
for i in range(N): Fb += [(4*i+k, 4*((i+1)%N)+k, 4*((i+1)%N)+k+1, 4*i+k+1) for k in range(3)]
obj('EBH_LOD_horizon', np_mesh('EBH_LOD_horizon', np.array(Vb), np.array(Fb)[:, ::-1], MAT['snow'], 60), '00')
g = MB(); s = 330; quad(g, [(-s, -s, -34), (s, -s, -34), (s, s, -34), (-s, s, -34)], 'snow', ((0, 0), (40, 0), (40, 40), (0, 40))); emit(g, 'LOD_valley', '00')
# ================================================================= collision objects
obj('EBH_COL_shell', colshell, '90'); obj('EBH_COL_mountain', colm, '90')
for k, m in CO.items(): emit(m, 'COL_' + k, '90')
for o in COLS['90'].objects: o.hide_render = True; o.display_type = 'WIRE'
# ================================================================= baked AO -> vertex colours ("Color 1": R natural, G artificial)
def bake_ao(objs, occ, rays=20, dist=5.0):
    V = []; F = []
    for o in occ: b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [tuple(i + b for i in p.vertices) for p in o.data.polygons]
    bv = BVHTree.FromPolygons(V, F); g = [(math.sqrt((i + .5) / rays), i * 2.39996) for i in range(rays)]; D = [Vector((r * math.cos(t), r * math.sin(t), math.sqrt(1 - r * r))) for r, t in g]
    for o in objs:
        A = np.ones(len(o.data.vertices))
        for i, v in enumerate(o.data.vertices): q = v.normal.to_track_quat('Z', 'Y'); p = v.co + v.normal * .05; A[i] = 1 - sum((lambda h: 1 - h[3] / dist if h[0] else 0)(bv.ray_cast(p, q @ d, dist)) for d in D) / rays
        A = np.clip(.15 + A, 0, 1) ** 1.15; vi = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', vi); c = np.repeat(A[vi][:, None], 4, 1); c[:, 2] = 0; c[:, 3] = 1; o.data.color_attributes.new('Color 1', 'BYTE_COLOR', 'CORNER').data.foreach_set('color', c.astype(np.float32).ravel())
st = [o for k in ('01', '02') for o in COLS[k].objects if o.type == 'MESH']; bake_ao([o for o in st if 'shell' in o.name or 'basalt' in o.name or 'floor' in o.name], st)
ex = [o for o in COLS['00'].objects if 'LOD' not in o.name]; bake_ao([o for o in ex if 'fall' not in o.name], ex, 12, 9)
for me in bpy.data.meshes:
    if 'Color 1' not in me.color_attributes and 'COL' not in me.name: me.color_attributes.new('Color 1', 'BYTE_COLOR', 'CORNER').data.foreach_set('color', np.tile((1., 1., 0., 1.), len(me.loops)).astype(np.float32))
print('ao', time.time() - t0)
for o in SC.objects:
    if o.name.startswith('ebh_lantern'): o.visible_shadow = False      # the light sits inside the glass
# ================================================================= lights
WARM, GOLD, MOON = (1, .52, .22), (1, .72, .44), (.42, .62, 1)
GAIN = 2.3
def light(n, loc, col, w, r=.12, room_='hall', shadow=True): l = bpy.data.lights.new('EBH_L_' + n, 'POINT'); l.color = col; l.energy = w * (GAIN if room_ != 'exterior' else 1.6); l.shadow_soft_size = r; o = obj('EBH_L_' + n, l, '11', T(*loc)); o['ebh_room'] = room_; return o
light('hearth_core', (0, 7.7, 1.2), WARM, 420, .45); light('hearth_spill', (0, 5.6, 1.5), WARM, 330, .5); light('hearth_up', (0, 6.6, 4.4), WARM, 160, .4)
light('chandelier', (.4, -2.6, 7.3), GOLD, 620, .5); light('stair_crown', (SX, SY, 7.0), GOLD, 90, .2); light('tree', (4.75, -1.6, 3.2), GOLD, 90, .5); light('tree_top', (4.75, -3.5, 7.0), GOLD, 60)
for i, (a, z, w) in enumerate(((32, 3.4, 90), (152, 3.5, 110), (215, 3.3, 90), (322, 3.4, 90), (20, 7.2, 110), (205, 7.2, 100), (320, 7.2, 110), (136, 10.6, 120), (246, 7.2, 70))): p = pol(wall((0, 0), a, z, 1.7), a, z); light(f'hall_{i}', p, GOLD, w, .15); place('lantern', p[0], p[1], z - .1, a, 1.2, '08', False)
for i, a in enumerate((60, 180, 300)): p = pol(3.4, a, 11.4); light(f'dome_{i}', p, (.95, .5, .28), 130, .6)
light('carillon', (-6.6, 5.2, 3.3), GOLD, 90, .15)
sky = bpy.data.lights.new('EBH_L_skylight', 'SPOT'); sky.color = (.45, .68, 1); sky.energy = 5200; sky.spot_size = 1.9; sky.spot_blend = .8; sky.shadow_soft_size = 1.2; o = obj('EBH_L_skylight', sky, '11', T(0, 0, 12.3)); o['ebh_room'] = 'hall'
light('entry', (0, -13, 3.6), GOLD, 90, .15, 'entry'); place('lantern', 0, -13, 3.45, 0, 1.3, '08', False); light('lookout', (0, -14.4, 7.4), GOLD, 80, .15, 'entry'); place('lantern', 0, -14.4, 7.4, 0, 1.3, '08', False)
light('kitchen', (KC[0] - .3, KC[1] - .1, 2.75), GOLD, 260, .2, 'kitchen'); light('stove', (*pol(3.1, -100, .6, KC),), WARM, 50, .15, 'kitchen'); light('kit_shelf', pol(4.2, -30, 2.3, KC), GOLD, 90, .2, 'kitchen'); light('kit_shelf2', pol(4.2, 20, 2.3, KC), GOLD, 70, .2, 'kitchen'); light('pantry', (*PC, 2.2), GOLD, 45, .12, 'pantry')
light('furnace', (-22.0, -1.2, 1.1), WARM, 330, .3, 'foundry'); light('crucible', (-21.4, .5, 1.9), WARM, 90, .3, 'foundry'); light('foundry_lamp', (-19.8, -1.6, 3.4), GOLD, 160, .15, 'foundry'); light('bench', (-19.4, -4.4, 1.9), GOLD, 50, .1, 'foundry'); light('back_stair', (-19.1, 8.4, 4.2), GOLD, 45, .12, 'foundry')
light('bedroom', (BC[0], BC[1] - .6, UP + 2.8), GOLD, 170, .15, 'bedroom'); light('bed_night', (BC[0] + 1.9, BC[1] + 1.6, UP + 1.3), WARM, 40, .12, 'bedroom'); light('library', (LC[0], LC[1], UP + 3.0), GOLD, 190, .15, 'library'); light('library_desk', (LC[0] + .5, LC[1] - .7, UP + 1.5), GOLD, 45, .1, 'library')
light('nest', ell((9.6, 8.4), 150, NEST + 1.8), GOLD, 60, .1)
for i, s in enumerate((-2.0, 2.0)): light(f'door_{i}', (s, -17.8, 3.1), GOLD, 120, .12, 'exterior')
for i, (x, y) in enumerate(((1.6, -27.5), (-1.7, -32.5), (2.6, -37))): light(f'post_{i}', (x, y, gz(x, y, 6) + 2.0), GOLD, 160, .12, 'exterior')
light('mouth_fill', (0, -24, 5), GOLD, 160, 1.2, 'exterior')
sun = bpy.data.lights.new('EBH_L_moon', 'SUN'); sun.color = MOON; sun.energy = 3.0; sun.angle = .02; obj('EBH_L_moon', sun, '11', T(0, 0, 80, 32, 1, 52, 0)); 
w = bpy.data.worlds.new('EBH_BlueHour'); SC.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; o = N_('ShaderNodeOutputWorld'); bg = N_('ShaderNodeBackground'); r = N_('ShaderNodeValToRGB'); se = N_('ShaderNodeSeparateXYZ'); tc = N_('ShaderNodeTexCoord'); st_ = N_('ShaderNodeTexVoronoi'); m1 = N_('ShaderNodeMath'); mx = N_('ShaderNodeMix'); mx.data_type = 'RGBA'
nt.links.new(tc.outputs['Generated'], se.inputs[0]); nt.links.new(se.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.10, .19, .36, 1); e[1].position = .7; e[1].color = (.006, .014, .05, 1); q = e.new(.18); q.color = (.045, .10, .24, 1)
st_.inputs['Scale'].default_value = 130; nt.links.new(tc.outputs['Generated'], st_.inputs['Vector']); m1.operation = 'LESS_THAN'; m1.inputs[1].default_value = .045; nt.links.new(st_.outputs['Distance'], m1.inputs[0]); nt.links.new(m1.outputs[0], mx.inputs['Factor']); nt.links.new(r.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = (.8, .9, 1.2, 1); nt.links.new(mx.outputs['Result'], bg.inputs[0]); bg.inputs[1].default_value = 1.5; nt.links.new(bg.outputs[0], o.inputs[0])
# ================================================================= cameras
def cam(n, loc, at, f=20): c = bpy.data.cameras.new('EBH_CAM_' + n); c.lens = f; c.clip_end = 900; d = Vector(at) - Vector(loc); o = obj('EBH_CAM_' + n, c, '12', Matrix.Translation(loc) @ d.to_track_quat('-Z', 'Y').to_matrix().to_4x4()); return o
cam('01_exterior', (11, -52, 4.5), (-1.5, -20, 9.0), 25); cam('02_mouth', (-3.4, -33, 2.0), (.8, -17, 4.4), 21); cam('03_hall_entry', (.8, -9.6, 1.9), (-.4, 6, 4.4), 15); cam('04_hearth', (3.4, -.9, 1.75), (-.5, 9, 2.5), 20); cam('05_gallery', (9.9, -5.2, 6.4), (-6, 4, 4.0), 15); cam('06_kitchen', (16.3, .9, 1.85), (22.4, -2.5, 1.45), 17); cam('07_foundry', (-15.2, -2.9, 1.9), (-23.5, .6, 1.6), 16)
cam('08_bedroom', (-12.6, 9.6, UP + 1.9), (-15.4, 14.6, UP + 1.3), 15); cam('09_library', (11.9, 10.3, UP + 1.9), (16.4, 14.2, UP + 1.4), 15); cam('10_nest', (-7.6, 6.1, NEST + 1.7), (3.5, -4, 4.6), 15); cam('11_carillon', (-4.3, 2.6, 1.75), (-8.3, 7.0, 2.0), 19); SC.camera = COLS['12'].objects[2]
SC.render.engine = 'CYCLES'; SC.cycles.samples = 64; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1600, 900; SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'; SC.view_settings.exposure = .35; SC.cycles.max_bounces = 6; SC.cycles.sample_clamp_indirect = 6; SC.cycles.transparent_max_bounces = 24
# ================================================================= stats + save
tri = lambda me: sum(len(p.vertices) - 2 for p in me.polygons); tot = 0; uniq = 0; seen = set()
for k, c in COLS.items():
    t = sum(tri(o.data) for o in c.objects if o.type == 'MESH'); tot += t if k != '90' else 0; print(f'{c.name:32s} objects {len(c.objects):4d}  tris {t:7d}')
for me in {o.data for k, c in COLS.items() if k != '90' for o in c.objects if o.type == 'MESH'}: uniq += tri(me)
print('TOTAL placed tris', tot, '| unique mesh tris', uniq, '| materials', len(MAT))
big = sorted(((tri(m), m.name) for m in bpy.data.meshes if m.users), reverse=True)[:14]; print(big)
for im in bpy.data.images: im.filepath = im.filepath
bpy.context.preferences.filepaths.save_version = 0; out = os.path.join(ROOT, 'emberbell_hollow.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True); print('saved', out, round(time.time() - t0), 's')
