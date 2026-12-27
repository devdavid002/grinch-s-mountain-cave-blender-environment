"""Emberbell Hollow - prop library. Each function returns an MB in local space (origin = floor contact, -Y = front)."""
from ebh_core import *
R = random.Random(1225)
CL = ['teal', 'plum', 'rust', 'cream', 'navy', 'mustard', 'red', 'umber']
def ln(a, b, n): return [a + (b - a) * i / (n - 1) for i in range(n)]
def P(fn): PROPS[fn.__name__] = fn; return fn
PROPS = {}
def flame(m, r, h, n=3, xf=None):
    for i in range(n): a = math.pi * i / n; c, s = r * math.cos(a), r * math.sin(a); quad(m, [(-c, -s, 0), (c, s, 0), (c, s, h), (-c, -s, h)], 'flame', xf=xf)
def candle(m, x, y, z, h=.16, r=.022):
    cyl(m, (x, y, z), r, h, 'paint:cream', 7); flame(m, .018, .06, 2, T(x, y, z + h + .003))
def books_row(m, w, z, y=0, dep=.2, seed=0):
    r = random.Random(seed); x = -w / 2
    while x < w / 2 - .03:
        if r.random() < .08: x += r.uniform(.04, .14); continue
        t = r.uniform(.028, .062); h = r.uniform(.19, .29); d = dep * r.uniform(.75, 1); i = r.randrange(16); u0, u1 = i / 16 + .004, (i + 1) / 16 - .004
        if x + t > w / 2: break
        yb = y + dep / 2; yf = yb - d; lean = r.uniform(.02, .06) if r.random() < .12 else 0; c = swatch_uv('cream'); e = [(u0, .5)] * 4
        V = [(x, yf, z), (x + t, yf, z), (x + t + lean, yf, z + h), (x + lean, yf, z + h), (x, yb, z), (x + t, yb, z), (x + t + lean, yb, z + h), (x + lean, yb, z + h)]
        m.add(V, [(0,1,2,3), (1,5,6,2), (4,0,3,7)], 'books', [[(u0,0),(u1,0),(u1,1),(u0,1)], e, e], closed=False); m.add(V, [(3,2,6,7)], 'paint', [[c] * 4], closed=False); x += t + lean + .002
@P
def book_stack(n=6, seed=1):
    m = MB(); r = random.Random(seed); z = 0
    for i in range(n):
        h = r.uniform(.03, .06); w, d = r.uniform(.2, .28), r.uniform(.15, .2); X = T(0, 0, z, r.uniform(-25, 25)); box(m, (0, 0, h / 2), (w, d, h), 'paint:' + r.choice(CL), X); box(m, (.008, 0, h / 2), (w, d - .02, h * .7), 'paint:cream', X); z += h
    return m
@P
def bookcase(seed=0, w=1.25, h=2.7):
    m = MB(); d = .36; o = bell_outline(w * 1.12, .55); plate(m, [(x, z + h - .12) for x, z in o], [], .05, 'timber', T(0, d / 2 - .03))
    for s in (-1, 1): cbox(m, (s * (w / 2 - .03), 0, h / 2), (.06, d, h), 'timber', .012)
    box(m, (0, d / 2 - .015, h / 2), (w - .1, .03, h - .02), 'timber'); r = random.Random(seed)
    for i, z in enumerate((.1, .53, .93, 1.33, 1.73, 2.13, h - .03)):
        box(m, (0, 0, z), (w - .1, d - .02, .04), 'timber')
        if i < 6:
            k = r.random()
            if k < .72 or i in (2, 3): books_row(m, w - .16, z + .02, .02, .24, seed * 31 + i)
            elif k < .86:
                for x in (-.35, 0, .33): m.merge(jar(r.randrange(99)), T(x, 0, z + .02, 0, .8))
            else: m.merge(book_stack(4, seed + i), T(-.3, 0, z + .02)); bell(m, .09, .17, 'brass', 10, T(.05, 0, z + .02)); m.merge(book_stack(3, seed + 9), T(.36, 0, z + .02, 90))
    bell(m, .10, .19, 'copper', 10, T(0, 0, h + .02)); return m
@P
def jar(seed=0):
    m = MB(); c = ['rust', 'mustard', 'frost', 'rose', 'teal', 'cream'][seed % 6]; lathe(m, [(.055, 0), (.065, .02), (.065, .13), (.045, .16)], 'enamel:' + c, 9); cyl(m, (0, 0, .16), .05, .025, 'brass', 9); return m
@P
def crate():
    m = MB(); w = .7
    for s in (-1, 1):
        for i in range(4):
            z = .09 + i * .165; box(m, (0, s * w / 2, z), (w, .025, .15), 'timber'); box(m, (s * w / 2, 0, z), (.025, w, .15), 'timber')
        for t in (-1, 1): box(m, (s * (w / 2 - .02), t * (w / 2 + .02), .33), (.07, .03, .66), 'timber')
    box(m, (0, 0, .04), (w, w, .03), 'timber'); box(m, (0, 0, .5), (w - .04, w - .04, .02), 'paint:umber')
    for i in range(7): bell(m, .11, .2, R.choice(['brass', 'verdigris', 'copper']), 9, T(R.uniform(-.22, .22), R.uniform(-.22, .22), .5, R.uniform(0, 90), 1, R.uniform(-50, 50), R.uniform(-40, 40)), False)
    return m
@P
def barrel():
    m = MB(); lathe(m, [(.27, 0), (.33, .2), (.35, .42), (.33, .64), (.27, .85), (.25, .85), (.25, .8)], 'timber', 14)
    for z, r in ((.1, .305), (.27, .343), (.57, .343), (.74, .305)): lathe(m, [(r, z - .025), (r + .008, z - .025), (r + .008, z + .025), (r, z + .025)], 'iron', 14, loop=True)
    return m
