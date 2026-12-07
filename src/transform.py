"""Adapted from the official Pandas wrangling lessons and the Lab 4 Part B crosswalk."""
from ast import literal_eval
from pathlib import Path
import hashlib
import json
import pandas as pd
from .extract import RAW, MAM, PAN, CSV_DIR, SPLITS, NAMES, gbif_url
from .model import TABLES

TAGS = "camera_reaction tool_use object_carrying bipedal feeding chimcarrying vocalisation climbing aggression travel sex piloerection social_interaction grooming display cross_species_interaction resting no_behaviour".split()


def digest(raw):
    h = hashlib.sha256()
    for f in sorted(raw.rglob("*")):
        if f.is_file() and f.suffix in {".csv", ".json"}:
            h.update(
                f.relative_to(raw).as_posix().encode()
                + b"\x00"
                + hashlib.sha256(f.read_bytes()).digest()
            )
    return h.hexdigest()


def transform(raw=RAW):
    videos = []
    obs = []
    maps = []
    taxa = {}
    for src in ["mammalps", "panaf500"]:
        mam = src == "mammalps"
        for path in sorted((raw / src).rglob("*.json"), key=lambda f: f.name):
            d = json.loads(path.read_text())
            info = d.get("info", {})
            vid = info["file_id"] if mam else d["video"]
            if vid != path.stem:
                raise ValueError(f"Video filename mismatch: {path}")
            # PanAf500 files sit in the official split folder. A file directly under panaf500/
            # comes from the test folder, the layout of the committed sample.
            split = None if mam else (path.parent.name if path.parent.name != "panaf500" else "test")
            videos.append(
                [
                    src,
                    vid,
                    "frame",
                    info.get("num_frames"),
                    info.get("fps"),
                    info.get("duration_s"),
                    MAM if mam else PAN + split + "/" + path.name,
                    False,
                    split,
                ]
            )
            for frame in d["frames" if mam else "annotations"]:
                for det in frame["detections"]:
                    a = det["attributes"] if mam else det
                    if len(det["bbox"]) != 4:
                        raise ValueError("Invalid bbox")
                    obs.append(
                        [
                            src,
                            vid,
                            int(frame["frame_id"]),
                            int(det["track_id" if mam else "ape_id"]),
                            a["species"],
                            a["action" if mam else "behaviour"],
                            a.get("activity"),
                            a.get("action2"),
                            json.dumps(det["bbox"], separators=(",", ":")),
                        ]
                    )
    for src, animal in sorted({(r[0], r[4]) for r in obs}):
        name = NAMES[animal]
        d = json.loads((raw / "gbif" / (animal + ".json")).read_text())
        u = d["usage"]
        if (
            d["diagnostics"]["matchType"] != "EXACT"
            or u["canonicalName"] != name
            or u["rank"] != ("SPECIES" if " " in name else "GENUS")
        ):
            raise ValueError(f"Review GBIF match: {animal}")
        k = int(u["key"])
        taxa[k] = [k, name, u["rank"]]
        maps.append([src, animal, k, name, gbif_url(name)])
    # Week 8 reshape: read strings explicitly, verify redundant vector, then wide -> long.
    # One CSV per official split; the committed sample has only the test split.
    parts = []
    for split in SPLITS:
        f = raw / f"panaf20k_{split}.csv"
        if f.exists():
            parts.append(pd.read_csv(f, dtype=str, keep_default_na=False).assign(split=split))
    if not parts:
        raise ValueError("No PanAf20K label CSV found")
    df = pd.concat(parts, ignore_index=True)
    split_of = df.pop("split")
    if (
        df.columns.tolist() != ["video", *TAGS, "label"]
        or not df.video.is_unique
        or df.video.eq("").any()
    ):
        raise ValueError("Unexpected PanAf20K schema or video key")
    flags = df[TAGS]
    if not flags.isin(["True", "False"]).all().all():
        raise ValueError("Unexpected flag literal")
    yes = flags.eq("True")
    if yes.astype(int).values.tolist() != df.label.map(literal_eval).tolist():
        raise ValueError("Original label vector disagrees")
    suspect = yes.no_behaviour & yes.drop(columns="no_behaviour").any(axis=1)
    for vid, flag, split in zip(df.video, suspect, split_of):
        videos.append(["panaf20k", vid, "video", None, None, None, CSV_DIR + split + ".csv", bool(flag)] + [split])
    long = yes.assign(video_id=df.video).melt(id_vars="video_id", var_name="label")
    positives = long.loc[long.value, ["video_id", "label"]].copy()
    positives.insert(0, "source_id", "panaf20k")
    # PanAf500 and PanAf20K name the same MP4 files differently. tools/match_panaf_videos.py found
    # the byte-identical pairs. PanAf20K stores a few files twice, once without tags, so keep a pair
    # only when PanAf20K publishes tags for its video; the primary key then proves it is one-to-one.
    matches = []
    tagged = set(df.video)
    f = raw / "panaf-video-matches.csv"
    if f.exists():
        m = pd.read_csv(f, dtype=str, keep_default_na=False)
        if m.columns.tolist() != ["panaf500_video", "panaf20k_video", "mp4_bytes", "sha256"]:
            raise ValueError("Unexpected video match schema")
        if m.panaf20k_video.duplicated().any() or not m.sha256.str.fullmatch(r"[0-9a-f]{64}").all():
            raise ValueError("Video matches must be one-to-one SHA-256 pairs")
        frame_videos = {v[1] for v in videos if v[0] == "panaf500"}
        for r in m.itertuples():
            if r.panaf20k_video in tagged and r.panaf500_video in frame_videos:
                matches.append(["panaf500", r.panaf500_video, "panaf20k", r.panaf20k_video, int(r.mp4_bytes), r.sha256])
    rows = [
        videos,
        list(taxa.values()),
        maps,
        obs,
        [["panaf20k", t, t.replace("_", " ")] for t in TAGS],
        positives.values.tolist(),
        matches,
    ]
    tables = {
        n: pd.DataFrame(r, columns=[c for c, _, _ in TABLES[n].fields])
        for n, r in zip(TABLES, rows)
    }
    for n, df in tables.items():
        if df.duplicated(list(TABLES[n].pk)).any():
            raise ValueError("Duplicate primary key in " + n)
        for local, parent, remote in TABLES[n].refs:
            audit = pd.merge(
                df[list(local)],
                tables[parent][list(remote)],
                left_on=list(local),
                right_on=list(remote),
                how="left",
                validate="many_to_one",
                indicator=True,
            )
            if not audit._merge.eq("both").all():
                raise ValueError("Unmatched identity in " + n)
    return tables
