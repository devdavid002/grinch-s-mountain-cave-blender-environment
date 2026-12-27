"""Flood-fills a 0.35 m radius / 1.8 m tall player capsule over the COLLISION meshes only and reports which areas are reachable on foot."""
import bpy, sys, math, collections, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1]); V = []; F = []
for o in bpy.data.collections['EBH_90_Collision'].objects:
    b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [tuple(i + b for i in p.vertices) for p in o.data.polygons]
B = BVHTree.FromPolygons(V, F); S = .25; DN = Vector((0, 0, -1)); UPV = Vector((0, 0, 1)); t = time.time()
def ground(x, y, z):
    h = B.ray_cast(Vector((x, y, z + .62)), DN, 1.25); return h[0].z if h[0] else None
def clear(x, y, z):
    if B.ray_cast(Vector((x, y, z + .3)), UPV, 1.5)[0]: return False
    for k in (.72, 1.15, 1.5):
        n = B.find_nearest(Vector((x, y, z + k)), .34)
        if n[0]: return False
    return True
start = (0, -120); seen = {}; q = collections.deque(); z = ground(0, -30, .3); q.append((*start, z)); seen[(*start, round(z))] = z
while q:
    i, j, z = q.popleft()
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = (i + a, j + b); x, y = n[0] * S, n[1] * S
        if abs(x) > 30 or not -45 < y < 20: continue
        g = ground(x, y, z)
        if g is None or abs(g - z) > .45 or (*n, round(g)) in seen or not clear(x, y, g): continue
        seen[(*n, round(g))] = g; q.append((*n, g))
T = dict(entrance=(0,-14,0), hall_fireside=(0,1.0,0), carillon=(-6.2,4.6,0), kitchen=(18,-3.6,0), pantry=(23.5,7.3,0), foundry=(-19,.8,0), spiral_mid=(-4.86,-2.35,2.9), gallery_west=(-10.2,-1,4.6), gallery_east=(10.2,-1,4.6), bridge=(0,.9,5.1), lookout=(0,-14.5,4.6), balcony=(0,-18,4.6), bedroom=(-14,11,4.6), library=(14,11.2,4.6), nest=(-8.2,4.9,8.2), nest_far_end=(-4.1,7.7,8.2), back_stair=(-19.1,8.3,2.3))
bad = 0
for k, (x, y, z) in T.items():
    d = min((math.dist((i * S, j * S, g), (x, y, z)) for (i, j, _), g in seen.items())); ok = d < .9; bad += not ok; print(f'{"OK  " if ok else "FAIL"} {k:14s} nearest reachable point {d:.2f} m')
low = min(seen.values()); print(len(seen), 'cells;', round(len(seen) * S * S), 'm2 walkable; lowest z', round(low, 2), f'{time.time()-t:.0f}s'); sys.exit(bad)