@P
def trunk():
    m = MB(); cbox(m, (0, 0, .22), (1.0, .5, .44), 'leather', .02); lathe(m, [(0, -.5), (.25, -.5), (.25, .5), (0, .5)], 'leather', 8, 0, 180, xf=T(0, 0, .45, 0, 1, 0, 90) @ T(rz=90), loop=True)
    for x in (-.36, .36): box(m, (x, 0, .22), (.06, .515, .45), 'brass')
    box(m, (0, -.26, .4), (.12, .03, .16), 'brass'); return m
@P
def suitcases():
    m = MB(); z = 0
    for i, (w, d, h, c) in enumerate(((.85, .5, .24, 'paint:umber'), (.7, .44, .2, 'paint:teal'), (.56, .38, .17, 'leather'), (.4, .3, .14, 'paint:mustard'))):
        X = T(0, 0, z, (-6, 9, -14, 22)[i]); cbox(m, (0, 0, h / 2), (w, d, h), c, .03, X); tube(m, [(-.07, -d / 2, h * .6), (-.05, -d / 2 - .05, h * .6), (.05, -d / 2 - .05, h * .6), (.07, -d / 2, h * .6)], .01, 'brass', 5, xf=X)
        for x in (-w * .32, w * .32): box(m, (x, 0, h / 2), (.03, d + .008, h + .008), 'brass', X)
        z += h
    return m
@P
def gift(seed=0):
    m = MB(); r = random.Random(seed); w, d, h = r.uniform(.25, .5), r.uniform(.25, .45), r.uniform(.18, .45); a, b = r.sample(['red', 'teal', 'plum', 'cream', 'mustard', 'navy'], 2); cbox(m, (0, 0, h / 2), (w, d, h), 'paint:' + a, .008)
    box(m, (0, 0, h / 2), (.05, d + .01, h + .01), 'paint:' + b); box(m, (0, 0, h / 2), (w + .01, .05, h + .01), 'paint:' + b)
    for s in (-1, 1): tube(m, [(0, 0, h), (s * .06, .01, h + .07), (s * .11, 0, h + .05), (s * .07, -.01, h + .01), (0, 0, h)], .012, 'paint:' + b, 4)
    return m
@P
def lantern():
    m = MB(); lathe(m, [(.13, 0), (.13, .03), (.10, .05)], 'copper', 8); cyl(m, (0, 0, .05), .075, .2, 'glow:warm', 8); lathe(m, [(.14, .25), (.11, .31), (.07, .38), (.03, .42)], 'copper', 8)
    for i in range(4): box(m, (*pol(.1, i * 90 + 45)[:2], .15), (.014, .014, .21), 'copper')
    tube(m, [(.07 * math.cos(t), 0, .42 + .08 * math.sin(t)) for t in ln(0, math.pi, 6)], .008, 'iron', 4); return m
@P
def chandelier():
    """Wheel of nine bells around a lantern core. Origin = top of chain."""
    m = MB(); tube(m, [(0, 0, 0), (0, 0, -3)], .025, 'iron', 5); lathe(m, [(1.45, -3.9), (1.55, -3.9), (1.55, -3.78), (1.45, -3.78)], 'timber', 24, loop=True); lathe(m, [(1.55, -3.88), (1.58, -3.88), (1.58, -3.8), (1.55, -3.8)], 'copper', 24, loop=True)
    for i in range(3): tube(m, [(0, 0, -2.9), pol(1.5, i * 120, -3.8)], .015, 'iron', 4)
    for i in range(3): box(m, (0, 0, -3.84), (3, .07, .07), 'timber', T(rz=i * 60))
    for i in range(9):
        x, y, _ = pol(1.5, i * 40); bell(m, .13 + .02 * (i % 3), .24 + .04 * (i % 3), 'copper' if i % 2 else 'brass', 10, T(x, y, -4.22 - .04 * (i % 3))); candle(m, *pol(1.5, i * 40 + 20, -3.78), .2, .035)
    bell(m, .42, .7, 'copper', 16, T(0, 0, -4.45)); ball(m, (0, 0, -4.4), .2, 'glow:warm'); return m
@P
def armchair():
    m = MB(); lathe(m, [(.32, .1), (.52, .1), (.54, .42), (.5, .47), (0.0, .5)], 'leather', 16)
    prof = [(.42, .40), (.56, .40), (.60, .72), (.66, .80), (.62, .88), (.52, .86), (.47, .7)]; lathe(m, prof, 'leather', 14, -28, 208, loop=True)
    o = [(x, z + .4) for x, z in bell_outline(1.02, 1.15)][1:-1]; plate(m, o, [], .13, 'leather', T(0, .5, 0, 0, 1, -9)); tube(m, [(x, 0, z) for x, z in o], .035, 'copper', 6, xf=T(0, .5, 0, 0, 1, -9))
    for i in range(4): lathe(m, [(.02, 0), (.045, .03), (.03, .12)], 'brass', 7, xf=T(*pol(.36, 45 + 90 * i)))
    cbox(m, (0, .26, .66), (.42, .14, .36), 'quilt', .06, T(0, 0, 0, 0, 1, -14)); return m
@P
def stool():
    m = MB(); lathe(m, [(.17, .5), (.2, .52), (.19, .58)], 'leather', 12)
    for i in range(3): a = 120 * i; tube(m, [pol(.13, a, .52), pol(.16, a, .3), pol(.24, a, .02)], [.022, .018, .026], 'timber', 6)
    lathe(m, [(.155, .22), (.175, .22), (.175, .245), (.155, .245)], 'copper', 12, loop=True); return m
