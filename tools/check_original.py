# /// script
# requires-python = ">=3.10"
# dependencies = ["duckdb==1.4.3"]
# ///
"""Read-only recount of the PanAf20K label CSVs. Run: uv run tools/check_original.py [path/to/split.csv ...]"""
import ast
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import duckdb


def check(path):
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        if not columns or columns[0] != "video" or columns[-1] != "label":
            raise ValueError("Unexpected PanAf20K CSV header")
        tags = columns[1:-1]
        assert len(tags) == len(set(tags)) == 18
        rows = list(reader)
    observed = Counter()
    flagged = []
    by_video = {}
    for row in rows:
        video = row["video"]
        assert video and video not in by_video, f"Duplicate or absent video ID: {video}"
        assert all(row[t] in {"True", "False"} for t in tags), video
        bits = [int(row[t] == "True") for t in tags]
        assert ast.literal_eval(row["label"]) == bits, video
        labels = {t for t, bit in zip(tags, bits) if bit}
        by_video[video] = labels
        observed["positive"] += len(labels)
        for t in ("tool_use", "feeding"):
            observed[t] += t in labels
        observed["both"] += {"tool_use", "feeding"} <= labels
        if "no_behaviour" in labels and len(labels) > 1:
            flagged.append(video)

    with duckdb.connect(":memory:") as db:
        db.read_csv(str(path), all_varchar=True).create_view("raw")
        sql_cols = ",".join('"' + t.replace('"', '""') + '"' for t in tags)
        db.execute(
            f"""
            CREATE TEMP VIEW positive_labels AS
            SELECT video, tag FROM (UNPIVOT raw ON {sql_cols} INTO NAME tag VALUE flag)
            WHERE CAST(flag AS BOOLEAN)
        """
        )
        results = db.execute(
            """
            SELECT (SELECT COUNT(*) FROM raw), (SELECT COUNT(DISTINCT video) FROM raw),
                   COUNT(*), COUNT(*) FILTER (WHERE tag='tool_use'),
                   COUNT(*) FILTER (WHERE tag='feeding') FROM positive_labels
        """
        ).fetchone()
        summary = db.execute(
            """
            WITH grouped AS (
                SELECT video, BOOL_OR(tag='tool_use') AS tool, BOOL_OR(tag='feeding') AS feed,
                       BOOL_OR(tag='no_behaviour') AND COUNT(*)>1 AS flag
                FROM positive_labels GROUP BY video
            )
            SELECT COUNT(*) FILTER (WHERE tool AND feed), COUNT(*) FILTER (WHERE flag),
                   COUNT(*) FILTER (WHERE tool AND feed AND NOT flag),
                   COUNT(*) FILTER (WHERE tool AND NOT flag)
            FROM grouped
        """
        ).fetchone()
    assert results == (
        len(rows),
        len(by_video),
        observed["positive"],
        observed["tool_use"],
        observed["feeding"],
    )
    assert summary[:2] == (observed["both"], len(flagged))
    return dict(
        split=path.stem.removeprefix("panaf20k_"),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        duckdb_version=duckdb.__version__,
        video_rows=results[0],
        distinct_video_ids=results[1],
        indicator_columns=len(tags),
        positive_video_label_pairs=results[2],
        tool_use_videos=results[3],
        feeding_videos=results[4],
        both_videos=summary[0],
        no_behaviour_and_other_videos=summary[1],
        both_excluding_flagged=summary[2],
        tool_use_excluding_flagged=summary[3],
        flag_example=flagged[:1],
    )


if __name__ == "__main__":
    raw = Path(__file__).resolve().parents[1] / "data" / "raw"
    paths = [Path(a) for a in sys.argv[1:]] or sorted(raw.glob("panaf20k_*.csv"))
    print(json.dumps([check(p) for p in paths], indent=2))
