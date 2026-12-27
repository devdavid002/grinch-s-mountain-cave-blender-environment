"""Emberbell Hollow - geometry toolkit: mesh builder, primitives, noise, surface nets, materials."""
import bpy, math, os, random
import numpy as np
from mathutils import Matrix, Vector, Euler
from mathutils.geometry import tessellate_polygon
TAU = math.tau

# ------------------------------------------------------------------ materials
# name: (metres per texture tile, metallic, kind)
MATS = {
 'rock_int': (3.2, 0, 'pbr'), 'rock_ext': (6.0, 0, 'pbr'), 'basalt': (2.2, 0, 'pbr'), 'snow': (5.0, 0, 'pbr'), 'ice': (2.0, 0, 'pbr'),
 'flagstone': (3.0, 0, 'pbr'), 'masonry': (2.4, 0, 'pbr'), 'planks': (2.0, 0, 'pbr'), 'timber': (1.1, 0, 'pbr'), 'copper': (1.6, 1, 'pbr'),
 'verdigris': (1.5, .55, 'pbr'), 'iron': (1.0, .85, 'pbr'), 'brass': (.8, 1, 'pbr'), 'leather': (.7, 0, 'pbr'), 'cloth': (.5, 0, 'pbr'),
 'rug': (1, 0, 'pbr'), 'quilt': (1.6, 0, 'pbr'), 'books': (1, 0, 'flat'), 'dial': (1, 0, 'flat'), 'pictures': (1, 0, 'flat'),
 'paint': (1, 0, 'swatch'), 'enamel': (1, 0, 'gloss'), 'glow': (1, 0, 'emit'), 'ember': (.9, 0, 'emit'), 'flame': (1, 0, 'flame'),
 'fir': (1, 0, 'alpha'), 'fir_snow': (1, 0, 'alpha'), 'garland': (1, 0, 'alpha'),
}
PALETTE = 'red teal cream amber plum navy white black umber oak pine rust frost rose grey mustard'.split()
GLOWS = 'warm red green blue'.split()
GRAIN = {'timber': 1, 'planks': 0}        # texture axis the wood grain follows