@P
def low_table():
    m = MB(); bell(m, .55, .40, 'verdigris', 18, None, False, False); lathe(m, [(.72, .40), (.75, .42), (.75, .46), (.72, .48)], 'timber', 20); lathe(m, [(.75, .415), (.77, .415), (.77, .465), (.75, .465)], 'copper', 20, loop=True)
    m.merge(teapot(), T(-.2, .1, .48, 40)); m.merge(mug(), T(.15, -.2, .48)); m.merge(mug(), T(.32, .1, .48, 130)); m.merge(book_stack(3, 5), T(.1, .38, .48)); candle(m, -.45, -.2, .48, .12, .03); return m
@P
def teapot():
    m = MB(); lathe(m, [(.07, 0), (.12, .05), (.12, .11), (.06, .17), (.07, .175), (.02, .2), (.02, .22)], 'enamel:teal', 12); tube(m, [(.1, 0, .07), (.17, 0, .1), (.2, 0, .17)], [.025, .018, .013], 'enamel:teal', 6); tube(m, [(-.1, 0, .13), (-.19, 0, .14), (-.18, 0, .06), (-.11, 0, .05)], .011, 'brass', 5); return m
@P
def mug():
    m = MB(); lathe(m, [(0, .02), (.032, .02), (.038, .1), (.044, .1), (.038, 0), (0, 0)], 'enamel:' + R.choice(['cream', 'rust', 'teal']), 9); tube(m, [(.04, 0, .08), (.07, 0, .07), (.065, 0, .035), (.038, 0, .025)], .007, 'enamel:cream', 4); return m
@P
def long_clock():
    """Tall leaning case clock with a bell-shaped hood."""
    m = MB(); X = T(0, 0, 0, 0, 1, 0, 3); lathe(m, [(.33, 0), (.36, .06), (.30, .14)], 'timber', 6, xf=X); lathe(m, [(.24, .12), (.20, .8), (.22, 1.5), (.30, 1.62)], 'timber', 6, xf=X)
    plate(m, [(x, z + 1.55) for x, z in bell_outline(.95, .95)], [], .3, 'timber', X); tube(m, [(x, -.16, z + 1.55) for x, z in bell_outline(.95, .95)], .025, 'brass', 5, xf=X)
    s = .25; quad(m, [(-s, -.158, 1.72), (s, -.158, 1.72), (s, -.158, 2.22), (-s, -.158, 2.22)], 'dial', xf=X); bell(m, .13, .22, 'brass', 10, X @ T(0, 0, 2.5)); tube(m, [(0, -.23, 1.4), (.04, -.23, .75)], .01, 'brass', 4, xf=X); lathe(m, [(.09, -.01), (.09, .01)], 'brass', 12, xf=X @ T(.04, -.24, .7, 0, 1, 90)); return m
@P
def wall_clock():
    m = MB(); lathe(m, [(.95, -.06), (1.12, -.06), (1.16, .02), (1.08, .1), (.95, .06)], 'copper', 28, xf=T(rx=90), loop=True); quad(m, [(-1, -.02, -1), (1, -.02, -1), (1, -.02, 1), (-1, -.02, 1)], 'dial')
    for s in (-1, 1): bell(m, .28, .42, 'brass', 12, T(s * .75, 0, 1.0, 0, 1, 0, s * 32))
    return m
@P
def gramophone():
    m = MB(); cbox(m, (0, 0, .12), (.44, .44, .24), 'timber', .02); cyl(m, (0, 0, .24), .17, .015, 'paint:black', 16); cyl(m, (0, 0, .255), .05, .004, 'paint:red', 10); tube(m, [(.17, .17, .24), (.17, .2, .45), (.1, .16, .55), (.02, .06, .62)], [.018, .02, .03, .045], 'brass', 7)
    lathe(m, [(.04, 0), (.08, .14), (.17, .28), (.36, .38), (.35, .39), (.15, .3), (.06, .15), (.02, .01)], 'copper', 14, loop=True, xf=T(.02, .06, .6, 0, 1, 58)); return m
@P
def globe():
    m = MB(); lathe(m, [(.22, 0), (.2, .04), (.03, .08), (.025, .4)], 'timber', 10); ball(m, (0, 0, .72), .27, 'enamel:navy', 14, 8); tube(m, [(.31 * math.cos(t), 0, .72 + .31 * math.sin(t)) for t in ln(-1.9, 1.9, 12)], .014, 'brass', 5)
    for i in range(8): a = i * 47; e = R.uniform(-.9, .9); lathe(m, [(R.uniform(.05, .11), 0), (.03, .012)], 'enamel:mustard', 6, xf=T(0, 0, .72, a, 1, 0, 90 - math.degrees(e)) @ T(0, 0, .262))
    return m
@P
def telescope():
    m = MB()
    for i in range(3): tube(m, [(0, 0, 1.15), pol(.5, i * 120 + 30, 0)], [.03, .02], 'timber', 5)
    X = T(0, 0, 1.28, 0, 1, -28); lathe(m, [(.05, -.6), (.05, -.35), (.075, -.35), (.075, .1), (.1, .1), (.1, .75), (.125, .75), (.125, .85), (.1, .85), (.1, .8)], 'brass', 12, xf=X @ T(rx=90)); ball(m, (0, 0, 1.18), .08, 'copper'); return m
