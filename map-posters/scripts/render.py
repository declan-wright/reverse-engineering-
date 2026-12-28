"""Compose posters as pure-vector SVG (18 x 24 in). Text is outlined, so no fonts are needed to print."""
import os, sys, pickle, math, time
import numpy as np, shapely, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from places import P
from palettes import PAL
D = os.environ['MAPDATA']; HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, '..', 'fonts')
U = 20                                                    # user units per millimetre
W, H = 457.2, 609.6                                       # 18 x 24 in
MX, MY, MW, MH = 32.0, 32.0, 393.2, 462.0                 # map window in mm

def mix(a, b, t):
    a, b = ([int(c[i:i+2], 16) for i in (1, 3, 5)] for c in (a, b))
    return '#%02x%02x%02x' % tuple(round(x+(y-x)*t) for x, y in zip(a, b))

# ---------- path encoding: integer, relative, compact ----------
def enc(c, close=False):
    c = np.rint(c*U).astype(int); d = np.diff(c, axis=0); d = d[(d != 0).any(1)]
    if close and len(d): d = d[:-1]
    if not len(d): return ''
    s = ''.join(f'{x}' + (f'{y}' if y < 0 else f' {y}') if i == 0 or x < 0 else f' {x}' + (f'{y}' if y < 0 else f' {y}') for i, (x, y) in enumerate(d))
    return f'M{c[0][0]} {c[0][1]}l{s}' + ('z' if close else '')
def lines(g, tol=.035):
    if g is None: return ''
    q = shapely.get_parts(shapely.get_parts(shapely.simplify(shapely.get_parts(shapely.get_parts(g)), tol, preserve_topology=False)))
    return ''.join(enc(shapely.get_coordinates(x)) for x in q if x.geom_type == 'LineString')
def rings(g, tol):
    """Polygons as simplified rings. Ring by ring is hundreds of times faster than topology-preserving simplify on a coastline."""
    q = shapely.get_parts(shapely.get_parts(np.atleast_1d(g))); q = q[shapely.get_type_id(q) == 3]
    r, i = shapely.get_rings(q, return_index=True)
    xy, n = shapely.get_coordinates(r, return_index=True)
    r = shapely.simplify(shapely.linestrings(xy, indices=n), tol, preserve_topology=False) if len(r) else r
    return r, i
def areas(g, tol=.035):
    return '' if g is None else ''.join(enc(c, True) for c in map(shapely.get_coordinates, rings(g, tol)[0]) if len(c) > 3)
def coarse(g, tol):
    r, i = rings(g, tol); n = shapely.get_num_coordinates(r) > 3; r, i = r[n], i[n]; o = []
    for j in np.unique(i):
        xy, n = shapely.get_coordinates(r[i == j], return_index=True); h = shapely.linearrings(xy, indices=n); o.append(shapely.Polygon(h[0], h[1:]))
    return shapely.union_all(shapely.make_valid(np.array(o)))

# ---------- type ----------
_fonts = {}
def text(s, font, size, x, y, track=0, anchor='start'):
    """Outlined, kerned text. size in mm (em), track in em. Returns (path data, width in mm)."""
    if font not in _fonts:
        fp = f'{F}/{font}.ttf'; t = TTFont(fp); _fonts[font] = (t.getGlyphSet(), t.getGlyphOrder(), hb.Font(hb.Face(hb.Blob.from_file_path(fp))), t['head'].unitsPerEm)
    gs, order, hf, upm = _fonts[font]
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(hf, buf, {'kern': True, 'liga': False})
    k = size/upm; tr = track*upm; adv = 0; items = []
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        items.append((order[i.codepoint], adv+p.x_offset, p.y_offset)); adv += p.x_advance + (tr if p.x_advance else 0)
    adv -= tr; ink = []
    for n, gx, gy in items:                               # align on ink, not on side bearings
        bp = BoundsPen(gs); gs[n].draw(bp)
        if bp.bounds: ink += [gx+bp.bounds[0], gx+bp.bounds[2]]
    w = (max(ink)-min(ink))*k; x0 = x - min(ink)*k - (w if anchor == 'end' else 0)
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    for n, gx, gy in items: gs[n].draw(TransformPen(pen, (k*U, 0, 0, -k*U, (x0+gx*k)*U, (y-gy*k)*U)))
    return pen.getCommands(), w

def deg(v, pos, neg): return f'{abs(v):.3f}° {pos if v >= 0 else neg}'

