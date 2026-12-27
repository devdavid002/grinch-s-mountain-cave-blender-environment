"""
Emberbell Hollow -> FiveM source assets through Sollumz (CodeWalker XML).
  python export_fivem.py <emberbell_hollow.blend> <out_dir>      (Sollumz must be installed in this Blender)
Writes .ydr.xml / .ybn.xml / .ytyp.xml / .ymap.xml and DDS textures. Import the XMLs with CodeWalker to get binary files.
Edit WORLD_POS to move the whole map.
"""
import bpy, sys, os, math, importlib, shutil, struct, io
import numpy as np
from mathutils import Matrix, Vector
WORLD_POS = Vector((1500.0, 7900.0, 60.0))
BLEND, OUT = sys.argv[-2], sys.argv[-1]; TXD = 'ebh_txd'; INT, EXT = 'ebh_hollow_int', 'ebh_hollow_ext'
bpy.ops.wm.open_mainfile(filepath=BLEND)
MOD = None
for m in (*(f'bl_ext.{r}.{d}' for r in ('blender_org', 'user_default', 'sollumz_org') for d in ('sollumz', 'sollumz_dev') if os.path.isdir(os.path.join(bpy.utils.user_resource('EXTENSIONS'), r, d))), 'SollumzPlugin', 'Sollumz'):
    try: bpy.ops.preferences.addon_enable(module=m)
    except Exception: continue
    if m in bpy.context.preferences.addons: MOD = m; break
assert MOD, 'Sollumz add-on not found'
sz = lambda m: importlib.import_module(f'{MOD}.{m}')
SP = sz('sollumz_properties'); ST = SP.SollumType; mk_shader = sz('ydr.gta5.shader_materials').create_shader; DH = sz('tools.drawablehelper'); BH = sz('tools.boundhelper'); CM = sz('ybn.collision_materials'); AT = SP.ArchetypeType; AS = SP.AssetType
SC = bpy.context.scene; TEX = os.path.join(os.path.dirname(os.path.abspath(BLEND)), 'textures')
os.makedirs(OUT, exist_ok=True); STREAM = os.path.join(OUT, 'xml'); DDS = os.path.join(OUT, 'textures_dds'); [os.makedirs(d, exist_ok=True) for d in (STREAM, DDS)]
# ---------------------------------------------------------------- rooms
ROOMS = ['limbo', 'hall', 'kitchen', 'foundry', 'bedroom', 'library']
def room_of(p):
    x, y, z = p
    if y < -16.75: return 0
    if x > 13.75 and not (y > 6 and z > 4.0): return 2
    if x < -13.75 and y < 8.3 and not (y > 6 and z > 4.0 and x > -16.5): return 3
    if y > 6 and z > 3.9 and (x + 10.35) * -.731 + (y - 8.67) * .682 > 0 and x < 0 or (x < -13.75 and y >= 8.3): return 4
    if y > 6 and z > 3.9 and (x - 10.35) * .731 + (y - 8.67) * .682 > 0 and x > 0: return 5
    return 1
# ---------------------------------------------------------------- materials -> RAGE shaders
SH = {'glow': 'emissivestrong.sps', 'ember': 'emissivestrong.sps', 'flame': 'emissivestrong_alpha.sps', 'fir': 'cutout_fence.sps', 'fir_snow': 'cutout_fence.sps', 'garland': 'cutout_fence.sps', 'paint': 'default.sps', 'enamel': 'spec.sps', 'books': 'default.sps', 'dial': 'default.sps', 'pictures': 'default.sps'}
img = lambda n: bpy.data.images.load(os.path.join(TEX, n + '.png'), check_existing=True); rage = {}
for m in list(bpy.data.materials):
    k = m.name.replace('ebh_', ''); s = mk_shader(SH.get(k, 'normal_spec.sps')); d = {'paint': 'swatch', 'enamel': 'swatch'}.get(k, k)
    for sampler, suffix in (('DiffuseSampler', f'ebh_{d}_d'), ('BumpSampler', f'ebh_{d}_n'), ('SpecSampler', 'ebh_gloss_s' if k == 'enamel' else f'ebh_{d}_s')):
        n = s.node_tree.nodes.get(sampler)
        if n: n.image = img(suffix)
    m.user_remap(s); s.name = 'ebh_mat_' + k; rage[k] = s
for me in bpy.data.meshes:                                    # vertex layout wants both colour + UV under Sollumz names
    if me.color_attributes and not me.name.startswith('EBH_COL'): me.color_attributes.active_color_index = 0