@P
def desk():
    m = MB(); arcslab(m, (0, 1.5, 0), 1.35, 2.1, 232, 308, .74, .8, 'timber', 10)
    for a in (238, 302): x, y, _ = pol(1.72, a, 0, (0, 1.5)); cbox(m, (0, 0, .37), (.42, .6, .74), 'timber', .02, T(x, y, 0, a - 270)); [box(m, (0, -.31, z), (.34, .03, .18), 'timber', T(x, y, 0, a - 270)) or None for z in (.16, .38, .6)]; [ball(m, (0, -.34, z), .02, 'brass', 6, 4, T(x, y, 0, a - 270)) for z in (.16, .38, .6)]
    for i in range(6): X = T(R.uniform(-.6, .6), R.uniform(-.42, -.15), .803 + i * .001, R.uniform(-40, 40)); k = i % 4 / 4; quad(m, [(-.15, -.15, 0), (.15, -.15, 0), (.15, .15, 0), (-.15, .15, 0)], 'pictures', ((k, .5), (k + .25, .5), (k + .25, 1), (k, 1)), X)
    m.merge(book_stack(5, 3), T(.75, .05, .8)); candle(m, -.7, 0, .8, .2, .03); m.merge(lantern(), T(-.85, .18, .8)); return m
@P
def bed():
    m = MB(); lathe(m, [(1.25, 0), (1.3, .12), (1.22, .3), (1.32, .42), (1.18, .42), (1.18, .3), (0, .3)], 'timber', 24); lathe(m, [(1.17, .3), (1.2, .5), (1.08, .6), (0, .64)], 'paint:cream', 24)
    n = 24; V = [(0, 0, .69)]; F = []; U = []
    for k, (r, z) in enumerate(((.7, .7), (1.12, .64), (1.28, .52), (1.35, .28))): V += [(r * math.cos(TAU * j / n), r * math.sin(TAU * j / n) - .12 * (r > 0), z + .025 * math.sin(j * 2.7 + k)) for j in range(n)]
    keep = [j for j in range(n) if not 3 <= j <= 8]; F = [(0, 1 + j, 1 + (j + 1) % n) for j in keep] + [(1 + k*n + j, 1 + (k+1)*n + j, 1 + (k+1)*n + (j+1) % n, 1 + k*n + (j+1) % n) for k in range(3) for j in keep]
    m.add(V, F, 'quilt', [[(V[i][0] / 2.8 + .5, V[i][1] / 2.8 + .5) for i in f] for f in F], closed=False)
    for s in (-1, 1): ball(m, (s * .38, .72, .76), .3, 'cloth', 12, 6, T(0, 0, 0, s * -8), .42)
    o = bell_outline(2.3, 1.7); plate(m, [(x, z + .2) for x, z in o], [], .1, 'timber', T(0, 1.2)); tube(m, [(x, 0, z + .2) for x, z in o], .05, 'copper', 6, xf=T(0, 1.2)); bell(m, .16, .28, 'brass', 12, T(0, 1.2, 1.92))
    for i in range(8): # canopy cloth hung from a ring
        a0, a1 = 20 + i * 17.5, 20 + (i + 1) * 17.5; p = [pol(1.42, a0, .1), pol(1.42, a1, .1), pol(.35, a1, 3.3), pol(.35, a0, 3.3)]; mid = [pol(1.02, a0 , 1.9), pol(1.02, a1, 1.9)]; c = swatch_uv('plum' if i % 2 else 'rust')
        V = p[:2] + mid[::-1] + p[2:]; m.add(V, [(0, 1, 2, 3), (3, 2, 4, 5), (3, 2, 1, 0), (5, 4, 2, 3)], 'paint', [[c] * 4] * 4, closed=False)
    lathe(m, [(.33, 3.28), (.38, 3.28), (.38, 3.36), (.33, 3.36)], 'copper', 16, loop=True); return m
@P
def wardrobe():
    m = MB(); o = bell_outline(1.7, 2.5); plate(m, [(x, z + .1) for x, z in o], [], .62, 'timber'); tube(m, [(x, -.32, z + .1) for x, z in o], .04, 'copper', 6); box(m, (0, -.32, 1.25), (.03, .03, 2.2), 'copper')
    for s in (-1, 1): ball(m, (s * .09, -.35, 1.2), .035, 'brass', 7, 4); plate(m, [(x * .5 + s * .34, z * .55 + .55) for x, z in bell_outline(.8, 2)], [], .03, 'verdigris', T(0, -.32)); [ball(m, (s * .6, t * .22, .05), .07, 'brass', 7, 4) for t in (-1, 1)]
    return m
@P
def stove():
    """Round-bellied enamel range."""
    m = MB(); lathe(m, [(.5, .14), (.62, .24), (.66, .5), (.60, .82), (.64, .86), (.64, .92)], 'enamel:teal', 18); arcslab(m, (0, 0, 0), .60, .69, 0, 360, .84, .87, 'brass', 18)
    for i in range(4): lathe(m, [(.05, 0), (.035, .08), (.07, .16)], 'iron', 7, xf=T(*pol(.42, 45 + 90 * i)))
    X = T(0, -.6, 0, 0, 1, -4); plate(m, [(x, z + .28) for x, z in bell_outline(.52, .44)], [], .12, 'iron', X); plate(m, [(x, z + .35) for x, z in bell_outline(.34, .24)], [], .04, 'ember', T(0, -.655, 0, 0, 1, -4)); tube(m, [(-.2, -.1, .76), (.2, -.1, .76)], .015, 'brass', 6, xf=X)
    for x, y in ((-.27, -.1), (.27, -.1), (0, .3)): cyl(m, (x, y, .92), .17, .015, 'iron', 12)
    m.merge(kettle(), T(-.27, -.1, .935, 40)); m.merge(pot(), T(.27, -.1, .935)); tube(m, [(0, .42, .9), (0, .42, 1.7), (.12, .5, 2.05), (0, .7, 2.5), (0, .72, 3.6)], .11, 'copper', 10)
    for z in (1.1, 1.55): lathe(m, [(.11, z), (.135, z), (.135, z + .05), (.11, z + .05)], 'brass', 10, xf=T(0, .42), loop=True)
    return m
