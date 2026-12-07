"""Parameterized versions of the instructor's pd.read_sql_query callbacks."""
from functools import lru_cache
import pandas as pd
from sqlalchemy import text
from .load import engine_for


@lru_cache(maxsize=1)
def reader():
    return engine_for(readonly=True)


def read(sql, **params):
    return pd.read_sql_query(text(sql), con=reader(), params=params)


def release():
    """Digest of the inputs behind the current load; it changes only when the pipeline reloads."""
    return read("SELECT input_sha256 FROM release_manifest WHERE release_key='atlas-v1'").input_sha256.iloc[0]


def inventory():
    return read(
        "SELECT source_id,grain,count(*) AS videos FROM videos GROUP BY source_id,grain ORDER BY source_id"
    )


def frame_index(src="all", animal="all", action="walking"):
    # Count per video and animal first, then attach names, so a million-row table joins only a few rows.
    return read(
        """WITH g AS (SELECT source_id,video_id,animal_label,count(*) AS n,min(frame_id) AS f FROM observations
        WHERE (:s='all' OR source_id=:s) AND (:a='all' OR animal_label=:a) AND (:b='all' OR action=:b)
        GROUP BY source_id,video_id,animal_label)
      SELECT g.source_id,g.video_id,CAST(sum(g.n) AS bigint) AS annotations,min(g.f) AS first_frame,
      string_agg(DISTINCT t.scientific_name, ', ' ORDER BY t.scientific_name) AS taxa
      FROM g JOIN taxon_map m USING(source_id,animal_label) JOIN taxa t USING(taxon_key)
      GROUP BY g.source_id,g.video_id ORDER BY g.source_id,g.video_id""",
        s=src,
        a=animal,
        b=action,
    )


def records(src, vid, animal, action):
    return read(
        """SELECT frame_id,animal_id,animal_label,action,activity,action2,bbox FROM observations
        WHERE source_id=:s AND video_id=:v AND (:a='all' OR animal_label=:a) AND (:b='all' OR action=:b)
        ORDER BY frame_id,animal_id LIMIT 8""",
        s=src,
        v=vid,
        a=animal,
        b=action,
    )


def taxa_for(src, vid, animal, action):
    return read(
        """SELECT DISTINCT t.scientific_name,t.matched_rank FROM observations o
        JOIN taxon_map m USING(source_id,animal_label) JOIN taxa t USING(taxon_key)
        WHERE o.source_id=:s AND o.video_id=:v AND (:a='all' OR o.animal_label=:a) AND (:b='all' OR o.action=:b)
        ORDER BY t.scientific_name""",
        s=src,
        v=vid,
        a=animal,
        b=action,
    )


def contexts(action):
    return read(
        """SELECT activity,count(*) AS observations,count(DISTINCT video_id) AS videos FROM observations
        WHERE source_id='mammalps' AND (:a='all' OR action=:a) GROUP BY activity ORDER BY observations DESC""",
        a=action,
    )


def menu_options(src="all"):
    """Animals and actions that exist in the chosen frame dataset, so no menu offers an empty choice."""
    return read(
        """SELECT DISTINCT animal_label,action FROM observations WHERE (:s='all' OR source_id=:s)
        ORDER BY animal_label,action""",
        s=src,
    )


def video_url(src, vid):
    return read("SELECT source_url FROM videos WHERE source_id=:s AND video_id=:v", s=src, v=vid).iloc[0, 0]


def splits():
    return read("SELECT DISTINCT split FROM videos WHERE source_id='panaf20k' ORDER BY split").split


