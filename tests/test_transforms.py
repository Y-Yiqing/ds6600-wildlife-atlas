"""Known input/known output tests, using the official template's pytest structure."""
import csv, json, shutil
import pandas as pd
import pytest
from src.extract import SAMPLE
from src.transform import transform, digest, TAGS


@pytest.fixture
def copy_sample(tmp_path):
    return shutil.copytree(SAMPLE, tmp_path / "sample")


def test_changed_vector_rejected(copy_sample):
    p = copy_sample / "panaf20k_test.csv"
    df = pd.read_csv(p, dtype=str)
    df.loc[0, "feeding"] = "True" if df.loc[0, "feeding"] == "False" else "False"
    df.to_csv(p, index=False)
    with pytest.raises(ValueError, match="vector"):
        transform(copy_sample)


def test_invalid_string_rejected(copy_sample):
    p = copy_sample / "panaf20k_test.csv"
    df = pd.read_csv(p, dtype=str)
    df.loc[0, "tool_use"] = "yes"
    df.to_csv(p, index=False)
    with pytest.raises(ValueError, match="flag literal"):
        transform(copy_sample)


def test_duplicate_frame_rejected(copy_sample):
    p = next((copy_sample / "mammalps").glob("*.json"))
    d = json.loads(p.read_text())
    f = next(f for f in d["frames"] if f["detections"])
    f["detections"].append(f["detections"][0])
    p.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="Duplicate primary key"):
        transform(copy_sample)


def test_flagged_records_kept():
    t = transform(SAMPLE)
    v = t["videos"]
    assert v.quality_flag.sum() == 2
    assert set(v[v.quality_flag].video_id) <= set(t["video_labels"].video_id)


def test_raw_digest_changes_on_revision(copy_sample):
    base = digest(copy_sample)
    p = copy_sample / "panaf20k_test.csv"
    p.write_bytes(p.read_bytes() + b"\n")
    assert digest(copy_sample) != base


def test_gbif_mismatch_stops_load(copy_sample):
    p = copy_sample / "gbif/gorilla.json"
    d = json.loads(p.read_text())
    d["usage"]["canonicalName"] = "Gorilla gorilla"
    p.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="Review GBIF"):
        transform(copy_sample)


def test_gbif_rank_change_stops_load(copy_sample):
    # A genus answer that comes back as a species must be reviewed, even when the name still matches.
    p = copy_sample / "gbif/gorilla.json"
    d = json.loads(p.read_text())
    d["usage"]["rank"] = "SPECIES"
    p.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="Review GBIF"):
        transform(copy_sample)


def test_only_true_flags_become_labels():
    # Count the True cells straight from the CSV text, without any pipeline code.
    with (SAMPLE / "panaf20k_test.csv").open() as f:
        rows = list(csv.DictReader(f))
    expected = {(r["video"], t) for r in rows for t in TAGS if r[t] == "True"}
    labels = transform(SAMPLE)["video_labels"]
    assert len(expected) == 39
    assert set(labels[["video_id", "label"]].itertuples(index=False, name=None)) == expected
    both = labels.groupby("video_id").label.apply(set).map({"tool_use", "feeding"}.issubset)
    assert both.sum() == 4


@pytest.mark.parametrize(
    "video, frame, animal, expected",
    [
        # Copied by hand from frame 0 of MammAlps S1_C1_E4_V0016.json.
        ("S1_C1_E4_V0016", 0, 1, ["red_deer", "walking", "foraging", "none", "[0,346,400,1078]"]),
        # Copied by hand from frame 1 of PanAf500 1nMkeYyJVn.json.
        ("1nMkeYyJVn", 1, 0, ["gorilla", "standing", None, None, "[230.1,245.13,426.31,403.34]"]),
    ],
)
def test_known_frame_records(video, frame, animal, expected):
    o = transform(SAMPLE)["observations"]
    row = o[(o.video_id == video) & (o.frame_id == frame) & (o.animal_id == animal)]
    assert len(row) == 1
    got = row.iloc[0][["animal_label", "action", "activity", "action2", "bbox"]].tolist()
    assert [None if pd.isna(x) else x for x in got] == expected


def write_matches(folder, rows):
    with open(folder / "panaf-video-matches.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["panaf500_video", "panaf20k_video", "mp4_bytes", "sha256"])
        w.writerows(rows)


def test_sample_twin_without_tags_dropped():
    assert transform(SAMPLE)["video_matches"].empty


def test_video_match_needs_tagged_clip(copy_sample):
    """A byte-identical pair is linked only when PanAf20K publishes tags for its copy."""
    tagged = pd.read_csv(copy_sample / "panaf20k_test.csv", dtype=str).video[0]
    write_matches(copy_sample, [["1nMkeYyJVn", "acp000byjf", 5, "a" * 64], ["1nMkeYyJVn", tagged, 5, "b" * 64]])
    m = transform(copy_sample)["video_matches"]
    assert m[["frame_video_id", "clip_video_id"]].values.tolist() == [["1nMkeYyJVn", tagged]]


@pytest.mark.parametrize("bad", ["duplicate", "sha"])
def test_video_match_must_be_one_to_one(copy_sample, bad):
    tagged = pd.read_csv(copy_sample / "panaf20k_test.csv", dtype=str).video[0]
    rows = [["1nMkeYyJVn", tagged, 5, "a" * 64]]
    rows += [["Other00000", tagged, 5, "b" * 64]] if bad == "duplicate" else []
    rows[0][3] = rows[0][3] if bad == "duplicate" else "not-a-hash"
    write_matches(copy_sample, rows)
    with pytest.raises(ValueError, match="one-to-one"):
        transform(copy_sample)
