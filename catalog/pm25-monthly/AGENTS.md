# Agent guide: GlobalHighPM2.5 monthly mean PM2.5, 1 km (monthly)

## Where things are

- Items: `pm25-monthly/<group>/<item-id>/`, item ids `pm25-monthly-YYYY-MM`, groups `YYYY`.
- Index: `https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/items.parquet` (stac-geoparquet; asset hrefs are absolute).
- Values: the `data` asset, `pm25.tif`.

## CRS and grid

EPSG:4326, 0.01 degree cells, upper-left corner (-180, 90), 36000 x 18000. Distances and areas need a projection: a cell is about 1.1 x 1.1 km at the equator and 0.55 x 1.1 km at 60 degrees. Every item shares the grid, so pixel (row, col) is the same place in every period and in the yearly collection. The `who-class` picture is EPSG:3857 and is not on this grid.

## Quirks

- Stored values are tenths of a µg/m³; apply `src.scales[0]` (0.1). 65535 is no data.
- rasterio's `sample` returns the nodata value (65535) for sea points, not a mask: check it before scaling.
- The monthly NetCDF's global attribute `GranuleID` reads `..._D1K_...` (daily) upstream; the file name and contents are monthly. The COG keeps the attribute as found.
- **Grid placement and units.** Cells are placed by their upper-left corner as the publisher's converter does, which may differ by half a cell from the NetCDF's "center" label; values are uint16 tenths of a µg/m³. Details in the [root agent guide](../AGENTS.md#quirks).

## Recipe: twelve months at a point

```python
import rasterio

# Delhi's monthly means in 2022: the seasonal cycle the annual mean hides.
base = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2022"
for month in range(1, 13):
    url = f"{base}/pm25-monthly-2022-{month:02d}/pm25.tif"
    with rasterio.open(url) as src:
        raw = next(src.sample([(77.209, 28.614)]))[0]
        print(f"2022-{month:02d}", round(raw * src.scales[0], 1))
```

Output:

```text
2022-01 148.7
2022-02 105.9
2022-03 92.2
2022-04 97.2
2022-05 78.0
2022-06 60.0
2022-07 37.7
2022-08 30.6
2022-09 39.3
2022-10 108.0
2022-11 191.6
2022-12 179.3
```

To list months from the index instead of building URLs, read `https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/items.parquet` with DuckDB (`id` and `assets.data.href` columns), as the yearly guide's time-series recipe does.

## Related

[pm25-yearly](../pm25-yearly/README.md) holds the annual means on the same grid; a pixel's row and column are the same in both, so they join by position. The masks differ: yearly items have 153,922,300 valid pixels, monthly items 152,577,803 to 152,577,804, so a pixel can hold a value in one and 65535 in the other: mask 65535 in both rasters before a join.

## Provenance

Each item's `source` asset names the NetCDF and its md5; `ghap:zenodo_record` names the record version it came from.