def swatch_uv(c):
    if c in GLOWS: i = GLOWS.index(c); return (i % 2 + .5) / 2, 1 - (i // 2 + .5) / 2
    i = PALETTE.index(c); return (i % 4 + .5) / 4, 1 - (i // 4 + .5) / 4

def make_materials(texdir):
    out = {}
    def img(n, s, data=False):
        p = os.path.join(texdir, f'ebh_{n}_{s}.png')
        if not os.path.exists(p): return None
        im = bpy.data.images.load(p, check_existing=True)
        if data: im.colorspace_settings.name = 'Non-Color'
        return im
    for name, (tile, metal, kind) in MATS.items():
        m = bpy.data.materials.new('ebh_' + name); m.use_nodes = True; nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.location = (300, 0)
        def tex(i, y):
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = i; t.location = (-500, y); return t
        dn = {'swatch': 'swatch', 'gloss': 'swatch'}.get(kind, name)
        d = tex(img(dn, 'd'), 300); nt.links.new(d.outputs[0], b.inputs['Base Color'])
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = {'gloss': .16, 'swatch': .6, 'flat': .7}.get(kind, .8)
        n = img(name, 'n', True)
        if n:
            t = tex(n, -300); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-150, -300)
            nm.inputs['Strength'].default_value = 1.3 if 'rock' in name or name in ('basalt', 'masonry') else .8
            nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
        r = img(name, 'r', True)
        if r: nt.links.new(tex(r, 0).outputs[0], b.inputs['Roughness'])
        if kind in ('emit', 'flame'):
            nt.links.new(d.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = {'glow': 5, 'ember': 3.2, 'flame': 2.6}[name]
        if kind in ('alpha', 'flame'):
            nt.links.new(d.outputs[1], b.inputs['Alpha']); m.surface_render_method = 'DITHERED'
        else: m.use_backface_culling = True
        out[name] = m
    return out

# ------------------------------------------------------------------ mesh builder
class MB:
    """Accumulates parts. Closed parts are auto-oriented by signed volume, so mirrored/rotated parts stay outward."""
    def __init__(s): s.V = []; s.F = []; s.M = []; s.UV = []; s.nv = 0
    def add(s, V, F, mat, uv=None, xf=None, closed=True):
        V = np.asarray(V, float).reshape(-1, 3); mat, _, col = mat.partition(':'); F = [list(f) for f in F]
        if uv is None:
            if col: c = swatch_uv(col); uv = [[c] * len(f) for f in F]
            else: uv = box_uv(V, F, MATS[mat][0], GRAIN.get(mat))
        if xf is not None:
            M = np.array(xf); V = V @ M[:3, :3].T + M[:3, 3]
        if closed:
            o = V.mean(0); vol = 0.
            for f in F:
                a = V[f[0]] - o
                for i in range(1, len(f) - 1): vol += np.dot(a, cross(V[f[i]] - o, V[f[i + 1]] - o))
            if vol < 0: F = [f[::-1] for f in F]; uv = [u[::-1] for u in uv]
        s.V.append(V); s.F += [[i + s.nv for i in f] for f in F]; s.M += [mat] * len(F); s.UV += uv; s.nv += len(V); return s
    def merge(s, o, xf=None):
        V = np.concatenate(o.V)
        if xf is not None: M = np.array(xf); V = V @ M[:3, :3].T + M[:3, 3]
        s.V.append(V); s.F += [[i + s.nv for i in f] for f in o.F]; s.M += o.M; s.UV += o.UV; s.nv += len(V); return s
    def mesh(s, name, mats, sharp=38):
        me = bpy.data.meshes.new(name); V = np.concatenate(s.V)
        me.from_pydata(V.tolist(), [], s.F); used = sorted(set(s.M)); ix = {m: i for i, m in enumerate(used)}
        for m in used: me.materials.append(mats[m])
        me.polygons.foreach_set('material_index', [ix[m] for m in s.M])
        me.uv_layers.new(name='UVMap 0').data.foreach_set('uv', np.array([c for u in s.UV for c in u], np.float32).ravel())
        me.validate(clean_customdata=False); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); me.update(); return me

def cross(a, b): return np.array((a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]))
def box_uv(V, F, tile, grain):
    ext = np.ptp(V, axis=0); off = np.random.default_rng(int(abs(V).sum() * 1e3) % 2**31).random(2) if grain is not None else np.zeros(2); out = []
    for f in F:
        P = V[f]; n = np.zeros(3)
        for i in range(1, len(f) - 1): n += cross(P[i] - P[0], P[i + 1] - P[0])
        k = int(np.argmax(np.abs(n))); a, b = [(1, 2), (0, 2), (0, 1)][k]
        if grain is not None and (ext[a] > ext[b]) == (grain == 1): a, b = b, a
        out.append([tuple(q) for q in P[:, (a, b)] / tile + off])
    return out

# ------------------------------------------------------------------ transforms
def T(x=0, y=0, z=0, rz=0, s=1, rx=0, ry=0):
    sc = Matrix.Diagonal((*(s if hasattr(s, '__len__') else (s,) * 3), 1))
    return Matrix.Translation((x, y, z)) @ Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix().to_4x4() @ sc
def pol(r, a, z=0, c=(0, 0)): return (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)), z)

