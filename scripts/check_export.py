"""Cross-checks an export folder: every entity -> archetype -> .ydr, every texture -> .dds, vertex limits, room ids, portals."""
import sys, os, re, struct, xml.etree.ElementTree as E
D = sys.argv[1]; X = D + '/xml/'; fs = os.listdir(X); ydr = {f[:-8] for f in fs if f.endswith('.ydr.xml')}; dds = {f[:-4].lower() for f in os.listdir(D + '/textures_dds')}; err = []; arch = set(); ents = []
for f in fs:
    if not f.endswith('.ytyp.xml'): continue
    for a in E.parse(X + f).getroot().find('archetypes'):
        n = a.findtext('name'); arch.add(n); print_mlo = a.find('rooms')
        if print_mlo is not None:
            R = [r.findtext('name') for r in print_mlo]; att = [[int(i) for i in (r.findtext('attachedObjects') or '').split()] for r in print_mlo]; en = a.find('entities'); ents += [e.findtext('archetypeName') for e in en]; P = a.find('portals'); print('MLO', n, 'rooms', dict(zip(R, map(len, att))), 'portals', [(p.find('roomFrom').get('value'), p.find('roomTo').get('value')) for p in P]); un = set(range(len(en))) - {i for r in att for i in r}
            if un: err.append(f'{len(un)} MLO entities in no room')
y = E.parse(X + 'ebh_hollow.ymap.xml').getroot(); ym = [e.findtext('archetypeName') for e in y.find('entities')]; ents += ym; print('ymap entities', len(ym), [e.get('type') for e in y.find('entities')].count('CMloInstanceDef'), 'MLO instance; position', y.find('entities')[0].find('position').attrib)
err += [f'entity without archetype: {e}' for e in set(ents) - arch] + [f'archetype without ydr: {a}' for a in arch - ydr if a != 'ebh_hollow_int'] + [f'ydr without archetype {a}' for a in ydr - arch]
mv = tot = lights = 0; tex = set(); sh = set()
for n in ydr:
    r = E.parse(X + n + '.ydr.xml').getroot(); lights += len(r.find('Lights') or [])
    for s in r.iter('Item'):
        if s.find('FileName') is not None and s.find('Parameters') is not None:
            sh.add(s.findtext('FileName'))
            for p in s.find('Parameters'):
                if p.get('type') == 'Texture': tex.add((p.findtext('Name') or '').lower())
    for g in r.iter('Geometries'):
        for i in g:
            v = len((i.find('VertexBuffer').findtext('Data') or i.find('VertexBuffer').findtext('Data2') or '').strip().splitlines()); t = len(i.find('IndexBuffer').findtext('Data').split()) // 3; mv = max(mv, v); tot += t
err += [f'texture missing: {t}' for t in tex - dds if t]; print('drawables', len(ydr), 'unique tris', tot, 'max verts in one geometry', mv, 'lights', lights, 'textures used', len(tex)); print('shaders', sorted(sh))
if mv > 65535: err.append('geometry over 65535 vertices')
for f in fs:
    if f.endswith('.ybn.xml'):
        r = E.parse(X + f).getroot(); print(f, 'polys', len(re.findall('<Triangle', open(X + f).read())), 'room ids', sorted({m.find('RoomID').get('value') for m in r.iter('Item') if m.find('RoomID') is not None}))
for f in os.listdir(D + '/textures_dds'):
    h = open(D + '/textures_dds/' + f, 'rb').read(128)
    if h[:4] != b'DDS ' or struct.unpack_from('<I', h, 28)[0] < 2: err.append('bad dds ' + f)
print('ERRORS:' if err else 'ALL CHECKS PASSED', *err[:20], sep='\n'); sys.exit(bool(err))
