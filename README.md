# Wildlife Behavior Atlas

DS 6600 · University of Virginia · educational, noncommercial use.

[第一次使用看板](START_HERE_ZH.md) · [逐文件核查代码来源](CODE_ORIGINS_ZH.md)

[Live dashboard](https://ds6600-wildlife-atlas.onrender.com) · [Rubric and functional checks](REVIEW.md) · [Database documentation](https://y-yiqing.github.io/ds6600-wildlife-atlas/) · [Release evidence](docs/release.html) · [Teaching-code map](TEACHING_CODE.md) · [Data and license credits](docs/sources.html) · [AI assistance record](AI_USE.md)

## What this project does

Find a whole video with two behavioral tags, or locate a source animal, action and frame in a dense annotation file. The clip and frame tabs use different observation units. The public release contains 15 MammAlps frame files, 12 PanAf500 frame files, and all 3,143 clip IDs in the PanAf20K **test** split. The latter two collections come from the same PanAf project. Their IDs are not assumed to identify the same recording.

## Data sources

| Source | Access and selection | What is used |
|---|---|---|
| [MammAlps v3](https://zenodo.org/records/15588220) | Public dense-annotations ZIP, CC BY-NC 4.0. No videos needed. | Fixed list in tools/mammalps-members.json. From archive members ordered by SHA-256 of their path, include a file when it contains a taxon with fewer than three selected files. Include the classroom exemplar as well. This favors coverage over representativeness. |
| [PanAf500 / PanAf20K](https://data.bris.ac.uk/data/dataset/1h73erszj3ckn2qjwm4sqmr2wt) | Public Bristol archive, Non-Commercial Government Licence. Original paper and data credits in docs/sources.html. | First 12 JSON filenames in lexical order in the PanAf500 test directory, plus the complete video-level PanAf20K test CSV. |
| [GBIF](https://techdocs.gbif.org/en/openapi/v1/species) | Public matching API. Cached response per reviewed animal name and family. | Exact canonical matches. Fox, hare, roe deer, chimpanzee and gorilla are deliberately resolved to genus here. Unexpected name/rank changes require review. |

## How the pipeline works

1. `python -m src.extract` downloads the manifest-selected annotation files and caches GBIF responses in data/raw. The fixed archive checksum guards the selected MammAlps version. Existing inputs are reused. The sample under data/sample can be processed offline.
2. `src/transform.py` normalizes the frame JSON, verifies the CSV indicator vector, turns true flags into video-label records and audits all joins. It preserves the original label spellings, secondary action, bounding box and frame index.
3. `python -m src.load` constructs six related data tables and one technical metadata table. It records an input digest, skips an identical release, and replaces changed data in a single transaction. The target database must be dedicated to this project and called `wildlife_atlas_ds6600`.
4. `src.app:server` serves Dash through Gunicorn. In production, the pooled database role can select the project tables but cannot insert or delete.
5. Optional `python flow.py` runs acquisition, validation and loading as Prefect tasks. Install requirements-pipeline.txt first. The manual Actions workflow rebuilds a disposable database.

## Running this yourself

**Sample without cloud keys.** Install Docker and run `docker compose up -d --build`. Visit **http://127.0.0.1:8068**. Docker seeds a private Postgres 16 volume and starts the app. Expect a few minutes for the initial image download/build. This sample has 2 source-qualified frame videos and 16 whole-video CSV rows. On the frame tab, walking gives **2 videos / 483 records**. `docker compose logs seed` shows the import outcome. `docker compose stop` preserves the sample. No user database is needed.

**Full release.** Use Python 3.12. Install requirements.txt, set NEON_DATABASE_URL_UNPOOLED to a writable dedicated database, NEON_DATABASE_URL_POOLED to a read-only connection. Then run the three commands below. The loader creates constrained tables and stores an input fingerprint. Grant your app role SELECT on the project tables and USAGE on their schema. Credentials belong in an ignored .env or the provider's secret store. Source API calls used here do not require keys.

```sh
python -m src.extract
python -m src.load
gunicorn --bind 127.0.0.1:8066 src.app:server
```

A cached full load took about eight seconds from the original workstation to Neon. Source fetching depends on the archive and network. The raw files are not committed in bulk. Frozen filenames, the archive reference and SHA-256 input digests in audit/ identify this edition.

## Tests and independent checks

```sh
pytest -q
python tools/check_original.py data/raw/panaf20k_test.csv
```

With dependencies installed, both commands work without network access. For the second command first obtain the full original CSV. Pass data/sample/panaf20k_test.csv to check the smaller committed sample instead. To audit a published database, install requirements-report.txt and run `python tools/release_evidence.py`; it checks all six full tables, keys, the release fingerprint and example queries, measures five warm queries and generates a static plot. The database must be reachable for that live audit. Optional browser checks require Playwright and Chromium; see the audit guide.

## Database and limitations

[Field dictionary and ER diagram](https://y-yiqing.github.io/ds6600-wildlife-atlas/). Whole-video co-labels provide no timestamps, animal identity or causal evidence. An animal in many consecutive frames creates many records. Distinct videos are counted within source. Neither selected frame files nor the benchmark test split estimate wild population behavior. Mixed no_behaviour labels are preserved and can be filtered. No raw video or precise camera coordinates are redistributed.

## Use of generative AI and rights

See AI_USE.md for the technical assistance record. Code provenance and licenses for the source annotations are listed separately. No new license is asserted on third-party materials.

Every AI-assisted implementation commit carries an Assisted-by trailer.

The frozen rebuild uses the seven GBIF API snapshots shipped in data/sample/gbif and verifies all raw input hashes. To inspect current upstream taxonomy separately, call src.extract.pull with a fresh directory and live_taxonomy=True. Do not substitute a live result into the frozen edition without reviewing its name, rank and key.

[Session-by-session course mapping (中文)](COURSE_MAP.md) · [full filter check results](audit/filter-matrix.json) · [transaction and rollback check](audit/reload.json)