# ------------------------------------------------------------------ primitives
def box(m, c, s, mat, xf=None):
    x, y, z = (v / 2 for v in s); V = [(c[0]+i*x, c[1]+j*y, c[2]+k*z) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    return m.add(V, [(0,2,3,1), (4,5,7,6), (0,1,5,4), (2,6,7,3), (0,4,6,2), (1,3,7,5)], mat, None, xf)
def cbox(m, c, s, mat, b=.03, xf=None):
    """Chamfered box (44 tris): used only where an edge highlight is visible at player distance."""
    h = np.array(s) / 2; b = min(b, *(h * .9)); V = []; idx = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for ax in range(3):
                    p = np.array((sx, sy, sz)) * h; q = p - np.array((sx, sy, sz)) * b; q[ax] = p[ax]; idx[sx, sy, sz, ax] = len(V); V.append(q + np.array(c))
    F = []; S = (-1, 1)
    for ax in range(3):
        a, b_ = [i for i in range(3) if i != ax]
        def k(sa, u, v): t = [0] * 3; t[ax] = sa; t[a] = u; t[b_] = v; return tuple(t)
        for sa in S:
            q = [idx[(*k(sa, u, v), ax)] for u, v in ((-1,-1), (1,-1), (1,1), (-1,1))]; F.append(q if (sa > 0) == (ax != 1) else q[::-1])
        for u in S:
            for v in S:
                q = [idx[(*k(-1, u, v), a)], idx[(*k(1, u, v), a)], idx[(*k(1, u, v), b_)], idx[(*k(-1, u, v), b_)]]; F.append(q if (u * v < 0) == (ax != 1) else q[::-1])
    for sx in S:
        for sy in S:
            for sz in S: q = [idx[sx, sy, sz, i] for i in range(3)]; F.append(q if sx * sy * sz > 0 else q[::-1])
    return m.add(V, F, mat, None, xf)

def lathe(m, prof, mat, seg=16, a0=0, a1=360, xf=None, loop=False, rs=(1, 1), uvm=None):
    """Revolve (r,z) profile. loop=True: profile is a closed cross-section (shells, arcs, furniture); else open profile, capped."""
    full = a1 - a0 >= 359.99; mt = mat.partition(':')[0]; col = mat.partition(':')[2]; tile = MATS[mt][0]
    if not loop:
        if prof[0][0] > 1e-6: prof = [(0, prof[0][1])] + list(prof)
        if prof[-1][0] > 1e-6: prof = list(prof) + [(0, prof[-1][1])]
    n = len(prof); ns = seg if full else seg + 1; V = []; ring = []
    for r, z in prof:
        if r < 1e-6: ring.append([len(V)] * ns); V.append((0, 0, z))
        else:
            st = len(V); ring.append(list(range(st, st + ns)))
            for j in range(ns): a = math.radians(a0 + (a1 - a0) * j / seg); V.append((r * math.cos(a) * rs[0], r * math.sin(a) * rs[1], z))
    L = [0]
    for i in range(n): p, q = prof[i], prof[(i + 1) % n]; L.append(L[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
    R = max(p[0] for p in prof); arc = math.radians(a1 - a0) * R; ur = max(1, round(arc / tile)) / seg if full else arc / tile / seg
    F = []; U = []; c = swatch_uv(col) if col else None
    for i in range(n if loop else n - 1):
        A, B = ring[i], ring[(i + 1) % n]
        for j in range(seg):
            k = (j + 1) % ns; q = [A[j], A[k], B[k], B[j]]; uv = [(j*ur, L[i]/tile), ((j+1)*ur, L[i]/tile), ((j+1)*ur, L[i+1]/tile), (j*ur, L[i+1]/tile)]
            if mt == 'timber' or mt == 'planks' and False: uv = [(v, u) for u, v in uv]
            f = []; g = []
            for a, b in zip(q, uv):
                if a not in f: f.append(a); g.append(b)
            if len(f) > 2: F.append(f); U.append([c] * len(f) if c else g)
    if not full:
        for e, rev in ((0, True), (seg, False)):
            f = [r[e] for r in ring]; g = [(p[0] / tile, p[1] / tile) for p in prof]
            if len(set(f)) < len(f): f2 = []; g2 = []; [(f2.append(a), g2.append(b)) for a, b in zip(f, g) if a not in f2]; f, g = f2, g2
            F.append(f[::-1] if rev else f); U.append([c] * len(f) if c else (g[::-1] if rev else g))
    return m.add(V, F, mat, U, xf)
def cyl(m, c, r, h, mat, seg=12, r2=None, xf=None): return lathe(m, [(r, c[2]), (r if r2 is None else r2, c[2] + h)], mat, seg, xf=(xf or Matrix()) @ T(c[0], c[1]))
def ball(m, c, r, mat, seg=10, rings=6, xf=None, sz=1): return lathe(m, [(r * math.sin(math.pi * i / rings), -r * sz * math.cos(math.pi * i / rings)) for i in range(rings + 1)], mat, seg, xf=(xf or Matrix()) @ T(*c))
def arcslab(m, c, r0, r1, a0, a1, z0, z1, mat, seg=12, rs=(1, 1), xf=None): return lathe(m, [(r0, z0), (r1, z0), (r1, z1), (r0, z1)], mat, seg, a0, a1, xf=(xf or Matrix()) @ T(*c), loop=True, rs=rs)
def hexcol(m, x, y, r, z0, z1, mat='basalt', rot=0, tilt=0, top=None):
    V = [(r * math.cos(a), r * math.sin(a), z) for z in (0, z1 - z0) for a in (TAU * i / 6 for i in range(6))]
    if tilt: V = V[:6] + [(a, b, c + a * tilt) for a, b, c in V[6:]]
    t = MATS[mat][0]; h = (z1 - z0) / t; o = (x * 7.3 + y * 3.1) % 1
    F = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [tuple(range(6, 12)), tuple(range(5, -1, -1))]
    U = [[(o + i * r / t, o), (o + (i + 1) * r / t, o), (o + (i + 1) * r / t, o + h), (o + i * r / t, o + h)] for i in range(6)] + [[(V[j][0] / t, V[j][1] / t) for j in f] for f in F[6:]]
    return m.add(V, F, mat, U, T(x, y, z0, rot))
def tube(m, pts, r, mat, sides=6, closed=False, xf=None):
    P = [Vector(p) for p in pts]; n = len(P); R = r if hasattr(r, '__len__') else [r] * n; V = []; up = None; mt, _, col = mat.partition(':'); tile = MATS[mt][0]; L = 0; Ls = []
    for i in range(n):
        t = (P[(i + 1) % n] - P[i - 1]) if closed else (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); t.normalize()
        if up is None: up = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        x = t.cross(up).normalized(); up = x.cross(t).normalized()
        if i: L += (P[i] - P[i - 1]).length
        Ls.append(L / tile)
        for j in range(sides): a = TAU * j / sides; V.append(P[i] + (x * math.cos(a) + up * math.sin(a)) * R[i])
    F = []; U = []; c = swatch_uv(col) if col else None; w = TAU * max(R) / tile / sides
    for i in range(n if closed else n - 1):
        k = (i + 1) % n; l1 = Ls[i + 1] if i + 1 < n else L / tile + (P[0] - P[-1]).length / tile
        for j in range(sides): F.append((i*sides+j, i*sides+(j+1)%sides, k*sides+(j+1)%sides, k*sides+j)); U.append([c]*4 if c else [(j*w, Ls[i]), ((j+1)*w, Ls[i]), ((j+1)*w, l1), (j*w, l1)])
    if not closed:
        for f in (tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))): F.append(f); U.append([c or (0, 0)] * sides)
    return m.add([tuple(v) for v in V], F, mat, U, xf)
def plate(m, outer, holes, th, mat, xf=None):
    """Extruded flat polygon with holes. Polygon lies in local XZ, thickness along Y (centred)."""
    loops = [outer] + list(holes); tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in l] for l in loops]); flat = [p for l in loops for p in l]; n = len(flat)
    V = [(x, -th / 2, z) for x, z in flat] + [(x, th / 2, z) for x, z in flat]; area = lambda t: (flat[t[1]][0]-flat[t[0]][0])*(flat[t[2]][1]-flat[t[0]][1])-(flat[t[2]][0]-flat[t[0]][0])*(flat[t[1]][1]-flat[t[0]][1])
    F = []; 
    for t in tri:
        a = area(t)
        if abs(a) < 1e-9: continue
        t = tuple(t) if a > 0 else tuple(t[::-1]); F += [t, tuple(i + n for i in t[::-1])]
    o = 0
    for li, l in enumerate(loops):
        ar = sum(l[i-1][0]*l[i][1]-l[i][0]*l[i-1][1] for i in range(len(l))); ccw = (ar > 0) == (li == 0)
        for i in range(len(l)):
            a, b = o + i, o + (i + 1) % len(l); q = (a, a + n, b + n, b); F.append(q[::-1] if ccw else q)
        o += len(l)
    return m.add(V, F, mat, None, xf)
