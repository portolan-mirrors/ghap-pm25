# GlobalHighPM2.5 monthly mean PM2.5, 1 km (monthly)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/collection.json) · [Source repository](https://github.com/portolan-mirrors/ghap-pm25) · [Report a problem](https://github.com/portolan-mirrors/ghap-pm25/issues) · [Hosting repository](https://source.coop/portolan-mirrors/ghap-pm25)

How much fine particulate matter people breathe near the ground, as the monthly mean of each month from January 2000 to December 2022, on a 0.01 degree grid (about 1.1 km at the equator) covering all land except Antarctica. Jing Wei (Peking University) and co-authors estimate it by machine learning from ground monitors, satellite aerosol products, reanalysis and model simulations, with no gaps ([Wei et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/)). The collection holds 276 items, one per month, in 23 year groups. The table below gives the land pixel mean of each January and July, which shows the seasonal swing; every month's figures are in its item description.

<!-- Claim: 276 items. SELECT count(*) AS items FROM 'https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/items.parquet' HAVING count(*) <> 276 -->
<!-- Claim: the items run from pm25-monthly-2000-01 to pm25-monthly-2022-12. SELECT min(id) AS first, max(id) AS last FROM 'https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/items.parquet' HAVING min(id) <> 'pm25-monthly-2000-01' OR max(id) <> 'pm25-monthly-2022-12' -->

## Suggested uses

- Population exposure and health-burden studies, as the paper itself does with this dataset ([Wei et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/)).
- Seasonal patterns that the annual mean hides, and comparing months between places (the WHO guideline is an annual mean: compare against it with [pm25-yearly](../pm25-yearly/README.md)).

Not suited to: regulatory compliance at a site, street-scale (sub-kilometre) contrasts, or single pollution episodes (use the upstream daily grids).

## Groups

| Group | Items | Period |
|---|---|---|
| [2000](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2000/catalog.json) | 12 | January 2000 to December 2000 |
| [2001](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2001/catalog.json) | 12 | January 2001 to December 2001 |
| [2002](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2002/catalog.json) | 12 | January 2002 to December 2002 |
| [2003](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2003/catalog.json) | 12 | January 2003 to December 2003 |
| [2004](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2004/catalog.json) | 12 | January 2004 to December 2004 |
| [2005](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2005/catalog.json) | 12 | January 2005 to December 2005 |
| [2006](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2006/catalog.json) | 12 | January 2006 to December 2006 |
| [2007](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2007/catalog.json) | 12 | January 2007 to December 2007 |
| [2008](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2008/catalog.json) | 12 | January 2008 to December 2008 |
| [2009](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2009/catalog.json) | 12 | January 2009 to December 2009 |
| [2010](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2010/catalog.json) | 12 | January 2010 to December 2010 |
| [2011](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2011/catalog.json) | 12 | January 2011 to December 2011 |
| [2012](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2012/catalog.json) | 12 | January 2012 to December 2012 |
| [2013](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2013/catalog.json) | 12 | January 2013 to December 2013 |
| [2014](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2014/catalog.json) | 12 | January 2014 to December 2014 |
| [2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2015/catalog.json) | 12 | January 2015 to December 2015 |
| [2016](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2016/catalog.json) | 12 | January 2016 to December 2016 |
| [2017](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2017/catalog.json) | 12 | January 2017 to December 2017 |
| [2018](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2018/catalog.json) | 12 | January 2018 to December 2018 |
| [2019](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2019/catalog.json) | 12 | January 2019 to December 2019 |
| [2020](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2020/catalog.json) | 12 | January 2020 to December 2020 |
| [2021](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2021/catalog.json) | 12 | January 2021 to December 2021 |
| [2022](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2022/catalog.json) | 12 | January 2022 to December 2022 |

## Each item