@P
def kettle():
    m = MB(); lathe(m, [(.13, 0), (.15, .03), (.12, .14), (.05, .18), (.02, .2), (.025, .23)], 'copper', 12); tube(m, [(.11, 0, .07), (.19, 0, .12), (.22, 0, .18)], [.03, .02, .014], 'copper', 6); tube(m, [(-.09, 0, .15), (-.08, 0, .28), (.08, 0, .28), (.09, 0, .15)], .011, 'iron', 5); return m
@P
def pot():
    m = MB(); lathe(m, [(0, .02), (.13, .02), (.14, .17), (.155, .17), (.145, 0), (0, 0)], 'copper', 12); cyl(m, (0, 0, .12), .135, .01, 'paint:rust', 12); tube(m, [(.15, 0, .15), (.36, 0, .17)], .012, 'iron', 5); return m
@P
def icebox():
    m = MB(); lathe(m, [(.40, .08), (.46, .14), (.46, 1.5), (.38, 1.68), (.2, 1.76)], 'enamel:cream', 14, rs=(1, .85)); 
    for z, h in ((.2, .75), (1.0, .48)): lathe(m, [(.46, z), (.485, z + .02), (.485, z + h - .02), (.46, z + h), (.45, z + h), (.45, z)], 'enamel:cream', 8, 212, 328, loop=True, rs=(1, .85)); box(m, (.24, -.40, z + h * .6), (.03, .06, .18), 'brass')
    for i in range(4): cyl(m, (*pol(.33, 45 + 90 * i)[:2], 0), .035, .1, 'iron', 7)
    lathe(m, [(.462, .96), (.475, .96), (.475, .985), (.462, .985)], 'brass', 14, loop=True, rs=(1, .85)); m.merge(crumb_cake(), T(0, 0, 1.76, 0, .8)); return m
@P
def crumb_cake():
    m = MB(); lathe(m, [(.05, 0), (.07, .01), (.02, .06), (.18, .09), (.18, .1)], 'enamel:white', 12); cyl(m, (0, 0, .1), .15, .08, 'paint:umber', 12); lathe(m, [(.155, .17), (.16, .19), (.14, .21)], 'paint:white', 12)
    for i in range(5): ball(m, pol(.1, 72 * i, .215), .018, 'enamel:red', 6, 4)
    return m
@P
def round_table():
    m = MB(); lathe(m, [(.95, .72), (1.0, .74), (1.0, .78), (.96, .8)], 'timber', 24); lathe(m, [(.45, 0), (.40, .06), (.14, .2), (.11, .45), (.2, .68), (.35, .72)], 'timber', 12); lathe(m, [(1.0, .735), (1.02, .735), (1.02, .785), (1.0, .785)], 'copper', 24, loop=True)
    for i in range(4): x, y, _ = pol(.72, 90 * i + 20); lathe(m, [(.05, 0), (.12, .015), (.125, .022)], 'enamel:cream', 12, xf=T(x, y, .8)); m.merge(mug(), T(*pol(.7, 90 * i + 45, .8)))
    m.merge(crumb_cake(), T(0, 0, .8, 0, 1.3)); [candle(m, *pol(.38, a, .8), .22, .02) for a in (60, 180, 300)]; return m
@P
def pan_rack():
    """Hanging ring of pans. Origin = ceiling hook."""
    m = MB(); lathe(m, [(.7, -1.5), (.74, -1.5), (.74, -1.46), (.7, -1.46)], 'iron', 18, loop=True)
    for i in range(3): tube(m, [(0, 0, 0), pol(.72, 120 * i, -1.48)], .01, 'iron', 4)
    for i in range(7):
        x, y, _ = pol(.72, i * 51); tube(m, [(x, y, -1.48), (x, y, -1.85)], .009, 'iron', 4); lathe(m, [(0, 0), (.11 + .02 * (i % 3), 0), (.14 + .02 * (i % 3), .06), (.13 + .02 * (i % 3), .06), (.1, .01), (0, .01)], 'copper' if i % 2 else 'iron', 12, xf=T(x, y, -2.0, i * 51, 1, 0, 80))
    return m
@P
def anvil():
    m = MB(); cyl(m, (0, 0, 0), .28, .5, 'timber', 12, .25); cbox(m, (0, 0, .55), (.38, .26, .1), 'iron', .02); cbox(m, (0, 0, .64), (.22, .15, .12), 'iron', .02); cbox(m, (0, 0, .75), (.52, .2, .12), 'iron', .015); lathe(m, [(.085, 0), (.06, .16), (.01, .3)], 'iron', 8, xf=T(.25, 0, .76, 0, 1, 0, 90)); box(m, (-.1, 0, .84), (.24, .07, .07), 'iron', T(rz=20)); tube(m, [(-.1, .04, .84), (.0, .4, .86)], .014, 'timber', 5); return m
@P
def furnace():
    """Bell-founder's furnace: masonry dome banded in iron, glowing mouth, crooked copper flue."""
    m = MB(); lathe(m, [(1.35, 0), (1.35, .5), (1.2, .55), (1.15, 1.3), (.95, 1.9), (.5, 2.35), (.3, 2.5)], 'masonry', 18)
    for r, z in ((1.23, .6), (1.18, 1.25), (.98, 1.88)): lathe(m, [(r - .05, z), (r + .02, z), (r + .02, z + .09), (r - .05, z + .09)], 'iron', 18, loop=True)
    X = T(0, -1.13, .55, 0, 1, -3); o = bell_outline(1.05, 1.0); plate(m, [(x * 1.25, z * 1.18) for x, z in o], [], .24, 'copper', X); plate(m, o, [], .05, 'ember', X @ T(0, -.12)); flame(m, .3, .6, 2, X @ T(0, -.18, .02)); tube(m, [(0, 0, 2.4), (0, 0, 2.9), (-.35, .2, 3.3), (-.3, .5, 3.9), (0, .8, 5.2)], .26, 'copper', 12); return m
