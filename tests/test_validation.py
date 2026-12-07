"""Project-template's sample fixture and four validation families, adapted to wildlife."""
import pandas as pd
import pytest
from pandera.pandas import Column, Check, DataFrameSchema
from pandera.errors import SchemaError
from src.extract import SAMPLE
from src.transform import transform, TAGS
from src.model import TABLES


@pytest.fixture(scope="module")
def tables():
    return transform(SAMPLE)


frame_schema = DataFrameSchema(
    {
        "source_id": Column(str, Check.isin(["mammalps", "panaf500"])),
        "frame_id": Column(int, Check.ge(0)),
        "animal_id": Column(int, Check.ge(0)),
        "animal_label": Column(str),
        "action": Column(str),
        "video_id": Column(str),
        "activity": Column(str, nullable=True),
        "action2": Column(str, nullable=True),
        "bbox": Column(str, Check.str_matches(r"^\[[^,]+,[^,]+,[^,]+,[^,]+\]$")),
    },
    strict=True,  # template CHECK 1: an unexpected or missing column fails
    coerce=True,
)


def test_schema_types_ranges(tables):
    frame_schema.validate(tables["observations"])


def test_check_rejects_bad_frame(tables):
    df = tables["observations"].copy()
    df.loc[0, "frame_id"] = -1
    with pytest.raises(SchemaError):
        frame_schema.validate(df)


def foreign_keys(tables):
    for n, meta in TABLES.items():
        for cols, parent, refs in meta.refs:
            assert set(tables[n][list(cols)].itertuples(index=False, name=None)) <= set(
                tables[parent][list(refs)].itertuples(index=False, name=None)
            )


def test_referential_integrity(tables):
    foreign_keys(tables)


def test_missing_parent_is_detected(tables):
    changed = tables.copy()
    changed["taxa"] = tables["taxa"].iloc[0:0]
    with pytest.raises(AssertionError):
        foreign_keys(changed)


def test_known_behavior_values(tables):
    assert set(tables["behavior_labels"].label) == set(TAGS)
    assert set(tables["video_labels"].label) <= set(TAGS)


def test_unique_natural_keys(tables):
    for n, t in TABLES.items():
        assert not tables[n].duplicated(list(t.pk)).any()


def test_known_frame_ranges(tables):
    d = tables["observations"].merge(
        tables["videos"], on=["source_id", "video_id"], validate="many_to_one"
    )
    m = d[d.source_id == "mammalps"]
    assert (m.frame_id < m.num_frames).all()
    p = d[d.source_id == "panaf500"]
    assert (p.frame_id >= 1).all() and p.fps.isna().all()


def test_genus_is_not_a_species(tables):
    taxa = tables["taxa"].set_index("scientific_name")
    assert taxa.loc["Gorilla", "matched_rank"] == "GENUS"


def test_two_animals_same_frame_survive(tables):
    m = tables["observations"]
    m = m[m.source_id == "mammalps"]
    assert m.groupby(["video_id", "frame_id"]).animal_id.nunique().max() == 2


def test_expected_sample_query(tables):
    o = tables["observations"]
    actual = o[o.action == "walking"].groupby("source_id").size().to_dict()
    assert actual == {"mammalps": 433, "panaf500": 50}
