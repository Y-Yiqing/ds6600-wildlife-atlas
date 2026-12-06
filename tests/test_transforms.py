"""Known input/known output tests, using the official template's pytest structure."""
import json, shutil
import pandas as pd
import pytest
from src.extract import SAMPLE
from src.transform import transform, digest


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
