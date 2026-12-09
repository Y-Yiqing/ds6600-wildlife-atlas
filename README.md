# Wildlife Behavior Atlas

This pipeline collects behavior annotations from three public camera-trap datasets (MammAlps, PanAf500 and PanAf20K), checks each animal name against GBIF, and loads the result into PostgreSQL. The dashboard shows which behaviors are tagged together in the same video and finds the exact frames where an animal was annotated doing something.

**Live dashboard:** [ds6600-wildlife-atlas.onrender.com](https://ds6600-wildlife-atlas.onrender.com)

DS 6600 · University of Virginia · educational, noncommercial use. [Review guide](REVIEW.md) · [Teaching-code map](TEACHING_CODE.md) · [AI assistance record](AI_USE.md)

---

## What this project does

Researchers who film wild animals with camera traps describe behavior at two different levels. Some datasets tag a whole video with every behavior that appears in it. Others draw a box around each animal in each frame and name its action. The two kinds of record answer different questions, and a reader can easily mix them up. This project keeps both kinds in one database without merging them, so each count states what one record means.

A visitor can find out, for example, that 1,095 of the 1,153 PanAf20K videos tagged *tool use* are also tagged *feeding* (95.0%), compared with 5,209 of the 14,481 videos without tool use (36.0%). A menu restricts this to one official split; the test split alone gives 220 of 232 (94.8%) against 1,048 of 2,911 (36.0%). A box at the top of the page states three findings with a link to each. A heatmap compares every pair of behaviors in the same way. The video list can show the exceptions instead, for example the 58 videos tagged *tool use* but not *feeding*, and any list can be downloaded as CSV. The player beside the comparison chart streams the selected PanAf20K recording from the source deposit and shows all of its labels. The frame tab streams PanAf500 recordings directly. The MammAlps play button fetches just the selected MP4 from the original Zenodo ZIP, verifies the archive entry and plays it in the browser. A second tab lists the frames where a chosen animal performs a chosen action, with the original frame number and box, and links back to the source file. The release contains every published annotation file: 2,459 MammAlps frame files, 500 PanAf500 frame files and the 15,634 videos in the three PanAf20K label CSVs.

## Data sources

| Source | What it provides | Access | License |
|---|---|---|---|
| [MammAlps v3](https://zenodo.org/records/15588220) | Frame-by-frame boxes, species, primary and secondary action, and broader activity for Alpine mammals. All 2,459 annotation files are used. | Public ZIP on Zenodo, no key | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) |
| [PanAf500](https://data.bris.ac.uk/data/dataset/1h73erszj3ckn2qjwm4sqmr2wt) | Frame-by-frame boxes and behaviour for chimpanzees and gorillas. All 500 JSON files (train, validation and test folders) are used. | Public HTTPS files at the University of Bristol, no key | [Non-Commercial Government Licence v2](https://www.nationalarchives.gov.uk/doc/non-commercial-government-licence/version/2/) |
| [PanAf20K labels](https://data.bris.ac.uk/datasets/1h73erszj3ckn2qjwm4sqmr2wt/PanAf20K/annotations/) | 18 true/false behavior tags for each of 15,634 videos, in train, val and test CSVs (10,943, 1,548 and 3,143 videos) | Public CSVs at the same deposit, no key | Non-Commercial Government Licence v2 |
| [GBIF species match API](https://techdocs.gbif.org/en/openapi/v1/species) | Scientific name, rank and GBIF key for each animal label | Public REST API, no key | GBIF Backbone Taxonomy, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

How the sources relate. Every animal label in MammAlps and PanAf500 is linked to a GBIF taxon through the `taxon_map` table. PanAf500 and PanAf20K come from the same Pan African Programme but name their videos differently and publish no crosswalk. `tools/match_panaf_videos.py` compares the MP4 files themselves: a PanAf500 file can only equal a PanAf20K file of the same size, and each same-size candidate is then hashed with SHA-256. All 500 PanAf500 videos have a byte-identical file in PanAf20K. For 287 of them that file carries tags, and the `video_matches` table stores those 287 pairs with the shared hash. Seven PanAf20K files are stored twice, once with tags and once without, so the tagged copy is the one kept. The frame tab names the twin and its tags, and the video list on the first tab names the frame-by-frame copy. The two collections split these videos differently: 47 PanAf20K test videos are PanAf500 training videos, which matters for anyone who trains on one collection and tests on the other.

Notes for a future reader:

- **MammAlps.** The annotations come as one ZIP archive. `src/extract.py` checks its SHA-256 digest before reading, so a changed edition stops the pipeline. All 2,459 members are listed in `tools/mammalps-members.json`. Red deer make up 97.6% of the 953,456 frame records, and 748 files contain no animal at all; they are kept as videos with no observations.
- **PanAf500.** All 500 JSON files, 400 in the train folder, 25 in validation and 75 in test (`tools/panaf500-members.json`). The folder is stored as `videos.split`. Frame numbers start at 1, and the files give no frame rate.
- **PanAf20K.** Each flag is the string `True` or `False`. Each CSV also stores the same flags as a list in a `label` column, and the pipeline stops if the two disagree. The CSV a video comes from is stored as `videos.split`. 51 videos are tagged *no behaviour* together with another behavior. They are kept and flagged, and the dashboard can leave them out.
- **GBIF.** Matching sends the name with its family. Fox, hare, roe deer, chimpanzee and gorilla are deliberately resolved only to genus. The seven replies are frozen in `data/sample/gbif/`, and a changed name, rank or key stops the load for review. The pipeline makes seven GBIF calls in total.

Full credits for each dataset and its authors are in [docs/sources.html](https://y-yiqing.github.io/ds6600-wildlife-atlas/sources.html).

## How the pipeline works

```
src/extract.py     downloads every annotation file and the GBIF replies to data/raw/ and checks their digests
src/transform.py   parses the two JSON layouts and the CSVs, checks every join, returns seven tables
src/model.py       one description of each table, used for the PostgreSQL DDL and the documentation
src/load.py        writes the seven tables to PostgreSQL in one transaction
src/queries.py     the SQL the dashboard runs
src/app.py         the Dash app the deployment runs
flow.py            runs extract, transform and load as Prefect tasks
```

1. `python -m src.extract` downloads the files listed in the selection manifests and the GBIF replies into `data/raw/`. Files already there are reused. All input digests must match `audit/input-checksums.json`.
2. `src/transform.py` turns each frame annotation into one row per animal per frame, keeping the original spellings, secondary action, box and frame number. It checks the CSV flag list, turns every `True` flag into one video-label row, and confirms with `pandas.merge(validate="many_to_one", indicator=True)` that every foreign key finds its parent. `data/processed/` stays empty because the tables go straight to the loader.
3. `python -m src.load` creates the tables with their keys and writes them with `pandas.to_sql` (chunk size 1000) inside one transaction. It stores a digest of the inputs and skips the load when nothing changed. The target database must be called `wildlife_atlas_ds6600`.
4. Render serves `src.app:server` through Gunicorn. In production the app connects with a pooled, read-only database role.
5. `python flow.py` runs the same steps as Prefect tasks. The extraction task retries twice, 60 seconds apart. The manual **rebuild pipeline** workflow on GitHub Actions runs `flow.py` against a fresh PostgreSQL service.

## Database

PostgreSQL 16: Neon in production and a local container for the sample. There are seven data tables and one technical table.

- `videos` has one row per source video. Each video has many `observations` (one animal in one frame) and many `video_labels` (one positive whole-video tag).
- `taxa` has one row per GBIF taxon. Each taxon has many `taxon_map` rows, and each `taxon_map` row (one animal label in one source) has many `observations`.
- `behavior_labels` lists the 18 PanAf20K tags. Each tag has many `video_labels`.
- `video_matches` links a PanAf500 video to the PanAf20K video with the same MP4 file. Both sides point to `videos`, and each video has at most one twin.
- `release_manifest` stores the input digest of the current load and is not linked to the other tables.

Video IDs are unique only within a source, so most keys are compound, for example (`source_id`, `video_id`, `frame_id`, `animal_id`) for an observation.

**Documentation:** [Public database guide on dbdocs](https://dbdocs.io/y-yiqing/ds6600-wildlife-atlas). [y-yiqing.github.io/ds6600-wildlife-atlas](https://y-yiqing.github.io/ds6600-wildlife-atlas/) has the field dictionary, the ER diagram, the [DBML schema](docs/wildlife.dbml) and an example SQL query. `tools/build_docs.py` generates all of it from `src/model.py`.

## Running this yourself

### What you need

The sample needs only Docker. No source needs an API key. For the full release you also need Python 3.12 and two connection strings for a dedicated PostgreSQL database: one that can write and one read-only. Copy `.env.example` to `.env` and fill in your own values:

```
cp .env.example .env
```

Never commit `.env`. It is already in `.gitignore`. If a real connection string is ever committed, change that database password; deleting the line does not remove it from the history.

### Running it

The sample runs in two containers without any credentials:

```
docker compose build
docker compose up
```

Then open http://127.0.0.1:8068. The first build downloads the Python and PostgreSQL images and takes a few minutes. A one-time `seed` container loads `data/sample/` into a private PostgreSQL volume before the app starts. On the frame tab, *walking* gives 2 videos and 483 rows.

For the full release, set both URLs in `.env` and run:

```
python -m src.extract
python -m src.load
gunicorn --bind 127.0.0.1:8066 src.app:server
```

`python flow.py` runs the first two steps as a Prefect flow instead; install `requirements-pipeline.txt` first. The download time depends on the network. With the files cached, the full load to Neon took two and a half to three minutes from the original workstation (141 and 184 seconds in two runs). After loading, give the app's role `SELECT` on the project tables and `USAGE` on their schema.

### Running the tests

The validation checks run against `data/sample/`, so they work without credentials or a network:

```
pytest
```

The 34 tests cover the data pipeline, dashboard queries and recording selection. Pandera checks types and ranges. The pipeline must reject a changed flag list, an unknown flag value, a duplicate frame, and a GBIF reply whose name or rank changed, and a video match that is not one-to-one. A match is kept only when the PanAf20K copy has tags. Known records copied by hand from the source files must come out unchanged, and the number of video-label rows must equal the number of `True` cells in the CSV. Finally, `tests/test_dashboard_queries.py` runs the dashboard's own SQL on the sample through DuckDB and compares every answer with counts taken straight from the files, including the video lists for both tags and for the first tag only.

Independent checks for the full release are in `tools/`. `python tools/check_original.py` recomputes the headline numbers from each original CSV with DuckDB. `tools/release_evidence.py` compares the published database with the source files. The [review guide](REVIEW.md) explains these and a browser test.

## Repository layout

```
data/raw/            downloaded source files (not committed, see below)
data/processed/      unused: transform.py hands its tables straight to load.py
data/sample/         small committed sample the tests and the Docker demo run against
src/                 pipeline code and the Dash app
tests/               validation checks and unit tests
tools/               selection manifests, independent checks and the documentation builder
docs/                database documentation published with GitHub Pages
audit/               frozen input digests and saved results of the release checks
.github/workflows/   tests on every push, and the manual full rebuild
.env.example         every variable this project needs, with placeholder values
```

**`data/raw/` is not committed.** The full inputs are only needed to rebuild the release, and both dataset licenses are noncommercial. `python -m src.extract` downloads the files from the URLs in [Data sources](#data-sources) and checks them against the SHA-256 digests in `audit/input-checksums.json`.

## Limitations

- A whole-video tag says that a behavior happened somewhere in the video. It gives no time, no animal identity and no cause. Two tags in the same video do not mean the same animal did both.
- One animal visible for many frames produces many rows, so row counts on the frame tab measure annotation effort as much as behavior.
- Where a camera stands decides what it films, and red deer fill 97.6% of the MammAlps rows. None of the counts estimate how often animals behave this way in the wild.
- The "times as common" comparisons are descriptive. They carry no confidence interval, and pairs with fewer than five videos are greyed out rather than tested.
- 51 PanAf20K videos are tagged *no behaviour* together with another behavior, which is probably a labelling slip. They are kept and can be excluded.
- Five animal labels are resolved only to genus, so the database cannot say which species of fox, hare, roe deer, chimpanzee or gorilla was filmed.
- Only byte-identical MP4 files are linked between PanAf500 and PanAf20K. A re-encoded or trimmed copy of the same recording would not be found. The two collections also assign the same video to different splits, so a split filter on one does not carry over to the other.
- The GBIF replies are frozen. A later change in GBIF's taxonomy is not picked up without review.
- No video, image or precise camera location is copied or hosted here. Ape clips play straight from the University of Bristol deposit, which serves each MP4 on its own. For MammAlps, a current browser with raw-deflate decompression support fetches one recording on demand. The button shows its compressed transfer size. The playback index can be rebuilt from the v3 media ZIP with `python tools/index_mammalps_media.py mammalps_v1.zip`.

## Use of generative AI

OpenAI Codex and Anthropic Claude assisted with the code, the dashboard text, the database documentation and this README. The [AI assistance record](AI_USE.md) lists what each tool did. Every AI-assisted commit carries an `Assisted-by:` trailer. The final report is written by the author.

## License

The code in this repository is unlicensed. The annotation data belongs to its original sources and is used under the licenses listed in [Data sources](#data-sources), all of which restrict use to noncommercial purposes. This project asserts no new license on third-party material.
