# How to review Wildlife Behavior Atlas

Open the [dashboard](https://ds6600-wildlife-atlas.onrender.com), the [field guide](https://dbdocs.io/y-yiqing/ds6600-wildlife-atlas), and this repository in a private window. All three are public. A sleeping free Render instance can take roughly a minute to wake. The [health endpoint](https://ds6600-wildlife-atlas.onrender.com/health) should return status `ok` and `source_videos` of 18593. These are source-qualified IDs.

## Eight visitor checks

| Action | What to look for in the full release |
|---|---|
| Open **Behaviors seen together**. Leave tool use and feeding selected. | 1,095 of 1,153 videos (95.0%). Among the 14,481 videos without tool use, 5,209 are tagged feeding (36.0%), so feeding is 2.6 times as common with tool use. Choosing *Test* under **Official split** gives 220 of 232. Under **Watch a matching clip**, play a recording and compare its whole-video tags with the two groups in the chart. |
| Move from results page 1 to 2, then tick the box that leaves out doubtful “no behaviour” videos. | The video IDs change on page 2. The box resets the page and gives 1,091 of 1,149, with 15,583 videos counted. The 51 doubtful videos stay in the release. |
| Click any square of the heatmap that is not on the diagonal. | Both menus switch to that square's row and column, and the sentence, bar chart and table update. Hover shows the counts behind the colour. |
| Open **Animals, frame by frame**, keep both datasets, all animals, walking. Then pick a video. | 1,124 matching videos and 251,409 animal-in-frame rows. The default selection plays a PanAf500 clip. Select MammAlps and use its play button to load the selected original recording from Zenodo. The first eight rows show the original frame and animal numbers. The link opens the JSON or the archive. |
| Read the box **What the data shows**, then click *List them*. | The list switches to *First tag only* and shows the 58 videos tagged tool use without feeding, 12 per page. *Download the full list (CSV)* saves all 58. Three of them have a frame-by-frame copy in PanAf500. |
| Choose PanAf500 with all animals and any action, then pick the video Jje56HoTu7. | The clip plays from the Bristol deposit. The detail names its byte-identical PanAf20K copy acp0005a9x (test split) and that copy's tags, which include tool use but not feeding. |
| Choose PanAf500, gorilla, walking. Then open the animal menu. | The search shows a GBIF match at genus level (Gorilla). The animal and action menus list only what PanAf500 contains, so red deer is not offered. |
| Open **Where the data comes from**, then the database guide. Repeat a search at phone width. | Each source says what one record describes. In the guide, find the compound observation key and an SQL example. Controls work without sideways scrolling at 390 px. |

For a direct source spot check, select the MammAlps video S1_C1_E4_V0016 with walking. Locate its JSON in the archive. At frame 0, track 1 has species red_deer, primary action walking, and higher-level activity foraging. Compare with the first row of the table. For a second check, use [the source CSVs](https://data.bris.ac.uk/datasets/1h73erszj3ckn2qjwm4sqmr2wt/PanAf20K/annotations/) and the independent [DuckDB/Python checker](tools/check_original.py).

## Official scoring and where to check each item

The [Canvas assignment and rubric](https://canvas.its.virginia.edu/courses/181203/assignments/946957) determine the grade. The rows below identify evidence and remaining human judgments. They do not predict the grade.

| Component | Points | Evidence or remaining author work |
|---|---:|---|
| Dashboard deployment | 16 | Anonymous Render URL above, direct GitHub deployment, health check, [public browser run](audit/browser-render.json). Recheck after an idle period on the submission day. |
| Dashboard interaction | 12 | Two tag menus, the doubtful-label box, a clickable heatmap that sets both menus, result pages, dataset/animal/action filters and video detail. Try both the successful and empty searches above. |
| Dashboard visual design | 16 | Three-step instructions at the top, plain-language tab names and labels, Yes/No instead of True/False, readable boxes, the instructor's Bootstrap theme and table component, numeric text beside every chart, small-screen browser check. A first-time visitor should try the tasks without being told about the controls. |
| Dashboard analysis | 16 | Co-tag proportions with explicit denominators, the ratio with and without the first tag, a heatmap of that ratio for every pair, and a doubtful-label sensitivity check. Separate frame-level action/activity comparison. Original records are reachable. None of this estimates prevalence in the wild. |
| Report template completeness | 16 | Author to complete all sections of the original Data in Brief template in their own words, then check the exported PDF. |
| Report value and related work | 16 | Author to name the intended users, an actual reuse task, what the original archives already provide, and what the integrated view adds. Cite the original publications and deposits. |
| Report description, methods and limitations | 22 | Author to describe selection, source-specific row units, transformations, keys, validation and limitations well enough for a reader to reproduce the release. [Source inventory and figure](https://y-yiqing.github.io/ds6600-wildlife-atlas/release.html). |
| Report front and back matter | 6 | Author to verify title, authors and affiliations, abstract, keywords, ethics, CRediT, funding, competing interests and references against the template. |
| Database design | 8 | Seven related data tables, plus a standalone technical manifest. Compare the keys of videos, observations and video_labels in the [schema](src/model.py). |
| Database dictionary | 12 | [Every field](https://y-yiqing.github.io/ds6600-wildlife-atlas/) has a type, nullability, key status and meaning. [Audit code](tools/release_evidence.py) checks the release against the live database. |
| ER diagram | 6 | [Diagram](https://y-yiqing.github.io/ds6600-wildlife-atlas/schema.svg), [DBML](docs/wildlife.dbml), cardinalities for every relationship, plus a separate manifest. |
| Ease of database use | 4 | A visitor can navigate by table, see what one row represents and reproduce a labelled video lookup using the example SQL. |
| Repo organization and clarity | 12 | [README](README.md), original vs. processed storage, labelled sample, source selection manifests, [instructor code mapping](TEACHING_CODE.md) and a separate AI disclosure. |
| Runnable repository | 10 | Original Dockerfile, pinned Python packages, placeholder-only environment example, a seeded Compose sample, a [full public CI rebuild](https://github.com/Y-Yiqing/ds6600-wildlife-atlas/actions/workflows/pipeline.yml). |
| Offline validation | 8 | 34 [tests](tests) on the committed, [documented sample](data/sample/README.md), with no network. Deliberate failures include a duplicate frame, an orphaned taxonomy key, a malformed flag, a GBIF name or rank change and a video match that is not one-to-one. The dashboard SQL is run through DuckDB and compared with counts from the files. `python tools/check_planted_bugs.py` plants six known bugs one at a time; each one makes pytest fail. |

## Reproduce the checks

Use Python 3.12 or Docker. No credentials are needed for the sample. From the repository root:

~~~sh
docker compose up -d --build
docker compose ps
docker compose run --rm --no-deps app pytest -q
docker compose run --rm --no-deps app python tools/check_original.py data/sample/panaf20k_test.csv
~~~

The sample website is at http://127.0.0.1:8068. The sample frame query gives 2 videos and 483 walking records. To enforce no network in the tests, use the built app image:

~~~sh
docker run --rm --network none "$(docker compose images -q app | head -1)" pytest -q
~~~

For a full independent rebuild, run the manual **rebuild pipeline** workflow on GitHub. It uses a fresh PostgreSQL service and the public sources. It never needs the production writer. [Reload test](tools/check_reload.py) checks an unchanged run, a corrected tag and rollback after a failed insert. [Selection check](tools/check_selections.py) compares the dashboard's SQL against native CSV/JSON for all label pairs, result pages and frame filter tuples.

To repeat the public browser test, install Playwright and Chromium in a local Python environment, then run:

~~~sh
python -m pip install playwright
python -m playwright install chromium
python tools/check_browser.py https://ds6600-wildlife-atlas.onrender.com
~~~

The [filter matrix](audit/filter-matrix.json) checked 1,620 whole-video selections (every tag pair, with and without the doubtful videos, and each official split), all 17,322 result pages and 576 frame selections, including 405 empty results. These counts come from a full disposable PostgreSQL database using exactly the SQL imported by Dash. The public browser run separately exercises representative paths.

The [release audit](audit/release.json) contains a full-table comparison and five warm SQL timings measured from the original workstation. Timings depend on location, network and database state. The [local reload result](audit/reload.json) and [scope of AI assistance](AI_USE.md) are separate. Keep the private, student-authored report outside this engineering review.