# ---------------------------------------------------------------- split structure per room
def split(o, key, prefix):
    """Split a structural mesh into per-room meshes in world space; returns {room: object}."""
    me = o.data; out = {}; ids = [key(o.matrix_world @ p.center) for p in me.polygons]
    for r in sorted(set(ids)):
        c = o.copy(); c.data = me.copy(); SC.collection.objects.link(c); import bmesh; bm = bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f, i in zip(bm.faces, ids) if i != r], context='FACES'); bm.transform(o.matrix_world); bm.to_mesh(c.data); bm.free()
        c.matrix_world = Matrix(); c.name = f'{prefix}_{ROOMS[r]}' if len(set(ids)) > 1 else prefix; c.data.name = c.name; out[r] = c
    return out
C = bpy.data.collections; short = lambda n: n.lower().split('.')[0]
interior, exterior, props = [], [], []                       # (object, room)
for col in ('01_Interior_Shell', '02_Architecture', '03_Hall_Props', '04_Kitchen_Props', '05_Foundry_Props', '06_Bedroom_Props', '07_Library_Props', '08_Nest_Gallery_Props', '10_Christmas', '09_Exterior_Props', '00_Exterior_Structure'):
    for o in list(C['EBH_' + col].objects):
        if o.type != 'MESH': continue
        if 'ebh_prop' in o or o.name.startswith('EBH_door'): props.append((o, room_of(o.matrix_world.translation) if col[:2] not in ('00', '09') else 0))
        elif col[:2] in ('00', '09'): o.name = short(o.name); exterior.append(o)
        elif o.name.startswith('EBH_shell_'): o.name = short(o.name); interior.append((o, ROOMS.index(o.name.split('_')[-1])))
        else:
            for r, c in split(o, room_of, short(o.name)).items(): (interior.append((c, r)) if r else exterior.append(c))
print('interior drawables', len(interior), 'exterior', len(exterior), 'prop instances', len(props))
# ---------------------------------------------------------------- archetype sources: one drawable per unique mesh
def drawable(me, name, lod):
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); d = DH.convert_obj_to_drawable(o); d.name = name; d.drawable_properties.lod_dist_high = lod; return d
DR = {}
for o, r in interior: DR[short(o.name)] = drawable(o.data, short(o.name), 120)
for o in exterior: DR[short(o.name)] = drawable(o.data, short(o.name), 3000 if 'lod' in o.name else 900 if any(k in o.name for k in ('mountain', 'cliff', 'fall')) else 250)
for o, r in props:
    n = short(o.data.name); 
    if n not in DR: DR[n] = drawable(o.data, n, 400 if 'fir' in n else 70)
# ---------------------------------------------------------------- lights -> children of the room shell / facade
nl = 0
for o in C['EBH_11_Lights'].objects:
    l = o.data
    if l.type == 'SUN': continue
    p = o.matrix_world.translation; r = 0 if o.get('ebh_room') == 'exterior' else room_of(p); host = DR['ebh_facade_limbo' if r == 0 else 'ebh_shell_' + ROOMS[r]]; n = l.copy(); n.name = short(o.name); q = bpy.data.objects.new(n.name, n); SC.collection.objects.link(q); q.sollum_type = ST.LIGHT; q.parent = host; q.matrix_world = o.matrix_world
    n.sollum_type = SP.LightType.SPOT if l.type == 'SPOT' else SP.LightType.POINT; lp = n.light_properties; w = l.energy; lp.intensity = min(22, max(2.5, w ** .5 * .55)) if l.type != 'SPOT' else 14; lp.falloff = 16 if l.type == 'SPOT' else min(15, max(5, w ** .5 * .42)); lp.falloff_exponent = 32
    if l.type == 'SPOT': lp.cone_outer_angle = math.radians(55); lp.cone_inner_angle = math.radians(20)
    n.time_flags.total = str((1 << 24) - 1)
    if any(k in o.name for k in ('hearth', 'furnace', 'crucible')): lp.flashiness = 'RANDOM' if 'RANDOM' in [i.identifier for i in lp.bl_rna.properties['flashiness'].enum_items] else lp.flashiness
    nl += 1
# ---------------------------------------------------------------- collision with per-room material ids
SURF = {'rock_int': 'ROCK', 'snow': 'SNOW_COMPACT', 'basalt': 'ROCK', 'masonry': 'STONE', 'flagstone': 'PAVING_SLAB', 'planks': 'WOOD_SOLID_MEDIUM', 'timber': 'WOOD_SOLID_MEDIUM', 'leather': 'LEATHER', 'copper': 'METAL_SOLID_MEDIUM', 'iron': 'METAL_SOLID_SMALL'}; IDX = {m.name: i for i, m in enumerate(CM.collisionmats)}; cmats = {}
def cmat(k, room):
    if (k, room) not in cmats: m = CM.create_collision_material_from_index(IDX.get(SURF.get(k, 'ROCK'), IDX['ROCK'])); m.collision_properties.room_id = room; cmats[k, room] = m
    return cmats[k, room]
