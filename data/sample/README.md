# Sample data

A small slice of the real source files, committed so the checks in `tests/` and the Docker demo run without credentials or a network connection. Both dataset licenses (CC BY-NC 4.0 for MammAlps, the Non-Commercial Government Licence for PanAf) allow noncommercial redistribution with credit, so these are original files, not synthetic rows. Credits are in [docs/sources.html](../../docs/sources.html).

## What's in here

| File | Rows | How it was selected |
|---|---:|---|
| `mammalps/S1_C1_E4_V0016.json` | 615 frames, 990 animal-in-frame records | The complete official file used as the classroom example. Two red deer appear in the same frame, five different actions occur, and 433 records are *walking*. |
| `panaf500/1nMkeYyJVn.json` | 360 frames, 360 animal-in-frame records | The complete official file. One gorilla per frame. Frame numbers start at 1 and the file gives no frame rate, activity or secondary action, so those fields are legitimately null. 50 records are *walking*. |
| `panaf20k_test.csv` | 16 of the 3,143 test videos, 39 `True` flags | The first 10 rows of the official test CSV, the first 4 rows tagged both *tool use* and *feeding*, and the first 2 rows tagged *no behaviour* together with another behavior, without duplicates. The header and all 18 flag columns are unchanged. |
| `panaf-video-matches.csv` | 1 of the 507 identical pairs | The row for the PanAf500 file above, copied from `tools/panaf-video-matches.csv`. Its PanAf20K copy, acp000byjf, has no tags, so the pipeline must drop it. |
| `gbif/*.json` (7 files) | 1 reply each | The frozen GBIF match reply for every animal label in the full release. The sample itself uses two: red deer (resolved to species) and gorilla (resolved only to genus). |

After `src/transform.py` the sample gives 18 videos, 2 taxa, 2 taxon-map rows, 1,350 observations, 18 behavior labels, 39 video labels and no video matches.

## Awkward cases the tests rely on

- **One-to-many.** One video carries several whole-video tags, and one frame holds two animals with different track numbers.
- **Low-confidence match.** *Gorilla* resolves only to genus, and a test checks that it is never stored as a species.
- **Legitimate nulls.** PanAf500 has no frame rate, activity or secondary action. PanAf20K videos have no frame counts.
- **Boundary values.** MammAlps frames start at 0 and must stay below the video's frame count. PanAf500 frames start at 1.
- **Untagged twin.** The PanAf500 file is byte-identical to a PanAf20K video without tags, so no link is stored.
- **Doubtful labels.** Two videos are tagged *no behaviour* together with another behavior and must be kept and flagged.
- **Known records.** Frame 0 of the MammAlps file and frame 1 of the PanAf500 file were copied by hand from the JSON into `tests/test_transforms.py`.