| Asset | What it is |
|---|---|
| `data` (`pm25.tif`) | One uint16 band, PM2.5 in tenths of a µg/m³ (scale 0.1), 65535 = no data, EPSG:4326, 36000 x 18000 pixels, the NetCDF's stored values (see Licence and provenance for the pixel check). |
| `who-class` (`who-class.tif`) | The data in the eight classes below, reprojected by nearest neighbour to a 611 m Web Mercator grid, paletted, for maps at full resolution; its pixel indices differ from `pm25.tif`'s. |
| `source` | The upstream NetCDF on Zenodo, with its size and md5. |

## Seasonal range of monthly mean PM2.5

The collection asset `seasonal-range` (`seasonal-range.tif`, style `styles/seasonal-range.json`) maps the highest minus lowest monthly mean in 2022, from the items' `pm25.tif` averaged onto a 2.4 km Web Mercator grid, as an RGBA picture (`tools/make_change.py`). Shares count 2.4 km pixels, not area:

| Class | µg/m³ | Colour | Share of land pixels |
|---|---|---|---|
| 1 | 5 or less | `#f2f0f7` | 38.8% |
| 2 | 5 to 10 | `#cbc9e2` | 31.7% |
| 3 | 10 to 20 | `#9e9ac8` | 13.9% |
| 4 | 20 to 40 | `#756bb1` | 7.4% |
| 5 | 40 to 80 | `#54278f` | 6.9% |
| 6 | over 80 | `#2d004b` | 1.3% |

## WHO guideline classes

| Class | PM2.5 (µg/m³) | Meaning | Colour |
|---|---|---|---|
| 1 | 0 to 5 | meets the WHO air quality guideline (AQG 5) | `#1a9641` |
| 2 | 5 to 10 | meets WHO interim target 4 (IT-4 10) | `#a6d96a` |
| 3 | 10 to 15 | meets WHO interim target 3 (IT-3 15) | `#ffffbf` |
| 4 | 15 to 25 | meets WHO interim target 2 (IT-2 25) | `#fdae61` |
| 5 | 25 to 35 | meets WHO interim target 1 (IT-1 35) | `#f46d43` |
| 6 | 35 to 50 | above WHO interim target 1 | `#d73027` |
| 7 | 50 to 75 | above WHO interim target 1 | `#a50026` |
| 8 | over 75 | above WHO interim target 1 | `#54002a` |

## Measured per period

Pixel statistics over land, from the COGs' embedded statistics and the class counts made at conversion (unweighted pixels, not area):

| Period | Land pixel mean (µg/m³) | Max (µg/m³) | Pixels at or below 5 µg/m³ |
|---|---|---|---|
| January 2000 | 20.3 | 273.2 | 1.3% |
| July 2000 | 12.1 | 148.0 | 11.0% |
| January 2001 | 13.1 | 315.4 | 16.1% |
| July 2001 | 11.7 | 124.0 | 8.8% |
| January 2002 | 12.8 | 350.5 | 23.7% |
| July 2002 | 12.1 | 170.4 | 9.3% |
| January 2003 | 14.5 | 318.7 | 33.4% |
| July 2003 | 15.2 | 149.2 | 9.5% |
| January 2004 | 14.1 | 320.9 | 35.5% |
| July 2004 | 14.4 | 159.5 | 11.3% |
| January 2005 | 16.4 | 350.8 | 34.5% |
| July 2005 | 14.3 | 123.8 | 10.5% |
| January 2006 | 14.8 | 287.1 | 33.1% |
| July 2006 | 14.4 | 169.2 | 12.3% |
| January 2007 | 16.1 | 324.6 | 31.4% |
| July 2007 | 13.8 | 159.4 | 12.0% |
| January 2008 | 15.6 | 306.7 | 34.3% |
| July 2008 | 14.3 | 137.7 | 13.3% |
| January 2009 | 15.1 | 294.2 | 35.2% |
| July 2009 | 14.2 | 152.7 | 6.5% |
| January 2010 | 15.3 | 319.6 | 32.4% |
| July 2010 | 15.2 | 191.5 | 11.1% |
| January 2011 | 15.2 | 300.5 | 35.7% |
| July 2011 | 16.0 | 142.5 | 9.8% |
| January 2012 | 15.5 | 355.9 | 33.0% |
| July 2012 | 15.4 | 275.4 | 9.2% |
| January 2013 | 15.2 | 505.6 | 34.5% |
| July 2013 | 13.7 | 164.8 | 9.7% |
| January 2014 | 14.3 | 384.7 | 33.9% |
| July 2014 | 14.9 | 153.8 | 7.8% |
| January 2015 | 15.5 | 408.9 | 33.2% |
| July 2015 | 13.7 | 141.9 | 10.0% |
| January 2016 | 15.1 | 412.3 | 36.0% |
| July 2016 | 14.0 | 141.8 | 17.2% |
| January 2017 | 13.8 | 517.6 | 32.9% |
| July 2017 | 12.4 | 243.0 | 17.3% |
| January 2018 | 13.9 | 369.3 | 36.0% |
| July 2018 | 13.7 | 160.2 | 17.3% |
| January 2019 | 13.3 | 333.8 | 36.2% |
| July 2019 | 14.0 | 203.9 | 14.5% |
| January 2020 | 13.3 | 355.0 | 39.3% |
| July 2020 | 10.7 | 212.5 | 23.1% |
| January 2021 | 11.4 | 343.3 | 38.5% |
| July 2021 | 11.9 | 139.1 | 16.6% |
| January 2022 | 11.6 | 312.5 | 37.6% |
| July 2022 | 11.0 | 183.6 | 23.8% |

