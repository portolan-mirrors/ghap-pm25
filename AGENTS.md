<!-- ops-sync:begin — synced from portolan-sdi/portolan-ops. Edit there, not here. -->
# Portolan agent norms

All agents MUST read this document before starting work, with no exceptions, ever. (Claude Code does not read `AGENTS.md` but imports this file via a one-line `CLAUDE.md`.) Most of this content is synced downstream from `portolan-ops`. Put repo-specific instructions in `AGENTS.md`, never in `CLAUDE.md`, which the sync overwrites.

## Ground rules

Before you start work, read [norms/repos.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md). Also read each norm the task touches: [norms/ci.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/ci.md) for a workflow or CI change, [norms/prose.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/prose.md) for prose you publish, and [norms/docs.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/docs.md) for docs. The [policies](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/) cover contribution, conduct, AI use, and security. Read the policy a task touches. Report a vulnerability as [SECURITY.md](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/SECURITY.md) says.

The [portolan-spec](https://github.com/portolan-sdi/portolan-spec) repo is the absolute ground truth for the Portolan spec. All other tools are downstream of it.

Before documenting any command, flag, or API, verify that it exists.

Use conventional commits always.

All tickets and PRs MUST follow the [templates](https://github.com/portolan-sdi/portolan-ops/blob/main/templates/).

GitHub applies issue forms only in the web UI. With `gh issue create`, write each form field as a `### <field label>` heading, in the form's order. Include each field the selected form requires. When the form has a Priority field, give one of `P0` to `P3` from the [priority rubric](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md#priority). Pass the form's type label with `--label`, and pass the body with `--body-file`.

## Org-wide facts

The canonical homepage is <https://www.portolan-sdi.org/>.

Community discussion happens in the [Portolan Google Group](https://groups.google.com/g/portolan) and the [Portolan channel](https://cloudnativegeo.slack.com/archives/C0A1JBH9529) in Cloud-Native Geo Slack. Planning happens in [org-level GitHub projects](https://github.com/orgs/portolan-sdi/projects/1).

Files between `ops-sync` markers are synced from [portolan-ops](https://github.com/portolan-sdi/portolan-ops). They are overwritten on every sync run. To change one, edit it in portolan-ops.

One canonical home per fact. If a value like a color, URL, or policy line exists in portolan-ops, link to it rather than copying it.
<!-- ops-sync:end -->

# GlobalHighPM2.5 (GHAP): git-backed Portolan mirror

The tools and tracked metadata of a Portolan catalog of Wei et al.'s
GlobalHighPM2.5 (yearly and monthly 1 km PM2.5 over land), published to
Source Cooperative at `s3://portolan-mirrors/ghap-pm25` and served at
<https://data.source.coop/portolan-mirrors/ghap-pm25/catalog.json>.
Tracking issue: [portolan-data#133](https://github.com/portolan-sdi/portolan-data/issues/133).
Contact: nissim@radiant.earth.

### Be gentle with Zenodo

Every Zenodo request goes through `tools/fetch.py`: one at a time, at least
1.1 s apart, with back-off on 429 and 5xx. Never add a second reader or a
thread pool, and never route around a 429 or a block (for example by
running the download from another machine or from CI because this one is
blocked). Other mirrors read Zenodo from the same VM.

### Edit the generator, not its output

`tools/build_catalog.py` writes every STAC object, README.md and AGENTS.md
under `catalog/`, the styles and the `items.parquet` files, from `state/`.
`tools/docs.py` holds the prose, `tools/recipes.py` the documented code,
`tools/ghap.py` the grid, the WHO classes and the paths.
`tools/make_overview.py` renders overviews and thumbnails, `tools/make_change.py`
the change and seasonal-range pictures, `tools/icon.py`
the icon. Nothing under `catalog/` is hand-written; `tests/test_generated.py`
fails when a rebuild would change a tracked file.

### State

* `state/upstream.json`: the newest version of the main record and of each
  per-year record, with every yearly and monthly file's size and md5, and
  the daily files' count and bytes per year (`tools/fetch.py`).
* `state/items/<item>.json`: per converted NetCDF, the COGs' sizes, sha256,
  grids, statistics, class pixel counts and valid bbox (`tools/convert.py`).
* `state/overviews/<collection>.json`: the collection overview's digests.
* `state/thumbnails/<collection>.json`: what each thumbnail was drawn from,
  with its title and description (`tools/make_overview.py`).
* `state/lossless.json`: per item, whether every pixel of `pm25.tif` equals
  its NetCDF (`tools/verify_lossless.py`).
* `state/regional.json`: the north-of-50 N clean-pixel shares of the first and
  last annual means (`tools/regional.py`), printed while their checksums match.
* `state/derived/<collection>.json`: the change and seasonal-range pictures'
  inputs, classes and digests (`tools/make_change.py`).
* `state/queries.json`: the documented recipes' output against the
  published catalog (`tools/run_queries.py`).

Never hand-edit them.

### Rebuild from nothing

```bash
uv venv --system-site-packages .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python tools/fetch.py --out /scratch/work/ghap-pm25/src      # ~26 GB, a few hours
cp /scratch/work/ghap-pm25/src/manifest.json state/upstream.json
systemd-run --user --scope -p MemoryMax=40G .venv/bin/python tools/convert.py --workers 6 --threads 6
.venv/bin/python tools/verify_lossless.py
.venv/bin/python tools/regional.py
.venv/bin/python tools/make_change.py      # before make_overview.py: a thumbnail may draw its picture
.venv/bin/python tools/make_overview.py
.venv/bin/python tools/build_catalog.py --link-data
```

`GHAP_SRC` and `GHAP_DATA` override the download and COG directories
(defaults under `/scratch/work/ghap-pm25/`).

### Publishing

Local: `env -u AWS_PROFILE .venv/bin/python tools/publish.py --via-proxy --confirm`
(a `source-coop-proxy` AWS profile whose `credential_process` is
`source-coop creds`; never export the creds into the shell). CI publishes
with the org OIDC role (`publish.yml` on push to main, `sync.yml`). After a
data change run `tools/run_queries.py`, rebuild, and publish again so the
docs print the new outputs.

### How this mirror stays current

`.github/workflows/sync.yml` runs weekly. `tools/sync.py` compares the newest
Zenodo versions with `state/` and converts only the due files; see its
docstring. More than 20 due files at once is refused in CI: rebuild locally.

### Validation

`python3 tests/run_all.py` runs every gate. `rashid check catalog` (with data)
must report no errors before a publish.
