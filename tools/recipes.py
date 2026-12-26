"""The documented recipes, as code.

docs.py prints each recipe into the AGENTS.md files, and run_queries.py runs
exactly the same text and stores its output in state/queries.json, which the
docs print under the code. tests/test_doc_queries.py re-runs them against the
published catalog and fails when the output changes.
"""
BASE = "https://data.source.coop/portolan-mirrors/ghap-pm25"

POINT_2022 = '''import rasterio

# 2022 annual mean PM2.5 at three city centres (lon, lat).
url = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/2020s/pm25-yearly-2022/pm25.tif"
cities = {"Delhi": (77.209, 28.614), "Beijing": (116.397, 39.909), "Paris": (2.352, 48.857)}
with rasterio.open(url) as src:
    for name, raw in zip(cities, src.sample(cities.values())):
        value = raw[0] * src.scales[0] + src.offsets[0]  # stored in tenths of a µg/m³
        print(f"{name}: {value:.1f} µg/m³")'''

TIMESERIES = '''import duckdb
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
        print(item_id[-4:], round(raw * src.scales[0], 1))'''

MONTHLY = '''import rasterio

# Delhi's monthly means in 2022: the seasonal cycle the annual mean hides.
base = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/2022"
for month in range(1, 13):
    url = f"{base}/pm25-monthly-2022-{month:02d}/pm25.tif"
    with rasterio.open(url) as src:
        raw = next(src.sample([(77.209, 28.614)]))[0]
        print(f"2022-{month:02d}", round(raw * src.scales[0], 1))'''

WHO_SHARE = '''import duckdb

# Share of land pixels at or below 5 µg/m³ (the WHO 2021 annual AQG level, a
# reference value) in the first and last year, from the item index alone.
url = "https://data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/items.parquet"
for row in duckdb.sql(f"""
        SELECT id, "ghap:pm25_le5_pixel_percent" FROM read_parquet('{url}')
        WHERE id IN ('pm25-yearly-2000', 'pm25-yearly-2022') ORDER BY id""").fetchall():
    print(row)'''

RECIPES = {"point_2022": POINT_2022, "timeseries": TIMESERIES, "monthly": MONTHLY,
           "who_share": WHO_SHARE}
