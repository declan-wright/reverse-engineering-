"""Turn raw Overture + elevation data into clean layers in local metres. Cached per place."""
import os, sys, pickle, math, time
import numpy as np, shapely, pyarrow.parquet as pq, contourpy
from scipy.ndimage import gaussian_filter, median_filter, maximum_filter, map_coordinates
from pyproj import Transformer
from places import P
D = os.environ['MAPDATA']

ROADS = {'motorway':'motorway','trunk':'trunk','primary':'primary','secondary':'secondary','tertiary':'tertiary',
 'residential':'minor','unclassified':'minor','living_street':'minor','unknown':'minor','service':'service',
 'footway':'path','path':'path','pedestrian':'path','cycleway':'path','track':'path','bridleway':'path','steps':'path'}
GREEN = {('park','park'),('golf','golf_course'),('cemetery','cemetery'),('cemetery','grave_yard'),('recreation','recreation_ground'),('protected','state_park')}

def projector(p):
    return Transformer.from_crs('EPSG:4326', f"+proj=tmerc +lat_0={p['lat']} +lon_0={p['lon']} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m", always_xy=True)

def load(k, th, tr, extra=()):
    f = f'{D}/{k}.{th}.parquet'
    if not os.path.exists(f): return np.array([], object), {}
    t = pq.read_table(f)
    g = shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))
    g = shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1])))
    return g, {c: np.array(t[c].to_pylist(), object) for c in t.column_names if c not in ('geometry','id')}

def polys(g):
    g = shapely.make_valid(g); g = shapely.get_parts(shapely.get_parts(g))
    return g[shapely.get_type_id(g) == 3]

