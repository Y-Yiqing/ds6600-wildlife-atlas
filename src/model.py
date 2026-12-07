"""The SQL DDL, ER diagram and field dictionary share this design (Lab 6)."""
from collections import namedtuple

Table = namedtuple("Table", "grain fields pk refs")


def fields(s):
    return [tuple(row.split("|", 2)) for row in s.strip().splitlines()]


TABLES = {
    "videos": Table(
        "One source-qualified video in the included annotation release.",
        fields(
            """
source_id|text NOT NULL|Annotation collection. IDs are unique only within a collection.
video_id|text NOT NULL|Verbatim source video identifier.
grain|text NOT NULL|frame indicates time-localized animal annotations; video indicates clip-level labels.
num_frames|integer|Total video frames when given by the source. Null means unavailable.
fps|double precision|Source-reported frames per second. Null prevents conversion to seconds.
duration_s|double precision|Clip length in seconds when supplied.
source_url|text NOT NULL|Public source file or archive URL. For archives locate the member using the video ID.
quality_flag|boolean NOT NULL|True when no_behaviour and another whole-video label are both positive.
split|text|Official train, val, validation or test split named by the source. Null for MammAlps, which publishes none.
"""
        ),
        ("source_id", "video_id"),
        [],
    ),
    "taxa": Table(
        "One reviewed GBIF taxonomic identity.",
        fields(
            """
taxon_key|bigint NOT NULL|GBIF usage key returned by the species matcher.
scientific_name|text NOT NULL|Accepted canonical name returned for the query.
matched_rank|text NOT NULL|Taxonomic rank at which this project resolves the label.
"""
        ),
        ("taxon_key",),
        [],
    ),
    "taxon_map": Table(
        "One raw animal label per source.",
        fields(
            """
source_id|text NOT NULL|Collection that supplied this animal label.
animal_label|text NOT NULL|Original animal name in the annotation.
taxon_key|bigint NOT NULL|Reviewed GBIF identity. A genus-level ID does not identify a species.
query_name|text NOT NULL|Name deliberately submitted for resolution.
match_url|text NOT NULL|Reproducible request to the GBIF matching API.
"""
        ),
        ("source_id", "animal_label"),
        [(("taxon_key",), "taxa", ("taxon_key",))],
    ),
    "observations": Table(
        "One animal track in one annotated frame of one video.",
        fields(
            """
source_id|text NOT NULL|Frame-level annotation collection.
video_id|text NOT NULL|Source video containing this frame.
frame_id|integer NOT NULL|Frame index in original numbering. MammAlps starts at zero, PanAf500 samples start at one.
animal_id|integer NOT NULL|Track ID within the video; never a cross-video individual.
animal_label|text NOT NULL|Source animal label before taxonomic matching.
action|text NOT NULL|MammAlps primary action or PanAf500 behaviour, with original spelling.
activity|text|Higher-level activity in MammAlps. Null indicates the field is not supplied.
action2|text|Original secondary action in MammAlps. Literal none is a source value.
bbox|text NOT NULL|Original bounding box [x1,y1,x2,y2] in image pixels.
"""
        ),
        ("source_id", "video_id", "frame_id", "animal_id"),
        [
            (("source_id", "video_id"), "videos", ("source_id", "video_id")),
            (("source_id", "animal_label"), "taxon_map", ("source_id", "animal_label")),
        ],
    ),
    "behavior_labels": Table(
        "One native whole-video label in a source vocabulary.",
        fields(
            """
source_id|text NOT NULL|Collection owning this label vocabulary.
label|text NOT NULL|Original CSV flag name. no_behaviour is a status label.
display_name|text NOT NULL|Human-readable rendering of the original spelling.
"""
        ),
        ("source_id", "label"),
        [],
    ),
    "video_labels": Table(
        "One positive tag on one whole video. No frame or animal identity is implied.",
        fields(
            """
source_id|text NOT NULL|Collection with clip-level annotations.
video_id|text NOT NULL|Clip with this positive annotation.
label|text NOT NULL|Positive source label. Within this edition a missing pair means false only for one of the 18 supplied indicators on an included PanAf20K clip.
"""
        ),
        ("source_id", "video_id", "label"),
        [
            (("source_id", "video_id"), "videos", ("source_id", "video_id")),
            (("source_id", "label"), "behavior_labels", ("source_id", "label")),
        ],
    ),
    "video_matches": Table(
        "One PanAf500 frame-annotated video whose MP4 file is byte-identical to a tagged PanAf20K video.",
        fields(
            """
frame_source_id|text NOT NULL|Collection with the frame-by-frame annotation; always panaf500.
frame_video_id|text NOT NULL|PanAf500 video ID.
clip_source_id|text NOT NULL|Collection with the whole-video tags; always panaf20k.
clip_video_id|text NOT NULL|PanAf20K video ID of the same MP4 file under its other name.
mp4_bytes|bigint NOT NULL|File size listed by the deposit; equal sizes made the two files candidates.
sha256|text NOT NULL|SHA-256 of the MP4, identical for both files. Computed by tools/match_panaf_videos.py.
"""
        ),
        ("frame_source_id", "frame_video_id"),
        [
            (("frame_source_id", "frame_video_id"), "videos", ("source_id", "video_id")),
            (("clip_source_id", "clip_video_id"), "videos", ("source_id", "video_id")),
        ],
    ),
}


def table_sql(name, t):
    parts = [f"{c} {typ}" for c, typ, _ in t.fields] + ["PRIMARY KEY (" + ",".join(t.pk) + ")"]
    for local, parent, remote in t.refs:
        parts.append(
            "FOREIGN KEY ("
            + ",".join(local)
            + ") REFERENCES "
            + parent
            + " ("
            + ",".join(remote)
            + ")"
        )
    if name == "videos":
        parts += [
            "CHECK(grain IN ('frame','video'))",
            "CHECK(fps IS NULL OR fps>0)",
            "CHECK(num_frames IS NULL OR num_frames>0)",
        ]
    if name == "observations":
        parts += ["CHECK(frame_id>=0)"]
    if name == "video_matches":
        parts += ["UNIQUE (clip_source_id,clip_video_id)"]
    return "CREATE TABLE IF NOT EXISTS " + name + " (" + ",".join(parts) + ")"