# ---------- geometry for one place, shared by all colourways ----------
WIDTH = dict(motorway=1.05, trunk=.92, primary=.74, secondary=.56, tertiary=.42, minor=.235, service=.13, path=.11)
def layers(k):
    p = P[k]; R = pickle.load(open(f'{D}/{k}.prep.pkl', 'rb')); m = p['km']*1000/MW
    cx, cy = MX+MW/2, MY+MH/2
    T = lambda c: np.column_stack([cx+c[:,0]/m, cy-c[:,1]/m])
    win = shapely.box(MX, MY, MX+MW, MY+MH); G = {}
    REG = [win]
    def line(n):
        g = R.get(n)
        return None if g is None else shapely.intersection(shapely.get_parts(shapely.transform(g, T)), REG[0])
    water = shapely.transform(R['water'], T)
    region = coarse(shapely.transform(R['border'], T), .05) if 'border' in R else win
    if 'border' in R: G['ground'] = areas(region)
    REG[0] = region; shapely.prepare(region)
    G['tint'] = [areas(shapely.intersection(shapely.transform(t, T), region)) for t in R['tint'] or []]
    G['water'] = areas(shapely.intersection(water, region))
    ws = coarse(shapely.intersection(water, shapely.buffer(win, 24)), .06); G['ripple'] = []; step = .85; b = ws
    for i in range(11):                                   # each ring is inset from the last, so it gets simpler and faster
        b = shapely.buffer(coarse(b, .03) if i else b, -step, quad_segs=6); step *= 1.17
        if b.is_empty: break
        G['ripple'].append(lines(shapely.intersection(shapely.boundary(b), region), .04))
    G['shore'] = lines(shapely.intersection(shapely.boundary(water), region))
    if R['green'] is not None: G['green'] = areas(shapely.difference(shapely.intersection(shapely.transform(R['green'], T), region), water), .05)
    if 'building' in R:
        b = shapely.transform(R['building'], T); b = b[shapely.intersects(b, region)]; G['building'] = areas(shapely.intersection(b, region), .04)
    WC = shapely.intersection(water, win); shapely.prepare(WC)
    order = ['path', 'service', 'minor', 'tertiary', 'secondary', 'primary', 'trunk', 'motorway']
    for n in order[order.index(p['minor']):]: G[n] = lines(line(n))
    for n in ('rail', 'ferry', 'river', 'canal', 'stream'): 
        g = line(n)
        if n in ('river', 'canal', 'stream') and g is not None: g = shapely.difference(g, WC)
        G[n] = lines(g)
    # relief: contour segments sorted by how squarely they face a north-west light
    G['relief'] = [[] for _ in range(NB)]
    for lev, c, nx, ny in R['contour'] or []:
        b = -(nx*-.7071+ny*.7071); ln = np.hypot(*np.diff(c, axis=0).T)
        b = np.convolve(np.pad(b*ln, 2, 'edge'), np.ones(5), 'valid')/np.convolve(np.pad(ln, 2, 'edge'), np.ones(5), 'valid')
        q = np.clip(((b+1)/2*NB).astype(int), 0, NB-1); pc = T(c); s = 0
        for i in range(1, len(q)+1):
            if i == len(q) or q[i] != q[s]:
                seg = pc[s:i+1]
                if (seg[:,0].max() > MX and seg[:,0].min() < MX+MW and seg[:,1].max() > MY and seg[:,1].min() < MY+MH): G['relief'][q[s]].append(seg)
                s = i
    G['relief'] = [lines(shapely.intersection(np.array([shapely.linestrings(s) for s in r]), region), .03) if r else '' for r in G['relief']]
    return G
NB = 9

