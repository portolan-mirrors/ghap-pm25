# GlobalHighPM2.5 annual mean PM2.5, 1 km (yearly)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/collection.json) · [Source repository](https://github.com/portolan-mirrors/ghap-pm25) · [Report a problem](https://github.com/portolan-mirrors/ghap-pm25/issues) · [Hosting repository](https://source.coop/portolan-mirrors/ghap-pm25)

How much fine particulate matter people breathe near the ground, as the annual mean of each year from 2000 to 2022, on a 0.01 degree grid (about 1.1 km at the equator) covering all land except Antarctica. Jing Wei (Peking University) and co-authors estimate it by machine learning from ground monitors, satellite aerosol products, reanalysis and model simulations, with no gaps ([Wei et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/)). The collection holds 23 items, one per year, in 3 decade groups. The land pixel mean was 14.4 µg/m³ in 2000 and 11.5 µg/m³ in 2022; the table below gives every year.

<!-- Claim: 23 items. SELECT count(*) AS items FROM 'https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/items.parquet' HAVING count(*) <> 23 -->
<!-- Claim: the items run from pm25-yearly-2000 to pm25-yearly-2022. SELECT min(id) AS first, max(id) AS last FROM 'https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/items.parquet' HAVING min(id) <> 'pm25-yearly-2000' OR max(id) <> 'pm25-yearly-2022' -->
<!-- Claim: pixels at or below 5 µg/m³ are 0.5% in 2000 and 32.7% in 2022. SELECT id, "ghap:pm25_le5_pixel_percent" FROM 'https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/items.parquet' WHERE (id = 'pm25-yearly-2000' AND round("ghap:pm25_le5_pixel_percent", 1) <> 0.5) OR (id = 'pm25-yearly-2022' AND round("ghap:pm25_le5_pixel_percent", 1) <> 32.7) -->

## Suggested uses

- Population exposure and health-burden studies, as the paper itself does with this dataset ([Wei et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/)).
- Comparing places and years against the WHO 2021 guideline levels.

Not suited to: regulatory compliance at a site, street-scale (sub-kilometre) contrasts, or single pollution episodes (use the upstream daily grids).

## Groups

| Group | Items | Period |
|---|---|---|
| [2000s](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/2000s/catalog.json) | 10 | 2000 to 2009 |
| [2010s](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/2010s/catalog.json) | 10 | 2010 to 2019 |
| [2020s](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/2020s/catalog.json) | 3 | 2020 to 2022 |

## Each item

| Asset | What it is |
|---|---|
| `data` (`pm25.tif`) | One uint16 band, PM2.5 in tenths of a µg/m³ (scale 0.1), 65535 = no data, EPSG:4326, 36000 x 18000 pixels, the NetCDF's stored values (see Licence and provenance for the pixel check). |
| `who-class` (`who-class.tif`) | The data in the eight classes below, reprojected by nearest neighbour to a 611 m Web Mercator grid, paletted, for maps at full resolution; its pixel indices differ from `pm25.tif`'s. |
| `source` | The upstream NetCDF on Zenodo, with its size and md5. |

## Change in annual mean PM2.5

The collection asset `change` (`change.tif`, style `styles/change.json`) maps the 2022 annual mean minus 2000 annual mean, from the items' `pm25.tif` averaged onto a 2.4 km Web Mercator grid, as an RGBA picture (`tools/make_change.py`). Shares count 2.4 km pixels, not area:

| Class | µg/m³ | Colour | Share of land pixels |
|---|---|---|---|
| 1 | fell by 20 or more | `#053061` | 0.5% |
| 2 | fell by 10 to 20 | `#2166ac` | 6.2% |
| 3 | fell by 5 to 10 | `#4393c3` | 33.1% |
| 4 | fell by 2 to 5 | `#92c5de` | 39.2% |
| 5 | changed by up to 2 | `#f7f7f7` | 13.0% |
| 6 | rose by 2 to 5 | `#f4a582` | 3.5% |
| 7 | rose by 5 to 10 | `#d6604d` | 3.0% |
| 8 | rose by 10 to 20 | `#b2182b` | 1.5% |
| 9 | rose by more than 20 | `#67001f` | 0.1% |

## Concentration bands

| Class | PM2.5 (µg/m³) | Reference value at the upper edge | Colour |
|---|---|---|---|
| 1 | 0 to 5 | upper edge 5, the WHO 2021 annual AQG level, a reference value only | `#1a9641` |
| 2 | 5 to 10 | upper edge 10, the WHO annual interim target 4 level, a reference value only | `#a6d96a` |
| 3 | 10 to 15 | upper edge 15, the WHO annual interim target 3 level, a reference value only | `#ffffbf` |
| 4 | 15 to 25 | upper edge 25, the WHO annual interim target 2 level, a reference value only | `#fdae61` |
| 5 | 25 to 35 | upper edge 35, the WHO annual interim target 1 level, a reference value only | `#f46d43` |
| 6 | 35 to 50 | above the WHO annual interim target 1 level (35); 50 is not a WHO annual level | `#d73027` |
| 7 | 50 to 75 | the 50 and 75 edges are not WHO annual levels | `#a50026` |
| 8 | over 75 | 75 is not a WHO annual level | `#54002a` |

