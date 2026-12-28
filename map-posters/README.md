# Map posters

Ten places, five colourways each. Every poster is 18 × 24 in, fully vector, with all lettering converted to outlines.

| Folder | What it is for |
|---|---|
| `pdf/` | Send these to a print shop. |
| `svg/` | Editable in Illustrator, Inkscape, Affinity or Figma. Layers are named (`water`, `relief`, `motorway`, ...). |
| `preview/` | 1200 × 1600 JPEGs for choosing. Do not print from these. |
| `scripts/` | The generator. |

**Places:** Nakhon Sawan, Chiang Rai Province, Bangkok, Montréal, Québec City, Bath, Ithaca, Wooster, Casco Bay, Midcoast Maine (Brunswick to Boothbay).

**Colourways:** `limewash`, `terracotta`, `olive`, `walnut`, `tidewater`.

## Printing

- Any 3:4 size scales cleanly: 9 × 12, 12 × 16, 18 × 24, 24 × 32 in, or 30 × 40, 45 × 60, 60 × 80 cm.
- Matte or uncoated cotton stock suits these palettes. Gloss flattens the relief.
- Colours are sRGB. There is no bleed in the files; the flat border tolerates a small trim.
- Print a small proof of `walnut` first. Its land and water are close in tone and some printers fill in dark browns.

## Reading the map

Relief is drawn as illuminated contours: lines facing a north-west light are pale, lines facing away are dark. Water carries engraver's waterlines, inset from the shore at widening steps. Bangkok has no relief because the ground is too flat to draw honestly.

## Regenerating

```sh
pip install pyarrow shapely pyproj scipy contourpy fonttools uharfbuzz resvg_py typst pillow requests
export MAPDATA=/path/to/cache && cd scripts
python index.py                 # index the Overture release (REL in index.py)
python fetch.py bath            # roads, water, parks, buildings
python dem.py bath              # elevation
python prep.py bath             # clean and project
python render.py bath           # all colourways, or name some: render.py bath walnut olive
```

`fetch.py` and `index.py` use `HTTPS_PROXY` if it is set. To add a place, add a row to `scripts/places.py`. To add a colourway, add one to `scripts/palettes.py`.

## Credits

Map data © OpenStreetMap contributors (ODbL), via the Overture Maps Foundation. Keep the small credit line on anything you share or sell. Elevation: AWS Terrain Tiles (USGS 3DEP, NASA SRTM and others). Typefaces: Tenor Sans, Hanken Grotesk and Trirong, all SIL Open Font License.