def bound(name, objs, rooms):
    parts = []
    for o in objs:
        me = o.data.copy(); names = [m.name.replace('ebh_mat_', '').split('.')[0] for m in me.materials]; F = [(names[p.material_index], room_of(p.center) if rooms else 0) for p in me.polygons]; me.materials.clear(); ks = sorted(set(F))
        for k in ks: me.materials.append(cmat(*k))
        me.polygons.foreach_set('material_index', [ks.index(f) for f in F]); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); q = bpy.data.objects.new(short(o.name), me); SC.collection.objects.link(q); parts.append(q)
    c = BH.convert_objs_to_single_composite(parts, ST.BOUND_GEOMETRYBVH, 'General (Default)'); c.name = name; return c
co = {short(o.name): o for o in C['EBH_90_Collision'].objects}
B_INT = bound(INT, [co['ebh_col_shell'], co['ebh_col_interior']], True); B_EXT = bound(EXT, [co['ebh_col_mountain'], co['ebh_col_exterior']], False)
# ---------------------------------------------------------------- ytyp
bpy.context.view_layer.update()
def ytyp(name): y = SC.ytyps.add(); y.name = name; SC.ytyp_index = len(SC.ytyps) - 1; return y
def base(y, n, lod): a = y.new_archetype(AT.BASE); a.asset = DR[n]; a.name = a.asset_name = n; a.texture_dictionary = TXD; a.asset_type = AS.DRAWABLE; a.lod_dist = lod; a.hd_texture_dist = min(lod, 60); a.flags.total = '32'; return a
yi, ye = ytyp(INT), ytyp(EXT); used_i = [short(o.name) for o, r in interior]; pi = {short(o.data.name) for o, r in props if r}; pe = {short(o.data.name) for o, r in props if not r}
for n in used_i: base(yi, n, 150)
for n in sorted(pi): base(yi, n, 80)
for o in exterior: n = short(o.name); base(ye, n, 3000 if 'lod' in n else 900 if any(k in n for k in ('mountain', 'cliff', 'fall')) else 250)
for n in sorted(pe - pi): base(ye, n, 400 if 'fir' in n else 120)
mlo = yi.new_archetype(AT.MLO); mlo.asset = B_INT; mlo.name = mlo.asset_name = INT; mlo.asset_type = AS.ASSETLESS; mlo.lod_dist = 200; mlo.flags.total = '0'; mlo.texture_dictionary = ''; mlo.physics_dictionary = ''
BB = [((-7.6, -19, -1), (7.6, -16.75, 12)), ((-14, -16.8, -1), (14, 13.5, 15)), ((13.6, -7.5, -1), (27.5, 11, 6)), ((-27.5, -7.5, -1), (-13.6, 8.4, 7)), ((-20.5, 6.4, 3.5), (-9.4, 18.5, 10.5)), ((9.4, 6.4, 3.8), (20.5, 18.5, 10.5))]
rid = []
for n, (lo, hi) in zip(ROOMS, BB): r = mlo.new_room(); r.name = n; r.bb_min, r.bb_max = (lo, hi) if n != 'limbo' else ((0, 0, 0), (0, 0, 0)); r.timecycle = 'int_lesters' if n != 'limbo' else ''; r.flags.total = '96' if n != 'limbo' else '0'; r.blend = 1; rid.append(str(r.id))
def portal(a, b, c, rz, w, z0, z1):
    """Quad centred on c, facing along rz+90 (from room a into room b)."""
    p = mlo.new_portal(); u = Vector((math.cos(math.radians(rz)), math.sin(math.radians(rz)), 0)) * w / 2; q = [Vector((*c, z0)) - u, Vector((*c, z1)) - u, Vector((*c, z1)) + u, Vector((*c, z0)) + u]
    p.corner1, p.corner2, p.corner3, p.corner4 = q; p.room_from_id, p.room_to_id = rid[a], rid[b]; p.flags.total = '0'