def svg(k, pal, G):
    p, c = P[k], dict(PAL[pal])
    if G.get('ground') and int(c['paper'][1:3], 16) > 200:  # a silhouette on pale paper needs darker valleys to stand up
        c['land'] = mix(c['land'], c['lo'], .42)
    s = min(1.32, (17/p['km'])**.42) * p.get('lw', 1) if p['km'] < 60 else .6
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="18in" height="24in" viewBox="0 0 {W*U:g} {H*U:g}">',
         f'<title>{p["title"]}, {p["sub"]} ({c["name"]})</title>', f'<rect width="{W*U:g}" height="{H*U:g}" fill="{c["paper"]}"/>']
    w = lambda mm: f'{mm*U:.2f}'.rstrip('0').rstrip('.')
    if not G.get('ground'): o.append(f'<rect x="{MX*U:g}" y="{MY*U:g}" width="{MW*U:g}" height="{MH*U:g}" fill="{c["land"]}"/>')
    def fill(n, col, extra=''): 
        if G.get(n): o.append(f'<path id="{n}" fill="{col}" fill-rule="evenodd"{extra} d="{G[n]}"/>')
    def stroke(n, col, wd, extra='', d=None):
        d = G.get(n) if d is None else d
        if d: o.append(f'<path{f" id={chr(34)}{n}{chr(34)}" if n else ""} fill="none" stroke="{col}" stroke-width="{w(wd)}" stroke-linecap="round" stroke-linejoin="round"{extra} d="{d}"/>')
    fill('ground', c['land'])
    for i, d in enumerate(G['tint']): o.append(f'<path fill="{mix(c["land"], c["hi"], .13*(i+1))}" fill-rule="evenodd" d="{d}"/>')
    fill('green', c['green'])
    o.append('<g id="relief">')
    for i, d in enumerate(G['relief']):
        b = (i+.5)/NB*2-1
        stroke('', mix(c['land'], c['hi'] if b > 0 else c['lo'], .25+.75*abs(b)), .13+.19*abs(b), d=d)
    o.append('</g>')
    fill('building', c['bld'])
    sc = c.get('stream', c['shore']); stroke('stream', sc, .17*s); stroke('canal', sc, .24*s); stroke('river', sc, .42*max(s, 1))
    fill('water', c['water']); o.append('<g id="waterlines">')
    n = len(G['ripple'])
    for i, d in enumerate(G['ripple']): stroke('', mix(c['ripple'], c['water'], (i/11)**.8), .17-.006*i, d=d)
    o.append('</g>'); stroke('shore', c['shore'], .24)
    if p.get('ferry'): stroke('ferry', c['ripple'], .28, f' stroke-dasharray="{w(1.4)} {w(1.3)}"')
    stroke('path', c['fine'], WIDTH['path']*s); stroke('service', c['fine'], WIDTH['service']*s); stroke('minor', c['minor'], WIDTH['minor']*s)
    stroke('rail', c['rail'], .2*s, f' stroke-dasharray="{w(1.5)} {w(.7)}"')
    for n in ('tertiary', 'secondary', 'primary', 'trunk', 'motorway'): stroke(n, c['major'], WIDTH[n]*s)
    # title block
    base = H-46
    d, tw = text(p['title'].upper(), TITLE, 25, MX, base, .15); 
    o.append(f'<path id="title" fill="{c["ink"]}" d="{d}"/>'); y2 = base+15
    d, _ = text(p['sub'], BODY, 6, MX, y2, .03); o.append(f'<path fill="{c["ink2"]}" d="{d}"/>')
    d, _ = text(f"{deg(p['lat'],'N','S')}   {deg(p['lon'],'E','W')}", BODY, 6, MX+MW, y2, .03, 'end'); o.append(f'<path fill="{c["ink2"]}" d="{d}"/>')
    if p['native']: d, _ = text(p['native'], THAI, 15, MX+MW, base, .02, 'end'); o.append(f'<path fill="{c["ink"]}" d="{d}"/>')
    d, _ = text('© OpenStreetMap contributors, Overture Maps Foundation', BODY, 2.1, MX+MW, H-14, .02, 'end'); o.append(f'<path fill="{mix(c["paper"], c["ink2"], .55)}" d="{d}"/>')
    o.append('</svg>'); return '\n'.join(o)
TITLE, BODY, THAI = 'TenorSans', 'HankenGrotesk-400', 'Trirong-300'

if __name__ == '__main__':
    import io, resvg_py, typst
    from PIL import Image
    out = os.environ.get('OUT', os.path.join(HERE, '..')); k = sys.argv[1]; t = time.time(); G = layers(k)
    for q in sys.argv[2:] or list(PAL):
        n = f'{k}_{q}'; s = svg(k, q, G)
        for d in ('svg', 'pdf', 'preview'): os.makedirs(f'{out}/{d}/{k}', exist_ok=True)
        fn = os.path.abspath(f'{out}/svg/{k}/{n}.svg'); open(fn, 'w').write(s)
        im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_path=fn, width=2400, dpi=96)))).convert('RGB')
        im.resize((1200, 1600), Image.LANCZOS).save(f'{out}/preview/{k}/{n}.jpg', quality=88, optimize=True, progressive=True)
        ty = f'{out}/pdf/{k}/{n}.typ'; root = os.path.abspath(out)
        open(ty, 'w').write(f'#set document(title: "{P[k]["title"]} – {PAL[q]["name"]}")\n#set page(width: 18in, height: 24in, margin: 0pt)\n#image("/svg/{k}/{n}.svg", width: 18in, height: 24in)')
        typst.compile(ty, output=ty[:-3]+'pdf', root=root); os.remove(ty)
        print(n, f'{len(s)/1e6:.1f} MB svg, {os.path.getsize(ty[:-3]+"pdf")/1e6:.1f} MB pdf, {time.time()-t:.0f}s', flush=True)
