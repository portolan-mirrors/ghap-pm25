# ghap-pm25: GlobalHighPM2.5 on Source Cooperative

A git-backed [Portolan](https://www.portolan-sdi.org/) mirror of
[GlobalHighPM2.5](https://zenodo.org/records/21975240), the PM2.5 product of
Jing Wei and co-authors' GlobalHighAirPollutants (GHAP) series: gap-free
ground-level PM2.5 over all land except Antarctica at 0.01 degree (about 1 km), yearly and
monthly from 2000 ([Wei et al. 2023, Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/), doi:10.1038/s41467-023-43862-3).
CC BY 4.0.

- Catalog: <https://data.source.coop/portolan-mirrors/ghap-pm25/catalog.json>
- Hosting page: <https://source.coop/portolan-mirrors/ghap-pm25>
- Data browser: <https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/catalog.json>
- Tracking issue: [portolan-data#133](https://github.com/portolan-sdi/portolan-data/issues/133)
- Contact: nissim@radiant.earth

## What it holds

Two collections, `pm25-yearly` and `pm25-monthly`. Each item has the upstream
NetCDF grid as a uint16 COG of its stored values (tenths of a µg/m³, fill 65535,
EPSG:4326), a paletted picture in PM2.5 concentration bands (edges up to 35 µg/m³ at the WHO 2021 annual reference levels) on the
zoom-8 Web Mercator grid so maps draw full resolution, and a link to the
NetCDF on Zenodo. The daily grids (about 900 GB of zipped NetCDF on Zenodo)
are not mirrored.

## How this mirror stays current

A weekly GitHub Actions job (`.github/workflows/sync.yml`, no agent in the
loop) asks Zenodo for the newest version of the main record and of each
per-year record it links to, about 25 requests at one a second. It compares
every yearly and monthly file's name and md5 with `state/`. Only new or
changed files are downloaded and converted; the tree is rebuilt, gated and
published to Source Cooperative with the org's OIDC role, and the state is
committed back. A week with no change downloads and publishes nothing. A
weekly docs check re-runs every documented recipe against the published
catalog.

## Working on it

Read [AGENTS.md](AGENTS.md): layout of the tools, state files, rebuild,
publishing and validation. `python3 tests/run_all.py` runs every gate.
