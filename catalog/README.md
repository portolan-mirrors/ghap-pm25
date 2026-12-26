# GlobalHighPM2.5 (GHAP): 1 km ground-level PM2.5 over global land

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/catalog.json) · [Source repository](https://github.com/portolan-mirrors/ghap-pm25) · [Report a problem](https://github.com/portolan-mirrors/ghap-pm25/issues) · [Hosting repository](https://source.coop/portolan-mirrors/ghap-pm25)

Fine particles (PM2.5) are the air pollutant most tied to premature death. GlobalHighPM2.5 estimates their ground-level concentration everywhere on land except Antarctica, with no gaps from clouds or missing monitors, by fusing ground measurements, satellite remote sensing, atmospheric reanalysis and model simulations with machine learning ([Zenodo record](https://zenodo.org/records/21975240); [Wei et al. 2023, Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/)). Jing Wei at Peking University leads the GHAP series, which also covers other pollutants ([product page](https://weijing-rs.github.io/product.html)); this catalog holds PM2.5 only, with collection ids prefixed `pm25-` so other pollutants can sit beside them.

## Collections

| Collection | Items | Period | Docs |
|---|---|---|---|
| [GlobalHighPM2.5 annual mean PM2.5, 1 km (yearly)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-yearly/collection.json) | 23 | 2000 to 2022 | [README](pm25-yearly/README.md) · [AGENTS.md](pm25-yearly/AGENTS.md) |
| [GlobalHighPM2.5 monthly mean PM2.5, 1 km (monthly)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/ghap-pm25/pm25-monthly/collection.json) | 276 | January 2000 to December 2022 | [README](pm25-monthly/README.md) · [AGENTS.md](pm25-monthly/AGENTS.md) |

Each item carries the 1 km PM2.5 COG (`data`), a full-resolution picture in WHO guideline classes (`who-class`) and a link to the upstream NetCDF (`source`). Read the [agent guide](AGENTS.md) before scripting reads.

## What is not mirrored

The daily grids: the per-year Zenodo records hold 276 monthly zip archives of daily NetCDF, 897 GB compressed, which is past this mirror's size limit for a copy without approval. They stay on Zenodo, linked from each year's record.

## Accuracy

The Zenodo record reports cross-validation coefficients of determination (CV-R²) of 0.91, 0.97 and 0.98 and root-mean-square errors of 9.20, 4.15 and 2.77 µg/m³ for the daily, monthly and annual estimates ([record 21975240](https://zenodo.org/records/21975240)).

## Licence and citation

CC BY 4.0, as each Zenodo record states. Cite: Wei, J., Li, Z., Lyapustin, A., et al. (2023) [First close insight into global daily gapless 1 km PM2.5 pollution, variability, and health impact](https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/). Nature Communications 14, 8349, doi:10.1038/s41467-023-43862-3.

## Provenance

Converted from Zenodo record 21975240 (yearly files) and the per-year records it links to (monthly files), each at its newest version, by the tools in the [source repository](https://github.com/portolan-mirrors/ghap-pm25). A scheduled job checks Zenodo weekly and publishes new or changed files.