@P
def crucible_crane():
    m = MB(); cyl(m, (0, 0, 0), .16, 3.3, 'timber', 8, .12); box(m, (.95, 0, 3.1), (2.2, .14, .18), 'timber'); tube(m, [(.05, 0, 2.2), (.6, 0, 2.6), (.95, 0, 3.05)], .06, 'timber', 6); tube(m, [(1.75, 0, 3.05), (1.75, 0, 1.55)], .018, 'iron', 4); tube(m, [(1.75 + .33 * math.cos(t), 0, 1.15 + .42 * math.sin(t)) for t in ln(0, math.pi, 8)], .02, 'iron', 5)
    lathe(m, [(0, .62), (.24, .62), (.34, 1.2), (.38, 1.2), (.3, .56), (0, .54)], 'iron', 14, xf=T(1.75)); cyl(m, (1.75, 0, 1.08), .325, .02, 'ember', 14); lathe(m, [(.3, 0), (.34, .03), (.34, .1)], 'iron', 12); return m
@P
def workbench():
    m = MB(); cbox(m, (0, 0, .86), (2.6, .8, .1), 'timber', .02); [cbox(m, (x, y, .4), (.13, .13, .82), 'timber', .015) for x in (-1.15, 1.15) for y in (-.28, .28)]; box(m, (0, 0, .25), (2.4, .65, .05), 'timber')
    for i, x in enumerate((-.95, -.45, .1)): bell(m, .13 + .04 * i, .24 + .07 * i, ('brass', 'verdigris', 'copper')[i], 12, T(x, .1, .91))
    for i in range(6): x = .4 + i * .13; tube(m, [(x, -.25, .925), (x + .04, .12, .925)], .012, 'timber', 5); box(m, (x + .05, .17, .93), (.06, .1, .04), 'iron')
    m.merge(crate(), T(-.6, 0, .28, 5, .62)); m.merge(jar(3), T(.3, .05, .275, 0, 1.6)); m.merge(jar(1), T(.7, -.05, .275, 0, 1.7)); m.merge(lantern(), T(1.12, .2, .91)); return m
@P
def bell_rack():
    m = MB(); [tube(m, [(s * 1.5, t * .45, 0), (s * 1.42, 0, 2.3)], .055, 'timber', 6) for s in (-1, 1) for t in (-1, 1)]; box(m, (0, 0, 2.28), (3.2, .14, .16), 'timber'); x = -1.12
    for i, r in enumerate((.36, .29, .23, .18, .14)): bell(m, r, r * 1.6, ('copper', 'verdigris', 'brass')[i % 3], 14, T(x, 0, 2.14 - r * 1.85)); x += r + .29
    return m
@P
def carillon():
    """The house instrument: thirteen bells on a crooked arch frame with a lever console."""
    m = MB(); arch = lambda s: [(2.3 * s * math.cos(t), 0, .15 + 3.55 * s * math.sin(t) + .2 * math.sin(3 * t)) for t in ln(0, math.pi, 17)]
    for y in (-.22, .22): tube(m, arch(1), .08, 'timber', 7, xf=T(0, y)); tube(m, arch(.70), .055, 'timber', 6, xf=T(0, y))
    A = arch(1); B = arch(.70)
    for k in range(1, 16, 1): tube(m, [(A[k][0], -.26, A[k][2]), (A[k][0], .26, A[k][2])], .03, 'copper', 5) 
    for k in range(9): p = A[k + 4]; r = .30 - .022 * k; bell(m, r, r * 1.6, 'copper' if k % 2 else 'brass', 14, T(p[0], 0, p[2] - .06 - r * 1.85))
    cbox(m, (0, -.1, .55), (1.9, .62, .18), 'timber', .03); [cbox(m, (s * .82, -.05, .24), (.14, .5, .48), 'timber', .02) for s in (-1, 1)]
    for i in range(11): x = -.8 + i * .16; tube(m, [(x, 0, .62), (x, -.34, .72)], .016, 'timber', 5); ball(m, (x, -.36, .725), .032, 'enamel:cream' if i % 3 else 'enamel:rust', 7, 4); tube(m, [(x, .05, .64), (x * 1.6, .02, 2.2 + .35 * math.cos(x * 1.5))], .004, 'iron', 3)
    plate(m, [(x, z + .62) for x, z in bell_outline(1.1, .62)], [], .04, 'verdigris', T(0, .16)); quad(m, [(-.24, .13, .7), (.24, .13, .7), (.24, .13, 1.1), (-.24, .13, 1.1)], 'pictures', ((0, .5), (.25, .5), (.25, 1), (0, 1))); return m
@P
def coal_heap():
    m = MB()
    for i in range(34): r = R.uniform(0, .75); a = R.uniform(0, 360); s = R.uniform(.1, .2); lathe(m, [(s * .7, -s * .6), (s, 0), (s * .5, s * .7)], 'basalt', 5, xf=T(*pol(r, a, max(0, .5 - r * .7) + .04), R.uniform(0, 360), 1, R.uniform(-40, 40)))
    return m
