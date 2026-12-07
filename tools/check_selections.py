"""Compare every selectable filter tuple with source annotations using local PostgreSQL.

Requires a freshly full-loaded localhost TEST_DATABASE_URL. Never writes to it.
"""
import os
import sys
import json
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy.engine import make_url
from src import queries as q
from src.extract import RAW
from src.transform import TAGS
import csv


def main():
    url = make_url(os.environ["TEST_DATABASE_URL"])
    if url.host not in {"localhost", "127.0.0.1", "::1"} or url.database != "wildlife_atlas_ds6600":
        raise SystemExit("Use the full local test database only")
    os.environ["NEON_DATABASE_URL_POOLED"] = url.render_as_string(hide_password=False)
    rows = []
    for split in ("train", "val", "test"):
        with (RAW / f"panaf20k_{split}.csv").open() as f:
            rows += [dict(r, split=split) for r in csv.DictReader(f)]
    frames = Counter()
    for src in ("mammalps", "panaf500"):
        mam = src == "mammalps"
        for file in sorted((RAW / src).rglob("*.json")):
            obj = json.loads(file.read_text())
            for frame in obj["frames" if mam else "annotations"]:
                for det in frame["detections"]:
                    one = det["attributes"] if mam else det
                    frames[
                        (src, one["species"], one["action" if mam else "behaviour"], file.stem)
                    ] += 1
    assert len(q.inventory()) == 3
    clip = 0
    pages = 0
    for ex, sp in [(False, "all"), (True, "all"), (False, "train"), (False, "val"), (False, "test")]:
        allowed = {
            r["video"]
            for r in rows
            if (sp == "all" or r["split"] == sp)
            and not (
                ex
                and r["no_behaviour"] == "True"
                and any(r[t] == "True" for t in TAGS if t != "no_behaviour")
            )
        }
        subsets = {t: {r["video"] for r in rows if r[t] == "True"} & allowed for t in TAGS}
        for a in TAGS:
            for b in TAGS:
                actual = q.clip_summary(a, b, ex, sp)
                A, B = subsets[a], subsets[b]
                both = sorted(A & B)
                assert (
                    actual.total,
                    actual.first_n,
                    actual.second_n,
                    actual.both,
                    actual.b_without_a,
                ) == (len(allowed), len(A), len(B), len(both), len(B - A))
                for page in range(max(1, (len(both) + 11) // 12) if sp == "all" else 1):
                    ids = q.clip_ids(a, b, ex, page, sp)
                    assert ids.video_id.tolist() == both[page * 12 : page * 12 + 12]
                    pages += 1
                clip += 1
    all_animals = sorted({k[1] for k in frames})
    all_actions = sorted({k[2] for k in frames})
    frame_queries = 0
    empty = 0
    for s in ["all", "mammalps", "panaf500"]:
        for a in ["all", *all_animals]:
            for b in ["all", *all_actions]:
                expected = Counter()
                for (source, animal, action, vid), count in frames.items():
                    if (
                        (s == "all" or s == source)
                        and (a == "all" or a == animal)
                        and (b == "all" or b == action)
                    ):
                        expected[(source, vid)] += count
                res = q.frame_index(s, a, b)
                assert {(r.source_id, r.video_id): r.annotations for r in res.itertuples()} == dict(
                    expected
                )
                frame_queries += 1
                empty += not bool(expected)
    print(
        json.dumps(
            dict(
                clip_filter_combinations=clip,
                results_pages_checked=pages,
                frame_filter_combinations=frame_queries,
                empty_frame_selections=empty,
                reference="independent native JSON / CSV vs. the same SQL used by the dashboard",
                target="disposable local PostgreSQL, full release",
            )
        )
    )


if __name__ == "__main__":
    main()