def contours(k, p, tr, box):
    if not p['ci']: return None, None
    z = np.load(f'{D}/{k}.dem.npz'); a = z['a'].copy(); n = 2**int(z['z'])*256
    lim = 60 if p['ci'] <= 10 else 300                    # a few tiles carry wild spikes; patch them from their neighbours
    med = median_filter(a, 5); bad = (abs(a-med) > lim) | (a < -200) | (a > 4000)
    if bad.any(): bad = maximum_filter(bad, 5); a[bad] = np.clip(median_filter(a, 9)[bad], -5, 4000)
    a = gaussian_filter(np.maximum(a, -5), p['smooth'])
    H, W = a.shape; X0, Y0 = int(z['x0'])*256, int(z['y0'])*256
    def tolonlat(x, y):
        return (x+X0+.5)/n*360-180, np.degrees(np.arctan(np.sinh(np.pi*(1-2*(y+Y0+.5)/n))))
    gy, gx = np.gradient(a)
    ci = p['ci']; lo = math.ceil((a.min()+.01)/ci)*ci; out = []
    cg = contourpy.contour_generator(z=a, line_type='Separate', name='serial')
    m = p['km']*1000/393                                  # metres per mm of print
    for lev in np.arange(max(lo, ci), a.max(), ci):
        for ln in cg.lines(lev):
            if len(ln) < 6: continue
            lon, lat = tolonlat(ln[:,0], ln[:,1]); x, y = tr.transform(lon, lat)
            L = shapely.LineString(np.column_stack([x, y]))
            if L.length < 7*m or not L.intersects(box): continue
            c = shapely.get_coordinates(L.simplify(.05*m))
            d = c[1:]-c[:-1]; nrm = np.hypot(*d.T)+1e-9
            nx, ny = d[:,1]/nrm, -d[:,0]/nrm              # right-hand normal; sign fixed below
            out.append((float(lev), c, nx, ny))
    # contourpy keeps a consistent side for higher ground, so one vote fixes the sign everywhere
    s = 0
    for lev, c, nx, ny in out[::max(1, len(out)//200)]:
        i = len(nx)//2; mx, my = (c[i]+c[i+1])/2
        lo_, la_ = tr.transform(mx, my, direction='INVERSE')
        px = (lo_+180)/360*n-X0-.5; py = (1-math.asinh(math.tan(math.radians(la_)))/math.pi)/2*n-Y0-.5
        g = [map_coordinates(q, [[py],[px]], order=1, mode='nearest')[0] for q in (gx, gy)]
        s += np.sign(nx[i]*g[0] - ny[i]*g[1])
    sg = 1 if s >= 0 else -1                              # after this (nx,ny) points uphill
    tint = []
    for lev in p.get('tint', []):
        f = contourpy.contour_generator(z=a, fill_type='OuterOffset', name='serial').filled(lev, 9999); q = []
        for pts, off in zip(*f):
            x, y = tr.transform(*tolonlat(pts[:,0], pts[:,1])); xy = np.column_stack([x, y])
            r = [xy[i:j] for i, j in zip(off[:-1], off[1:])]; q.append(shapely.Polygon(r[0], r[1:]))
        q = np.array(q); q = shapely.make_valid(q[shapely.area(q) > 30*m*m]); tint.append(shapely.intersection(shapely.union_all(q), box))
    return [(lev, c, nx*sg, ny*sg) for lev, c, nx, ny in out], tint

def prep(k):
    p = P[k]; tr = projector(p); hw = p['km']*500*1.12; hh = hw*1.36
    box = shapely.box(-hw, -hh, hw, hh); mm = p['km']*1000/393
    R = {}
    g, a = load(k, 'water', tr)
    sub, cls = a['subtype'], a['class']; ty = shapely.get_type_id(g)
    ok = ((ty == 3) | (ty == 6)) & ~np.isin(sub, ['human_made','physical','wastewater','spring']) & ~np.isin(cls, ['wastewater','swimming_pool','fairway'])
    w = shapely.intersection(polys(g[ok]), box); w = shapely.union_all(polys(w), grid_size=.05) if len(w) else shapely.Polygon()
    wp = polys(np.array([w])); wp = wp[shapely.area(wp) > 1.2*mm*mm]
    R['water'] = shapely.union_all(wp)
    ok = (ty == 1) | (ty == 5)
    for nme, sel in (('river', np.isin(sub, ['river'])), ('canal', np.isin(sub, ['canal'])), ('stream', np.isin(sub, ['stream']))):
        q = shapely.intersection(g[ok & sel], box); q = q[~shapely.is_empty(q)]
        R[nme] = shapely.line_merge(shapely.multilinestrings(shapely.get_parts(q)[shapely.get_type_id(shapely.get_parts(q)) == 1])) if len(q) else None
    gs = []
    for th in ('land_use', 'land'):
        g, a = load(k, th, tr)
        if len(g):
            ok = np.array([(s, c) in GREEN for s, c in zip(a['subtype'], a['class'])]) & np.isin(shapely.get_type_id(g), [3, 6])
            gs.append(polys(g[ok]))
    gs = np.concatenate(gs) if gs else np.array([]); gs = shapely.intersection(gs, box) if len(gs) else gs
    gs = polys(gs) if len(gs) else gs; gs = gs[shapely.area(gs) > 1.5*mm*mm] if len(gs) else gs
    R['green'] = shapely.union_all(shapely.simplify(gs, .05*mm), grid_size=.05) if len(gs) else None
    g, a = load(k, 'segment', tr)
    tun = np.array([any('is_tunnel' in (f.get('values') or []) for f in (r or [])) for r in a.get('rail_flags', [None]*len(g))])
    order = list(dict.fromkeys(ROADS.values()))
    for nme in order[:order.index(p['minor'])+1]:
        sel = (a['subtype'] == 'road') & np.array([ROADS.get(c) == nme for c in a['class']])
        q = shapely.get_parts(shapely.intersection(g[sel], box)); q = q[shapely.get_type_id(q) == 1]
        R[nme] = shapely.line_merge(shapely.multilinestrings(q)) if len(q) else None
    for nme, sel in (('rail', (a['subtype'] == 'rail') & np.isin(a['class'], ['standard_gauge','unknown','narrow_gauge','light_rail']) & ~tun), ('ferry', a['subtype'] == 'water')):
        q = shapely.get_parts(shapely.intersection(g[sel], box)); q = q[shapely.get_type_id(q) == 1]
        R[nme] = shapely.line_merge(shapely.multilinestrings(q)) if len(q) else None
    if p['bld']:
        g, a = load(k, 'building', tr); q = polys(g); R['building'] = q[shapely.area(q) > p['bld']*mm*mm]
    if k == 'chiang-rai':
        g, a = load(k, 'division_area', tr)
        sel = (a['subtype'] == 'region') & (a['region'] == 'TH-57'); R['border'] = max(g[sel], key=lambda x: x.area)
    R['contour'], R['tint'] = contours(k, p, tr, box)
    pickle.dump(R, open(f'{D}/{k}.prep.pkl', 'wb'))
    return R

if __name__ == '__main__':
    for k in (sys.argv[1:] or P):
        t = time.time(); R = prep(k)
        print(k, f'{time.time()-t:.1f}s', {n: (len(v) if hasattr(v, '__len__') else shapely.get_num_geometries(v)) for n, v in R.items() if v is not None}, flush=True)