@P
def fir_tree(h=5.2, r=1.75, mat='fir', deco=True, lean=.35, tiers=13):
    m = MB(); q = random.Random(int(h * 10)); bend = lambda z: (lean * math.sin(z / h * 4.2) , lean * .5 * math.sin(z / h * 6)); pts = [(*bend(z), z) for z in ln(0, h * .97, 8)]; tube(m, pts, ln(.13, .02, 8), 'timber', 7); L = []
    for i in range(tiers):
        t = i / (tiers - 1); z = h * (.13 + .84 * t); rr = r * (1 - t) ** .85 + .14; n = max(5, int(12 * (1 - t) + 4)); cx, cy = bend(z)
        for j in range(n):
            a = 360 / n * (j + .5 * (i % 2)) + q.uniform(-9, 9); l = rr * q.uniform(.85, 1.1); w = l * .52 + .1; d = l * .42; X = T(cx, cy, z, a); V = [(0, -w * .6, .06), (0, w * .6, .06), (l * .55, w, -.02 * l), (l * .55, -w, -.02 * l), (l, w * .9, -d), (l, -w * .9, -d)]
            m.add(V, [(0, 3, 2, 1), (3, 5, 4, 2)], mat, [[(.2, 1), (0, .5), (1, .5), (.8, 1)], [(0, .5), (0, 0), (1, 0), (1, .5)]], X, closed=False)
            if deco and q.random() < .62: L.append(X @ Vector((l * .93, 0, -d * .95)))
    if deco:
        for k, p in enumerate(L):
            if k % 3 == 0: bell(m, .075, .12, ('brass', 'copper')[k % 2], 8, T(p.x, p.y, p.z - .15), False)
            elif k % 3 == 1: ball(m, (p.x, p.y, p.z - .09), q.uniform(.055, .085), 'enamel:' + q.choice(['red', 'plum', 'teal', 'amber']), 8, 5)
            else: ball(m, (p.x, p.y, p.z - .02), .032, 'glow:' + q.choice(GLOWS + ['warm', 'warm']), 6, 4)
        for turn in range(1): tube(m, [(bend(h * (.14 + .8 * t))[0] + (r * 1.0 * (1 - t) ** .85 + .12) * math.cos(t * 31), bend(h * (.14 + .8 * t))[1] + (r * 1.0 * (1 - t) ** .85 + .12) * math.sin(t * 31), h * (.12 + .8 * t) - .28 * (1 - t)) for t in ln(0, 1, 90)], .018, 'brass', 4)
        x, y = bend(h * .97); bell(m, .2, .32, 'brass', 12, T(x, y, h * .97, 0, 1, 0, 12)); ball(m, (x, y, h * .97 - .02), .07, 'glow:warm')
        lathe(m, [(0, .05), (.36, .05), (.46, .5), (.5, .5), (.42, 0), (0, 0)], 'verdigris', 14); cyl(m, (0, 0, .36), .42, .03, 'paint:umber', 12)
    return m
@P
def outdoor_fir(): return fir_tree(6.5, 1.9, 'fir_snow', False, .12, 10)
@P
def wreath(r=.55):
    m = MB(); n = 18
    for tw in (0, 60, 120):
        V = []; F = []; U = []
        for i in range(n + 1):
            a = TAU * i / n; b = math.radians(tw) + a * 1.0; d = .2 * r / .55
            for s in (-1, 1): q = r + s * d * math.cos(b); V.append((q * math.cos(a), s * d * math.sin(b) * .7, q * math.sin(a)))
        for i in range(n): F.append((2*i, 2*i+1, 2*i+3, 2*i+2)); u = i / 4.5; U.append([(u, 0), (u, 1), (u + 1/4.5, 1), (u + 1/4.5, 0)])
        m.add(V, F, 'garland', U, closed=False)
    for i in range(9): x, _, z = r * math.cos(i * .7), 0, r * math.sin(i * .7); ball(m, (x, -.13, z), .035, 'enamel:red', 7, 4)
    bell(m, .13, .2, 'brass', 10, T(0, -.12, -r - .14)); return m
@P
def picture(k=0):
    m = MB(); w, h = (.62, .62) if k % 2 else (.5, .72); u, v = k % 4 / 4, k // 4 % 2 / 2; o = [(-w/2-.07, -h/2-.07), (w/2+.07, -h/2-.07), (w/2+.07, h/2+.07), (-w/2-.07, h/2+.07)]; i = [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]; plate(m, o, [i], .06, ('brass', 'timber', 'copper')[k % 3]); quad(m, [(x, -.005, z) for x, z in i], 'pictures', ((u, v), (u + .25, v), (u + .25, v + .5), (u, v + .5))); return m
@P
def mittens():
    """Row of odd mittens on a line, ~2.4 m wide."""
    m = MB(); L = [(x, 0, -.12 * (1 - (x / 1.2) ** 2)) for x in ln(-1.2, 1.2, 9)]; tube(m, L, .01, 'paint:umber', 4)
    for i in range(6): x = -1.0 + i * .4; z = -.12 * (1 - (x / 1.2) ** 2); c = CL[i % 7]; s = 1 if i % 2 else -1; plate(m, [(-.08, 0), (-.09, -.2), (-.11, -.34), (-.06, -.43), (.05, -.43), (.1, -.35), (.1, -.27), (.17, -.29), (.19, -.22), (.1, -.14), (.08, 0)][::1], [], .05, 'paint:' + c, T(x, 0, z, 0, (s, 1, 1))); box(m, (x, 0, z - .03), (.2, .07, .08), 'paint:cream')
    return m
@P
def handcart():
    m = MB(); box(m, (0, 0, .62), (1.7, .9, .06), 'timber'); [box(m, (0, s * .45, .8), (1.7, .04, .3), 'timber') for s in (-1, 1)]; box(m, (-.85, 0, .8), (.04, .9, .3), 'timber')
    for s in (-1, 1):
        X = T(-.1, s * .54, .45, 0, 1, 90); lathe(m, [(.38, -.03), (.45, -.03), (.45, .03), (.38, .03)], 'timber', 16, xf=X, loop=True); [box(m, (0, 0, 0), (.8, .05, .035), 'timber', X @ T(rz=45 * i)) for i in range(4)]; tube(m, [(.7, s * .35, .62), (1.7, s * .3, .4)], .035, 'timber', 6)
    bell(m, .4, .62, 'verdigris', 16, T(-.3, 0, .75, 0, 1, 0, 75)); bell(m, .24, .4, 'brass', 12, T(.4, .15, .66)); m.merge(gift(4), T(.4, -.2, .65)); return m
