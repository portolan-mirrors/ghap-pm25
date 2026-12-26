# Agent guide: GlobalHighPM2.5 (GHAP): 1 km ground-level PM2.5 over global land

Read the collection guides for recipes: [pm25-yearly](pm25-yearly/AGENTS.md), [pm25-monthly](pm25-monthly/AGENTS.md).

## Layout

`<collection>/<group>/<item>/` holds `pm25.tif` and `who-class.tif`. Groups are decades for the yearly collection (`2000s`) and calendar years for the monthly one (`2022`). Item ids are `pm25-yearly-YYYY` and `pm25-monthly-YYYY-MM`. Each collection's `items.parquet` lists every item with absolute hrefs: start there instead of walking the JSON.

## Reading values

- `pm25.tif` is uint16 in EPSG:4326. Multiply by the band scale (0.1) for µg/m³; 65535 is no data (sea, Antarctica).
- Yearly and monthly grids are identical (36000 x 18000, 0.01 degree), so a pixel index works across every item.
- `who-class.tif` is a Web Mercator picture with classes 1 to 8; do not sample it for values.
- Read windows or points by HTTP range request; there is no need to download whole files.

## Quick check

```python
import rasterio

# 2022 annual mean PM2.5 at three city centres (lon, lat).
url = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/2020s/pm25-yearly-2022/pm25.tif"
cities = {"Delhi": (77.209, 28.614), "Beijing": (116.397, 39.909), "Paris": (2.352, 48.857)}
with rasterio.open(url) as src:
    for name, raw in zip(cities, src.sample(cities.values())):
        value = raw[0] * src.scales[0] + src.offsets[0]  # stored in tenths of a µg/m³
        print(f"{name}: {value:.1f} µg/m³")
```

Output:

```text
Delhi: 97.4 µg/m³
Beijing: 35.4 µg/m³
Paris: 12.8 µg/m³
```

## Quirks

- **Georeferencing.** The NetCDF `lat`/`lon` arrays are labelled "center of grid cells" yet start at exactly 90 and -180 and, in the version-2 files this mirror converted (record 21975240 and its per-year records), drift in float32 to -90.028 and 179.792. This mirror places the grid as the publisher's own converter does ([nc2geotiff.py](https://zenodo.org/records/21975240/files/nc2geotiff_codes.zip)): upper-left corner (-180, 90), 0.01 degree cells. If the arrays were meant as centres of a regular 0.01 degree grid, this places every cell half a cell (0.005 degree, about 550 m) south-east of its true place, and the correction is a shift north-west. The float32 arrays themselves drift further from a regular grid.
- **Units.** Values are stored as uint16 tenths of a µg/m³ (scale 0.1, offset 0, fill 65535), as upstream. GDAL and rasterio return the stored integers unless you apply the scale.
- **Times are UTC.** The record notes that "the data are recorded in UTC time".

## Provenance

Zenodo record 21975240 and the per-year records it links to. `tools/verify_lossless.py` compared every pixel of 299 of these 299 data COGs with their NetCDF; 299 are identical.
