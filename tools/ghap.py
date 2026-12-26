"""Shared facts about GlobalHighPM2.5 and this mirror's layout.

Every other tool imports its names, paths and class breaks from here, so the
catalog, the COGs, the styles and the docs cannot disagree.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STATE = ROOT / "state"
# Converted COGs. Re-buildable from the NetCDF, so they live on the big scratch
# disk locally; CI uses a directory under work/.
DATA = Path(os.environ.get("GHAP_DATA", "/scratch/work/ghap-pm25/data"))
SRC = Path(os.environ.get("GHAP_SRC", "/scratch/work/ghap-pm25/src"))

PUBLIC_BASE = "https://data.source.coop/portolan-mirrors/ghap-pm25"
HUMAN_BASE = "https://source.coop/portolan-mirrors/ghap-pm25"
REPO = "https://github.com/portolan-mirrors/ghap-pm25"

# Upstream NetCDF: uint16, scale 0.1, offset 0, fill 65535, units ug/m3.
NODATA = 65535
SCALE = 0.1
OFFSET = 0.0
UNIT = "µg/m³"            # the NetCDF spells it "µg/m3"
UPSTREAM_UNIT = "µg/m3"
WIDTH, HEIGHT = 36000, 18000
RES = 0.01
# The publisher's own nc2geotiff.py puts the upper-left corner at
# (lon.min(), lat.max()) = (-180, 90) with 0.01 degree cells.
BOUNDS = (-180.0, -90.0, 180.0, 90.0)

# WHO 2021 global air quality guidelines, annual mean PM2.5 (Table 0.1 of the
# guidelines, https://www.who.int/publications/i/item/9789240034228):
# AQG level 5; interim targets IT-4 10, IT-3 15, IT-2 25, IT-1 35 ug/m3.
# Two breaks above IT-1 (50 and 75) are this mirror's, to separate the most
# polluted land; they are not WHO annual levels.
# (upper bound in ug/m3 or None, class value, label, colour)
CLASSES = [
    (5.0, 1, "0 to 5 µg/m³: meets the WHO air quality guideline (AQG 5)", "#1a9641"),
    (10.0, 2, "5 to 10 µg/m³: meets WHO interim target 4 (IT-4 10)", "#a6d96a"),
    (15.0, 3, "10 to 15 µg/m³: meets WHO interim target 3 (IT-3 15)", "#ffffbf"),
    (25.0, 4, "15 to 25 µg/m³: meets WHO interim target 2 (IT-2 25)", "#fdae61"),
    (35.0, 5, "25 to 35 µg/m³: meets WHO interim target 1 (IT-1 35)", "#f46d43"),
    (50.0, 6, "35 to 50 µg/m³: above WHO interim target 1", "#d73027"),
    (75.0, 7, "50 to 75 µg/m³: above WHO interim target 1", "#a50026"),
    (None, 8, "over 75 µg/m³: above WHO interim target 1", "#54002a"),
]
CLASS_NODATA = 0
CLASS_NAMES = {1: "aqg", 2: "it4", 3: "it3", 4: "it2", 5: "it1",
               6: "above-it1-35-50", 7: "above-it1-50-75", 8: "above-it1-75"}
WHO_URL = "https://www.who.int/publications/i/item/9789240034228"


def rgb(hex_colour: str) -> tuple[int, int, int]:
    h = hex_colour.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def raw_breaks() -> list[int]:
    """Upper bounds in stored units (0.1 ug/m3) for numpy.digitize(right=True)."""
    return [round(b / SCALE) for b, *_ in CLASSES if b is not None]


# Web Mercator grid of the visual COGs: zoom 8 (611 m pixels, finer than the
# 0.01 degree cells everywhere), cropped to the land the data covers.
HALF = 20037508.342789244
VISUAL_ZOOM = 8
OVERVIEW_ZOOM = 6
LAT_SOUTH, LAT_NORTH = -60.0, 84.0

COLLECTIONS = {
    "pm25-yearly": {
        "product": "Y1K",
        "title": "GlobalHighPM2.5 annual mean PM2.5, 1 km (yearly)",
        "cadence": "yearly",
    },
    "pm25-monthly": {
        "product": "M1K",
        "title": "GlobalHighPM2.5 monthly mean PM2.5, 1 km (monthly)",
        "cadence": "monthly",
    },
}


def collection_of(product: str) -> str:
    return next(c for c, v in COLLECTIONS.items() if v["product"] == product)


def item_id(product: str, year: int, month: int | None) -> str:
    if product == "Y1K":
        return f"pm25-yearly-{year}"
    return f"pm25-monthly-{year}-{month:02d}"


def group_of(product: str, year: int) -> str:
    """The subcatalog an item sits in: a decade of years, or one year of months."""
    if product == "Y1K":
        start = year // 10 * 10
        return f"{start}s"
    return str(year)


def item_rel(product: str, year: int, month: int | None) -> Path:
    """Item directory relative to the catalog root."""
    return Path(collection_of(product)) / group_of(product, year) / item_id(product, year, month)


DATA_NAME = "pm25.tif"
# The view a collection's default style and thumbnail show: the WHO-class
# overview, or the derived picture tools/make_change.py writes.
DEFAULT_VIEW = {"pm25-yearly": "who-class", "pm25-monthly": "seasonal-range"}
VISUAL_NAME = "who-class.tif"