portal(0, 1, (0, -16.75), 0, 3.5, -.1, 3.9); portal(0, 1, (0, -16.75), 0, 2.8, 4.5, 7.8); portal(1, 2, (13.75, -.8), -90, 2.7, -.1, 3.2); portal(1, 3, (-13.75, -.8), 90, 2.7, -.1, 3.2); portal(1, 4, (-10.35, 8.67), 47, 2.1, 4.5, 7.4); portal(1, 5, (10.35, 8.67), -47, 2.1, 4.5, 7.4); portal(3, 4, (-19.1, 8.3), 0, 2.8, 1.8, 5.3)
def ent(name, M, room, lod=-1): e = mlo.new_entity(); e.archetype_name = name; l, q, s = M.decompose(); e.position = l; e.rotation = q; e.scale_xy = s.x; e.scale_z = s.z; e.attached_room_id = rid[room]; e.lod_dist = lod; e.flags.total = '1572864'
for o, r in interior: ent(short(o.name), Matrix(), r)
for o, r in props:
    if r: ent(short(o.data.name), o.matrix_world, r)
# ---------------------------------------------------------------- ymap (MLO instance + exterior)
maps = sz('ymap_next.properties.map').get_maps(bpy.context, create_if_missing=True); g = maps.new_group(); g.name = 'ebh_hollow'; mp = g.new_map(); mp.name = 'ebh_hollow'
def ment(name, M, lod, **k):
    e = g.new_entity(); e.map_data_uuid = mp.uuid; e.archetype_name = name; l, q, s = M.decompose(); e.position = l + WORLD_POS; e.rotation = q; e.scale_xy = s.x; e.scale_z = s.z; e.lod_dist = lod; e.lod_level = 'ORPHANHD' if False else e.lod_level; e.flags.total = '1572865'
    for a, b in k.items(): setattr(e, a, b)
ment(INT, Matrix(), 200, is_mlo=True, mlo_num_exit_portals=2)
for o in exterior: n = short(o.name); ment(n, Matrix(), 3000 if 'lod' in n else 900 if any(k in n for k in ('mountain', 'cliff', 'fall')) else 250)
for o, r in props:
    if not r: n = short(o.data.name); ment(n, o.matrix_world, 400 if 'fir' in n else 120)
mp.extents_manual = True; mp.entities_extents_min = WORLD_POS + Vector((-330, -330, -40)); mp.entities_extents_max = WORLD_POS + Vector((330, 330, 90)); mp.streaming_extents_min = WORLD_POS + Vector((-3300, -3300, -3000)); mp.streaming_extents_max = WORLD_POS + Vector((3300, 3300, 3000))
# ---------------------------------------------------------------- export: only Sollumz roots, fixed CWXML / gen8
for o in bpy.data.objects: 
    if o.name in bpy.context.view_layer.objects: o.select_set(False)
res = bpy.ops.sollumz.export_assets(directory=STREAM + os.sep, direct_export=True, use_custom_settings=True, target_formats={'CWXML'}, target_versions={'GEN8'}, limit_to_selected=False, export_ytyps=True, export_ytyps_include='ALL', export_ymaps=True, export_ymaps_include='ALL')
# ---------------------------------------------------------------- DDS (DXT1/DXT5, full mip chain)
from PIL import Image as PI
def dds(src, dst, fmt):
    im = PI.open(src).convert('RGBA' if fmt == 'DXT5' else 'RGB'); w, h = im.size; body = b''; n = 0; a, b = w, h
    while min(a, b) >= 4:
        f = io.BytesIO(); im.resize((a, b), PI.LANCZOS).save(f, 'DDS', pixel_format=fmt); d = f.getvalue(); hdr = d[:128] if n == 0 else hdr; body += d[128:]; n += 1; a //= 2; b //= 2
    H = bytearray(hdr); fl = struct.unpack_from('<I', H, 8)[0]; struct.pack_into('<I', H, 8, fl | 0x20000 | 0x80000); struct.pack_into('<I', H, 20, w * h // (1 if fmt == 'DXT5' else 2)); struct.pack_into('<I', H, 28, n); struct.pack_into('<I', H, 108, 0x401008); open(dst, 'wb').write(bytes(H) + body); return w, h, n
names = sorted({n.image.name.rsplit('.', 1)[0] for m in rage.values() for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}); items = []
for n in names: f = 'DXT5' if n in ('ebh_fir_d', 'ebh_fir_snow_d', 'ebh_garland_d', 'ebh_flame_d') else 'DXT1'; w, h, mips = dds(f'{TEX}/{n}.png', f'{DDS}/{n}.dds', f); items.append((n, w, h, mips, f))
print('RESULT', res, '| lights', nl, '| archetypes', len(yi.archetypes), len(ye.archetypes), '| MLO entities', len(mlo.entities), '| ymap entities', len(g.entities), '| textures', len(names)); print('files', len(os.listdir(STREAM)))