@P
def skis():
    m = MB()
    for i, x in enumerate((-.12, .1)): tube(m, [(x, 0, 0), (x + .05, .22, 1.5), (x + .08, .28, 1.9), (x + .08, .2, 2.05)], .035, 'enamel:' + ('rust', 'teal')[i], 4)
    for x in (-.35, .4): pts = [(x + .14 * math.cos(t), .1 + (.8 + .32 * math.sin(t)) * .15, .8 + .36 * math.sin(t)) for t in ln(0, TAU, 13)[:-1]]; tube(m, pts, .014, 'timber', 5, True); [tube(m, [(x - .13, .22 , .8 + d), (x + .13, .22, .8 + d)], .005, 'leather', 3) for d in (-.15, 0, .15)]
    return m
@P
def woodpile():
    m = MB()
    for r in range(5):
        for c in range(8 - r): cyl(m, (0, 0, -.32), .095, R.uniform(.55, .68), 'timber', 7, xf=T((c - (7 - r) / 2) * .195, 0, .1 + r * .168, 0, 1, 90, 0) @ T(rz=R.uniform(0, 90)))
    return m
@P
def sacks():
    m = MB()
    for x, y, s in ((0, 0, 1), (.5, .1, .85), (.2, -.4, .7)): lathe(m, [(.22, 0), (.3, .12), (.27, .4), (.1, .56), (.07, .6), (.13, .68), (.08, .66)], 'cloth', 11, xf=T(x, y, 0, x * 90, s, x * 8)); lathe(m, [(.075, .585), (.095, .585), (.095, .615), (.075, .615)], 'paint:red', 9, xf=T(x, y, 0, x * 90, s, x * 8), loop=True)
    return m
@P
def sideboard():
    m = MB(); cbox(m, (0, 0, .45), (1.8, .55, .7), 'timber', .03); cbox(m, (0, -.02, .83), (1.95, .65, .06), 'timber', .02); [lathe(m, [(.03, 0), (.055, .04), (.04, .12)], 'brass', 7, xf=T(x, y)) for x in (-.8, .8) for y in (-.2, .2)]
    for i in range(3): x = (i - 1) * .58; plate(m, [(px + x, z + .16) for px, z in bell_outline(.5, .58)], [], .03, ('verdigris', 'copper', 'verdigris')[i], T(0, -.285)); ball(m, (x, -.32, .42), .025, 'brass', 6, 4)
    m.merge(gramophone(), T(-.5, 0, .86, 15)); m.merge(lantern(), T(.15, .05, .86)); m.merge(crumb_cake(), T(.55, 0, .86)); return m
@P
def ladder(h=2.8):
    m = MB(); [tube(m, [(s * .24, 0, 0), (s * .2, .55, h)], .028, 'timber', 6) for s in (-1, 1)]; [tube(m, [(-.23, .55 * z / h, z), (.23, .55 * z / h, z)], .017, 'copper', 5) for z in ln(.3, h - .2, 8)]; return m
@P
def lamp_post():
    m = MB(); lathe(m, [(.2, 0), (.16, .1), (.07, .3), (.05, 1.4)], 'iron', 8); tube(m, [(0, 0, 1.3), (.03, 0, 2.2), (.25, 0, 2.75), (.6, 0, 2.7), (.7, 0, 2.5)], [.05, .045, .04, .035, .03], 'iron', 7); m.merge(lantern(), T(.7, 0, 1.75, 0, 1.6)); ball(m, (.25, 0, 2.8), .14, 'snow', 8, 5, sz=.6); return m
@P
def icicles(w=2.4, seed=0):
    m = MB(); r = random.Random(seed); n = int(w * 6)
    for i in range(n): l = r.uniform(.2, 1.3) * (1.1 - abs(i / n - .5)); s = .05 + l * .055; lathe(m, [(s, .15), (s * .8, -l * .2), (s * .45, -l * .6), (.004, -l)], 'ice', 6, xf=T(-w / 2 + w * i / n + r.uniform(-.05, .05), r.uniform(-.15, .15)))
    return m
@P
def hammock():
    m = MB(); V = []; F = []; U = []
    for i in range(11):
        t = i / 10; w = .5 * math.sin(math.pi * min(max(t, .04), .96)) ** .4
        for j in range(5): s = j / 2 - 1; V.append((-1.5 + 3 * t, s * w, 1.5 - .75 * math.sin(math.pi * t) + .18 * s * s))
    for i in range(10):
        for j in range(4): f = (i*5+j, (i+1)*5+j, (i+1)*5+j+1, i*5+j+1); g = [(V[k][0] / 1.4, V[k][1] / 1.4) for k in f]; F += [f, f[::-1]]; U += [g, g[::-1]]
    m.add(V, F, 'quilt', U, closed=False)
    for s in (-1, 1): tube(m, [(s * 1.5, 0, 1.62), (s * 1.9, 0, 1.8)], .015, 'cloth', 4); tube(m, [(s * 1.95, -.4, 0), (s * 1.9, 0, 1.95)], .05, 'timber', 6); tube(m, [(s * 1.95, .4, 0), (s * 1.9, 0, 1.95)], .05, 'timber', 6)
    return m
@P
def sink():
    m = MB(); lathe(m, [(0, -.12), (.2, -.12), (.27, .02), (.31, .02), (.31, -.0), (.23, -.17), (0, -.17)], 'copper', 14); tube(m, [(0, .34, 0), (0, .34, .34), (0, .22, .42), (0, .06, .38), (0, .04, .3)], .022, 'brass', 7); [ball(m, (s * .12, .34, .05), .035, 'brass', 7, 4) for s in (-1, 1)]; return m