def clip_summary(first, second, exclude, split="all"):
    return read(
        """WITH clips AS (SELECT v.video_id,v.quality_flag,
        EXISTS(SELECT 1 FROM video_labels x WHERE x.source_id=v.source_id AND x.video_id=v.video_id AND x.label=:a) AS a,
        EXISTS(SELECT 1 FROM video_labels x WHERE x.source_id=v.source_id AND x.video_id=v.video_id AND x.label=:b) AS b
        FROM videos v WHERE v.source_id='panaf20k' AND (NOT :exclude OR NOT v.quality_flag)
        AND (:sp='all' OR v.split=:sp))
        SELECT count(*) AS total,count(*) FILTER(WHERE a) AS first_n,count(*) FILTER(WHERE b) AS second_n,
          count(*) FILTER(WHERE a AND b) AS both,count(*) FILTER(WHERE NOT a AND b) AS b_without_a FROM clips""",
        a=first,
        b=second,
        exclude=exclude,
        sp=split,
    ).iloc[0]


def clip_ids(first, second, exclude, page=0, split="all", mode="both"):
    """Videos tagged with the first behavior that also have (mode both) or lack (mode first_only)
    the second. page=None returns the whole list, for the CSV download."""
    return read(
        """SELECT v.video_id,v.split,v.quality_flag,m.frame_video_id FROM videos v
        LEFT JOIN video_matches m ON m.clip_source_id=v.source_id AND m.clip_video_id=v.video_id
        WHERE v.source_id='panaf20k'
        AND EXISTS(SELECT 1 FROM video_labels x WHERE x.source_id=v.source_id AND x.video_id=v.video_id AND x.label=:a)
        AND EXISTS(SELECT 1 FROM video_labels x WHERE x.source_id=v.source_id AND x.video_id=v.video_id AND x.label=:b)
            = (:m='both')
        AND (NOT :ex OR NOT v.quality_flag) AND (:sp='all' OR v.split=:sp)
        ORDER BY v.video_id LIMIT :lim OFFSET :n""",
        a=first,
        b=second,
        ex=exclude,
        sp=split,
        m=mode,
        lim=12 if page is not None else 1_000_000,
        n=12 * max(0, int(page or 0)),
    )


def twin(src, vid):
    """The PanAf20K copy of a PanAf500 video, with its split and whole-video tags."""
    return read(
        """SELECT m.clip_video_id,v.split,string_agg(l.label, ', ' ORDER BY l.label) AS tags FROM video_matches m
        JOIN videos v ON v.source_id=m.clip_source_id AND v.video_id=m.clip_video_id
        LEFT JOIN video_labels l ON l.source_id=m.clip_source_id AND l.video_id=m.clip_video_id
        WHERE m.frame_source_id=:s AND m.frame_video_id=:v GROUP BY m.clip_video_id,v.split""",
        s=src,
        v=vid,
    )


def match_count():
    return int(read("SELECT count(*) AS n FROM video_matches").n.iloc[0])


def split_overlap(frame_split="train", clip_split="test"):
    """Linked videos that one collection puts in frame_split and the other in clip_split."""
    return int(
        read(
            """SELECT count(*) AS n FROM video_matches m
            JOIN videos f ON f.source_id=m.frame_source_id AND f.video_id=m.frame_video_id
            JOIN videos c ON c.source_id=m.clip_source_id AND c.video_id=m.clip_video_id
            WHERE f.split=:f AND c.split=:c""",
            f=frame_split,
            c=clip_split,
        ).n.iloc[0]
    )


def pair_counts(exclude, split="all"):
    """Cross-tabulate every pair of whole-video tags; the diagonal holds each tag's own count."""
    return read(
        """WITH clips AS (SELECT video_id FROM videos WHERE source_id='panaf20k' AND (NOT :ex OR NOT quality_flag)
        AND (:sp='all' OR split=:sp)),
        tags AS (SELECT l.video_id,l.label FROM video_labels l JOIN clips c USING(video_id) WHERE l.source_id='panaf20k')
        SELECT a.label AS first_tag,b.label AS second_tag,count(*) AS n_both,(SELECT count(*) FROM clips) AS total
        FROM tags a JOIN tags b USING(video_id) GROUP BY a.label,b.label ORDER BY a.label,b.label""",
        ex=exclude,
        sp=split,
    )