## Quickstart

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

The grid and quirks are in [AGENTS.md](AGENTS.md); the DuckDB item-index recipes in the [yearly guide](../pm25-yearly/AGENTS.md) work on this collection's `items.parquet` too.

## Accuracy

The Zenodo record reports cross-validation coefficients of determination (CV-R²) of 0.91, 0.97 and 0.98 and root-mean-square errors of 9.20, 4.15 and 2.77 µg/m³ for the daily, monthly and annual estimates ([record 21975240](https://zenodo.org/records/21975240)).

## Known limitations

- **Modelled, not measured.** Each pixel is a machine-learning estimate from ground measurements, satellite products, reanalysis and model simulations ([record](https://zenodo.org/records/21975240)). The error figures above are global cross-validation statistics; the upstream publishes no per-pixel uncertainty layer, so error in a region with few monitors is not quantified here.
- **Grid placement and units.** Cells are placed by their upper-left corner as the publisher's converter does, which may differ by half a cell from the NetCDF's "center" label. Details in the [root agent guide](../AGENTS.md#quirks).
- **Times are UTC.** The record notes that "the data are recorded in UTC time".
- **WHO classes are for display.** The class pictures use the WHO 2021 *annual-mean* guideline and interim targets ([WHO 2021](https://www.who.int/publications/i/item/9789240034228)). WHO sets no monthly guideline, so on the monthly maps the classes only make months comparable; they are not a compliance test. The 50 and 75 µg/m³ breaks are this mirror's, not WHO levels.
- **Pixel shares are not area shares.** `ghap:aqg_pixel_percent` counts 0.01 degree pixels, which shrink towards the poles, so high latitudes weigh more than their area.
- **Not for site compliance.** A 1 km modelled mean is not a regulatory monitor reading.
- **Early years read higher in remote regions.** Land pixels at or below 5 µg/m³ go from 0.5% in 2000 to 32.7% in 2022 (annual means). Most of the change is in sparsely monitored land north of 50° N: counted at full resolution (`tools/regional.py`), 0.6% of the land pixels there are at or below 5 µg/m³ in 2000 and 71.2% in 2022. Part of that trend may come from the model and its inputs rather than the air, so treat long-term trends in remote regions with care.

## Licence and provenance

CC BY 4.0 ([Zenodo record](https://zenodo.org/records/21975240)). Converted from the files named in each item's `source` asset by `tools/convert.py` in the [source repository](https://github.com/portolan-mirrors/ghap-pm25). `tools/verify_lossless.py` compared every pixel of 276 of these 276 data COGs with their NetCDF; 276 are identical.
