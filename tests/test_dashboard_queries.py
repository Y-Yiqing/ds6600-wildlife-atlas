"""Run the dashboard's own SQL on the committed sample, with DuckDB standing in for PostgreSQL.

Expected numbers are counted straight from the sample files, so a wrong WHERE clause in
src/queries.py fails here without a database server or network.
"""
import csv
import json
import re
from collections import Counter
import duckdb
import pytest
from src import queries as q
from src.extract import SAMPLE
from src.transform import transform, TAGS


def csv_rows(exclude=False):
    with (SAMPLE / "panaf20k_test.csv").open() as f:
        rows = [{t for t in TAGS if r[t] == "True"} | {"@" + r["video"]} for r in csv.DictReader(f)]
    # Each row holds its positive tags plus "@" + its video ID.
    mixed = lambda r: "no_behaviour" in r and len(r - {"no_behaviour"}) > 1
    return [r for r in rows if not (exclude and mixed(r))]


def frame_counts(action):
    counts = Counter()
    for src, key, field in [("mammalps", "frames", "action"), ("panaf500", "annotations", "behaviour")]:
        for path in (SAMPLE / src).glob("*.json"):
            for frame in json.loads(path.read_text())[key]:
                for det in frame["detections"]:
                    a = det["attributes"] if src == "mammalps" else det
                    if a[field] == action:
                        counts[(src, path.stem)] += 1
    return counts


@pytest.fixture(scope="module")
def sample_db():
    con = duckdb.connect()
    for name, df in transform(SAMPLE).items():
        con.register("incoming", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM incoming")
        con.unregister("incoming")
    return con


@pytest.fixture
def dashboard(sample_db, monkeypatch):
    def read(sql, **params):
        # SQLAlchemy writes :name, DuckDB writes $name. The SQL text is otherwise unchanged.
        return sample_db.execute(re.sub(r":(\w+)", r"$\1", sql), params).df()

    monkeypatch.setattr(q, "read", read)
    return q


@pytest.mark.parametrize("exclude", [False, True])
def test_clip_summary_matches_csv_for_every_pair(dashboard, exclude):
    rows = csv_rows(exclude)
    for a in TAGS:
        for b in TAGS:
            m = dashboard.clip_summary(a, b, exclude)
            has_a = [r for r in rows if a in r]
            assert int(m.total) == len(rows)
            assert int(m.first_n) == len(has_a)
            assert int(m.both) == sum(b in r for r in has_a), (a, b)
            assert int(m.b_without_a) == sum(b in r and a not in r for r in rows), (a, b)


def test_headline_pair_on_sample(dashboard):
    m = dashboard.clip_summary("tool_use", "feeding", False)
    assert (int(m.total), int(m.first_n), int(m.both), int(m.b_without_a)) == (16, 4, 4, 2)
    ids = dashboard.clip_ids("tool_use", "feeding", False)
    assert ids.video_id.tolist() == ["acp000086l", "acp000086x", "acp00021en", "acp00021er"]


def test_pair_counts_match_csv(dashboard):
    rows = csv_rows()
    d = dashboard.pair_counts(False)
    got = {(r.first_tag, r.second_tag): int(r.n_both) for r in d.itertuples()}
    expected = Counter((a, b) for r in rows for a in r for b in r if not a.startswith("@") and not b.startswith("@"))
    assert got == dict(expected)
    assert set(d.total) == {len(rows)}


def test_frame_search_matches_json(dashboard):
    found = dashboard.frame_index("all", "all", "walking")
    got = {(r.source_id, r.video_id): int(r.annotations) for r in found.itertuples()}
    assert got == dict(frame_counts("walking"))
    first = dashboard.records("mammalps", "S1_C1_E4_V0016", "all", "walking").iloc[0]
    assert (first.frame_id, first.animal_id, first.activity) == (0, 1, "foraging")
    tax = dashboard.taxa_for("panaf500", "1nMkeYyJVn", "gorilla", "all")
    assert tax.values.tolist() == [["Gorilla", "GENUS"]]


def test_clip_callback_sentence(dashboard):
    from src import app

    count, contrast, *_ = app.clips("tool_use", "feeding", [])
    assert count == "4 of 4 videos tagged tool use are also tagged feeding (100.0%)."
    assert contrast.startswith("For comparison, 2 of 12 videos without tool use are tagged feeding")


@pytest.mark.parametrize("mode", ["both", "first_only"])
def test_video_list_matches_csv_for_every_pair(dashboard, mode):
    """The results table lists videos with both tags, or with the first tag and not the second."""
    rows = csv_rows()
    for a in TAGS:
        for b in TAGS:
            got = dashboard.clip_ids(a, b, False, None, "all", mode).video_id.tolist()
            want = sorted(
                v[1:]
                for r in rows
                if a in r and ((b in r) == (mode == "both"))
                for v in r
                if v.startswith("@")
            )
            assert got == want, (a, b, mode)


def test_clip_player_tracks_filtered_result(dashboard):
    from src import app

    _, options, selected = app.clips_page("tool_use", "feeding", [], 0)
    with (SAMPLE / "panaf20k_test.csv").open() as f:
        rows = list(csv.DictReader(f))
    expected_ids = sorted(row["video"] for row in rows if row["tool_use"] == row["feeding"] == "True")
    assert [option["value"] for option in options] == expected_ids
    figure, caption = app.watch(selected)
    source = next(row for row in rows if row["video"] == selected)
    expected_labels = sorted(app.nice(tag) for tag in TAGS if source[tag] == "True")
    assert caption.children[1] == ", ".join(expected_labels)
    assert figure.children[0].controls
    assert figure.children[0].src.endswith(f"/PanAf20K/videos/{selected}.mp4")
    assert figure.children[1].children[1].href == figure.children[0].src
    _, options, selected = app.clips_page("feeding", "feeding", [], 0, mode="first_only")
    assert options == [] and selected is None
    assert "No clips match" in app.watch(selected).children

def test_frame_view_selects_and_identifies_its_recording(dashboard):
    from pathlib import Path
    from src import app

    _, _, selected = app.frames("all", "all", "walking")
    assert selected == "panaf500|1nMkeYyJVn"
    _, _, selected = app.frames("mammalps", "all", "walking")
    assert selected == "mammalps|S1_C1_E4_V0016"
    source_id, vid = selected.split("|")
    figure = next(child for child in app.detail(selected, "all", "walking") if child._type == "Figure")
    assert figure.to_plotly_json()["props"]["data-recording"] == vid
    expected = {Path(name).stem for name in json.loads((SAMPLE.parents[1] / "tools/mammalps-members.json").read_text())}
    assert set(app.mammalps_media()) == expected
    assert app.frames(source_id, "gorilla", "walking")[2] is None