## Measured per period

Pixel statistics over land, from the COGs' embedded statistics and the class counts made at conversion (unweighted pixels, not area):

| Period | Land pixel mean (µg/m³) | Max (µg/m³) | Pixels at or below 5 µg/m³ |
|---|---|---|---|
| 2000 | 14.4 | 158.5 | 0.5% |
| 2001 | 13.0 | 136.5 | 6.4% |
| 2002 | 13.1 | 152.6 | 4.9% |
| 2003 | 14.9 | 141.9 | 16.2% |
| 2004 | 14.7 | 158.1 | 22.9% |
| 2005 | 15.1 | 149.1 | 21.5% |
| 2006 | 14.8 | 155.2 | 18.2% |
| 2007 | 15.0 | 158.4 | 21.5% |
| 2008 | 15.3 | 149.9 | 20.8% |
| 2009 | 14.7 | 151.5 | 17.1% |
| 2010 | 15.4 | 136.7 | 19.9% |
| 2011 | 15.1 | 140.7 | 17.1% |
| 2012 | 15.0 | 142.4 | 17.4% |
| 2013 | 14.2 | 155.2 | 19.9% |
| 2014 | 14.3 | 148.4 | 15.5% |
| 2015 | 14.3 | 160.8 | 14.5% |
| 2016 | 14.3 | 166.9 | 22.1% |
| 2017 | 13.3 | 162.7 | 21.8% |
| 2018 | 13.2 | 136.6 | 26.3% |
| 2019 | 12.7 | 150.6 | 26.1% |
| 2020 | 11.5 | 150.8 | 28.2% |
| 2021 | 11.9 | 151.3 | 26.0% |
| 2022 | 11.5 | 141.3 | 32.7% |

## Quickstart

Read one year at three city centres with rasterio: [one year at a point](AGENTS.md#recipe-one-year-at-a-point). For a series over every year, driven by the DuckDB item index: [a time series from the item index](AGENTS.md#recipe-a-time-series-from-the-item-index).

## Accuracy

The Zenodo record reports cross-validation coefficients of determination (CV-R²) of 0.91, 0.97 and 0.98 and root-mean-square errors of 9.20, 4.15 and 2.77 µg/m³ for the daily, monthly and annual estimates ([record 21975240](https://zenodo.org/records/21975240)).

## Known limitations

- **Modelled, not measured.** Each pixel is a machine-learning estimate from ground measurements, satellite products, reanalysis and model simulations ([record](https://zenodo.org/records/21975240)). The error figures above are global cross-validation statistics; the upstream publishes no per-pixel uncertainty layer, so error in a region with few monitors is not quantified here.
- **Grid placement.** Cells are placed by their upper-left corner as the publisher's converter does, which may differ by half a cell from the NetCDF's "center" label. Details in the [root agent guide](../AGENTS.md#quirks).
- **Times are UTC.** The record notes that "the data are recorded in UTC time".
- **The bands are concentration ranges, not compliance.** Their edges up to 35 µg/m³ are the WHO 2021 *annual-mean* guideline and interim-target levels ([WHO 2021](https://www.who.int/publications/i/item/9789240034228), Table 0.1), used as reference values. WHO sets no monthly guideline, so on the monthly maps a band only says how high the concentration is; even for an annual mean, a modelled 1 km value is not a compliance test. The 50 and 75 µg/m³ breaks are this mirror's, not WHO annual levels (WHO uses them as 24-hour interim targets).
- **Pixel shares are not area shares.** `ghap:pm25_le5_pixel_percent` counts 0.01 degree pixels, which shrink towards the poles, so high latitudes weigh more than their area.
- **Not for site compliance.** A 1 km modelled mean is not a regulatory monitor reading.
- **Early years read higher in remote regions.** Land pixels at or below 5 µg/m³ go from 0.5% in 2000 to 32.7% in 2022 (annual means). Most of the change is in sparsely monitored land north of 50° N: counted at full resolution (`tools/regional.py`), 0.6% of the land pixels there are at or below 5 µg/m³ in 2000 and 71.2% in 2022. Part of that trend may come from the model and its inputs rather than the air, so treat long-term trends in remote regions with care.

## Licence and provenance

CC BY 4.0 ([Zenodo record](https://zenodo.org/records/21975240)). Converted from the files named in each item's `source` asset by `tools/convert.py` in the [source repository](https://github.com/portolan-mirrors/ghap-pm25). `tools/verify_lossless.py` compared every pixel of 23 of these 23 data COGs with their NetCDF; 23 are identical.
