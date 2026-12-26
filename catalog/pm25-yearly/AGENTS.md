# Agent guide: GlobalHighPM2.5 annual mean PM2.5, 1 km (yearly)

## Where things are

- Items: `pm25-yearly/<group>/<item-id>/`, item ids `pm25-yearly-YYYY`, groups `2000s, 2010s, ...`.
- Index: `https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/items.parquet` (stac-geoparquet; asset hrefs are absolute).
- Values: the `data` asset, `pm25.tif`.

## CRS and grid

EPSG:4326, 0.01 degree cells, upper-left corner (-180, 90), 36000 x 18000. Distances and areas need a projection: a cell is about 1.1 x 1.1 km at the equator and 0.55 x 1.1 km at 60 degrees. Every item shares the grid, so pixel (row, col) is the same place in every period and in the monthly collection. The `who-class` picture is EPSG:3857 and is not on this grid.

## Quirks

- Stored values are tenths of a µg/m³; apply `src.scales[0]` (0.1). 65535 is no data.
- rasterio's `sample` returns the nodata value (65535) for sea points, not a mask: check it before scaling.
- **Grid placement and units.** Cells are placed by their upper-left corner as the publisher's converter does, which may differ by half a cell from the NetCDF's "center" label; values are uint16 tenths of a µg/m³. Details in the [root agent guide](../AGENTS.md#quirks).

## Recipe: one year at a point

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

## Recipe: a time series from the item index

```python
import duckdb
import rasterio

# Beijing's annual mean, 2000 to 2022: list the yearly COGs from the item
# index, then read one pixel from each (a few range requests per year).
base = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly"
rows = duckdb.sql(f"""
    SELECT id, assets.data.href AS href
    FROM read_parquet('{base}/items.parquet')
    WHERE id BETWEEN 'pm25-yearly-2000' AND 'pm25-yearly-2022' ORDER BY id""").fetchall()
for item_id, href in rows:
    with rasterio.open(href) as src:
        raw = next(src.sample([(116.397, 39.909)]))[0]
        print(item_id[-4:], round(raw * src.scales[0], 1))
```

Output:

```text
2000 71.9
2001 67.1
2002 75.3
2003 70.4
2004 71.5
2005 68.0
2006 84.6
2007 84.1
2008 77.3
2009 83.8
2010 78.8
2011 79.6
2012 77.7
2013 88.0
2014 89.9
2015 76.9
2016 78.9
2017 61.7
2018 56.1
2019 49.5
2020 46.0
2021 40.9
2022 35.4
```

## Recipe: the guideline share without reading rasters

`ghap:aqg_pixel_percent` on each item is the percentage of land pixels at or below 5 µg/m³, counted at conversion.

```python
import duckdb

# Share of land pixels at or below the WHO guideline level (5 µg/m³) in the
# first and last year, from the item index alone (no raster read).
url = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/items.parquet"
for row in duckdb.sql(f"""
        SELECT id, "ghap:aqg_pixel_percent" FROM read_parquet('{url}')
        WHERE id IN ('pm25-yearly-2000', 'pm25-yearly-2022') ORDER BY id""").fetchall():
    print(row)
```

Output:

```text
('pm25-yearly-2000', 0.5)
('pm25-yearly-2022', 32.7)
```

## Related

[pm25-monthly](../pm25-monthly/README.md) holds the monthly means on the same grid; a pixel's row and column are the same in both, so they join by position. The masks differ: yearly items have 153,922,300 valid pixels, monthly items 152,577,803 to 152,577,804, so a pixel can hold a value in one and 65535 in the other: mask 65535 in both rasters before a join.

## Provenance

Each item's `source` asset names the NetCDF and its md5; `ghap:zenodo_record` names the record version it came from.
