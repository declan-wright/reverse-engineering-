"""The ten posters. Everything that is specific to one map lives here.

lon, lat   centre of the map window
km         width of ground shown across the map window
z          elevation tile zoom
ci         contour interval in metres (0 = no relief drawn; the ground is too flat)
smooth     gaussian sigma in DEM pixels before contouring
bld        smallest building drawn, in square millimetres on an 18x24 in print (0 = none)
minor      finest road class drawn: 'path' > 'service' > 'minor' > 'tertiary'
lw         road weight multiplier (optional); tint = elevations where the ground steps lighter (optional);
           ferry = draw ferry routes
"""
P = {
 'nakhon-sawan': dict(lon=100.150, lat=15.700, km=15, z=13, ci=10, smooth=2.0, bld=.10, minor='service',
    title='Nakhon Sawan', native='นครสวรรค์', sub='Mueang District, Thailand'),
 'chiang-rai': dict(lon=99.93, lat=19.73, km=152, z=11, ci=80, smooth=2.6, bld=0, minor='tertiary', lw=1.0, tint=[450,650,850,1100,1400],
    title='Chiang Rai', native='เชียงราย', sub='Chiang Rai Province, Thailand'),
 'bangkok': dict(lon=100.535, lat=13.730, km=19, z=11, ci=0, smooth=0, bld=0, minor='minor', lw=.78,
    title='Bangkok', native='กรุงเทพมหานคร', sub='Thailand'),
 'montreal': dict(lon=-73.585, lat=45.515, km=17, z=13, ci=10, smooth=2.5, bld=.12, minor='minor',
    title='Montréal', native='', sub='Québec, Canada'),
 'quebec-city': dict(lon=-71.215, lat=46.820, km=9, z=14, ci=5, smooth=3, bld=.06, minor='service',
    ferry=True, title='Québec City', native='', sub='Québec, Canada'),
 'bath': dict(lon=-69.818, lat=43.913, km=6, z=14, ci=3, smooth=3, bld=.05, minor='path',
    title='Bath', native='', sub='Maine'),
 'ithaca': dict(lon=-76.495, lat=42.447, km=9, z=14, ci=6, smooth=2.5, bld=.05, minor='path',
    title='Ithaca', native='', sub='New York'),
 'wooster': dict(lon=-81.937, lat=40.805, km=7.2, z=14, ci=4, smooth=3, bld=.05, minor='service',
    lw=.84, title='Wooster', native='', sub='Ohio'),
 'casco-bay': dict(lon=-70.10, lat=43.765, km=36, z=12, ci=10, smooth=2, bld=0, minor='minor',
    ferry=True, title='Casco Bay', native='', sub='Maine'),
 'midcoast': dict(lon=-69.79, lat=43.872, km=38, z=12, ci=10, smooth=2, bld=0, minor='minor',
    ferry=True, title='Midcoast', native='', sub='Brunswick to Boothbay, Maine'),
}

def bbox(k, pad=1.12, asp=1.36):
    """lon/lat box that covers the window plus a margin, so waterlines run cleanly off the edge."""
    import math
    p = P[k]; w = p['km']; dx = w*pad/2/(111.32*math.cos(math.radians(p['lat']))); dy = w*asp*pad/2/110.9
    return p['lon']-dx, p['lat']-dy, p['lon']+dx, p['lat']+dy