def quad(m, pts, mat, uv=((0,0),(1,0),(1,1),(0,1)), xf=None): return m.add(pts, [(0,1,2,3)], mat, [list(uv)], xf, closed=False)

def bell_outline(w, h, n=5):
    """The house signature: bell silhouette (x,z) used for doors, chair backs, windows, hearth, cupboards."""
    R = [(1, 0), (.93, .07), (.83, .19), (.775, .36), (.75, .56), (.69, .74), (.56, .88), (.34, .97), (.12, 1.0)]
    r = [(x * w / 2, z * h) for x, z in R]; return r + [(-x, z) for x, z in r[::-1]]
def bell(m, r, h, mat, seg=16, xf=None, clapper=True, crown=True):
    o = [(1, 0), (.90, .10), (.76, .30), (.66, .55), (.60, .78), (.46, .93), (.16, 1.0)]
    lathe(m, [(a*r, b*h) for a, b in o] + [(0, h)] + [(0, h*.94)] + [(a*r*.88, b*h*.94+.0*h) for a, b in o[::-1][1:]], mat, seg, xf=xf, loop=False) if False else \
    lathe(m, [(0, h*.93)] + [(a*r*.9, b*h*.93 + (.0 if i else 0)) for i, (a, b) in enumerate(o)][::-1] + [(a*r, b*h) for a, b in o] + [(0, h)], mat, seg, xf=xf)
    if crown: tube(m, [(r*.16*math.cos(t), 0, h*.98 + r*.24*math.sin(t)) for t in np.linspace(0, math.pi, 5)], r*.05, mat, 5, xf=xf)
    if clapper: tube(m, [(0,0,h*.9), (0,0,h*.1)], r*.03, 'iron', 4, xf=xf); ball(m, (0, 0, h*.06), r*.14, 'iron', 7, 4, xf=xf)

# ------------------------------------------------------------------ noise / implicit surfaces
_P = np.random.default_rng(1957).random((64, 64, 64)).astype(np.float32)
def vnoise(x, y, z):
    xi, yi, zi = (np.floor(v).astype(int) for v in (x, y, z)); fx, fy, fz = x - xi, y - yi, z - zi; fx, fy, fz = (f * f * (3 - 2 * f) for f in (fx, fy, fz)); g = lambda a, b, c: _P[(xi + a) & 63, (yi + b) & 63, (zi + c) & 63]
    l = lambda a, b, t: a + (b - a) * t
    return l(l(l(g(0,0,0), g(1,0,0), fx), l(g(0,1,0), g(1,1,0), fx), fy), l(l(g(0,0,1), g(1,0,1), fx), l(g(0,1,1), g(1,1,1), fx), fy), fz) * 2 - 1
def fbm(x, y, z, f, o=3):
    s = 0; a = 1; t = 0
    for i in range(o): s = s + a * vnoise(x * f + 17.3 * i, y * f + 5.1 * i, z * f + 9.7 * i); t += a; a *= .5; f *= 2.03
    return s / t
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def surface_nets(fn, lo, hi, vox, inside_out):
    """Naive surface nets -> clean quads. inside_out=True gives normals that point into the negative (air) region."""
    ax = [np.arange(l, h + vox, vox, dtype=np.float32) for l, h in zip(lo, hi)]; S = [len(a) for a in ax]
    X, Y, Z = np.meshgrid(*ax, indexing='ij'); f = fn(X, Y, Z).astype(np.float32); C = tuple(s - 1 for s in S)
    acc = np.zeros((*C, 3), np.float32); cnt = np.zeros(C, np.int16)
    for d in range(3):
        a, b = [i for i in range(3) if i != d]
        for u in (0, 1):
            for v in (0, 1):
                s0 = [None] * 3; s0[d] = slice(0, -1); s0[a] = slice(u, S[a] - 1 + u); s0[b] = slice(v, S[b] - 1 + v); s1 = list(s0); s1[d] = slice(1, None); f0, f1 = f[tuple(s0)], f[tuple(s1)]
                c = (f0 < 0) != (f1 < 0); t = np.where(c, f0 / np.where(c, f0 - f1, 1), 0); acc[..., d] += np.where(c, t, 0); acc[..., a] += np.where(c, u, 0); acc[..., b] += np.where(c, v, 0); cnt += c
    act = cnt > 0; idx = np.full(C, -1); idx[act] = np.arange(act.sum()); V = (np.argwhere(act) + acc[act] / cnt[act][:, None]) * vox + np.array(lo); Q = []
    for d in range(3):
        a, b = [(1, 2), (2, 0), (0, 1)][d]; s0 = [slice(1, -1)] * 3; s0[d] = slice(0, -1); s1 = list(s0); s1[d] = slice(1, None); f0, f1 = f[tuple(s0)] < 0, f[tuple(s1)] < 0
        for sgn, mask in ((1, f0 & ~f1), (-1, ~f0 & f1)):
            p = np.argwhere(mask); p[:, a] += 1; p[:, b] += 1; ea, eb = np.eye(3, dtype=int)[a], np.eye(3, dtype=int)[b]
            q = np.stack([idx[tuple((p - i * ea - j * eb).T)] for i, j in ((1, 1), (0, 1), (0, 0), (1, 0))], 1); Q.append(q if (sgn > 0) != inside_out else q[:, ::-1])
    Q = np.concatenate(Q); return V, Q[(Q >= 0).all(1)]
def np_mesh(name, V, Q, mat, tile, ratio=None):
    """numpy quads -> decimated, smooth, box-projected Blender mesh."""
    used = np.unique(np.concatenate([np.asarray(q) for q in Q]) if isinstance(Q, list) else Q); re = np.full(len(V), -1); re[used] = np.arange(len(used)); me = bpy.data.meshes.new(name)
    me.from_pydata(V[used].tolist(), [], [re[list(q)].tolist() for q in Q] if isinstance(Q, list) else re[Q].tolist()); me.materials.append(mat)
    if ratio:
        o = bpy.data.objects.new('tmp', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio
        m2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); me = m2; me.name = name
    project_uv(me, tile); me.shade_smooth(); return me
def project_uv(me, tile):
    n = len(me.loops); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    no = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', no); lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); k = np.repeat(np.argmax(np.abs(no.reshape(-1, 3)) * (1, 1, .9), 1), lt)
    uv = np.where((k == 0)[:, None], co[:, (1, 2)], np.where((k == 1)[:, None], co[:, (0, 2)], co[:, (0, 1)])) / tile
    (me.uv_layers.get('UVMap 0') or me.uv_layers.new(name='UVMap 0')).data.foreach_set('uv', uv.astype(np.float32).ravel())
