"""Compare the release tables and website queries with the original annotation files."""
import sys, json, time, hashlib, statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.extract import RAW, ROOT
from src.transform import transform, digest
from src.model import TABLES
from src import queries as q
from src.load import engine_for
from tools.check_original import check
import pandas as pd
from sqlalchemy import inspect, text
from html import escape
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def run():
    t = transform()
    raw = q.clip_summary
    per_split = [check(f) for f in sorted(RAW.glob("panaf20k_*.csv"))]
    check_csv = {
        k: sum(c[k] for c in per_split)
        for k in ("both_videos", "tool_use_videos", "both_excluding_flagged", "tool_use_excluding_flagged")
    }
    inspected = inspect(q.reader())
    counts = {}
    for n, meta in TABLES.items():
        df = t[n]
        published = q.read("SELECT * FROM " + n)
        columns = inspected.get_columns(n)
        assert [i["name"] for i in columns] == list(df)
        for col, (name, declared, _) in zip(columns, meta.fields):
            assert (
                str(col["type"].compile(dialect=q.reader().dialect)).lower()
                == declared.removesuffix(" NOT NULL").lower()
            )
            assert col["nullable"] == ("NOT NULL" not in declared)
        assert inspected.get_pk_constraint(n)["constrained_columns"] == list(meta.pk)
        actual = {
            (tuple(k["constrained_columns"]), k["referred_table"], tuple(k["referred_columns"]))
            for k in inspected.get_foreign_keys(n)
        }
        assert actual == set(meta.refs)
        for col in ("num_frames", "fps", "duration_s"):
            if col in df:
                df[col] = pd.to_numeric(df[col])
                published[col] = pd.to_numeric(published[col])
        pd.testing.assert_frame_equal(
            df.sort_values(list(meta.pk)).reset_index(drop=True),
            published.sort_values(list(meta.pk)).reset_index(drop=True),
            check_dtype=False,
        )
        counts[n] = len(df)
    audit_cols = inspected.get_columns("release_manifest")
    assert [x["name"] for x in audit_cols] == ["release_key", "input_sha256", "loaded_at"]
    assert inspected.get_pk_constraint("release_manifest")["constrained_columns"] == ["release_key"]
    assert all(not c["nullable"] for c in audit_cols)
    assert q.read("SELECT input_sha256 FROM release_manifest").iloc[0, 0] == digest(RAW)
    m = raw("tool_use", "feeding", False)
    clean = raw("tool_use", "feeding", True)
    assert (int(m.both), int(m.first_n), int(clean.both), int(clean.first_n)) == (
        check_csv["both_videos"],
        check_csv["tool_use_videos"],
        check_csv["both_excluding_flagged"],
        check_csv["tool_use_excluding_flagged"],
    )
    with q.reader().connect() as con:
        for tab in [*TABLES, "release_manifest"]:
            for grant in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE"):
                assert con.scalar(
                    text("SELECT has_table_privilege(current_user,:t,:p)"), dict(t=tab, p=grant)
                ) == (grant == "SELECT")
    o = t["observations"]
    w = o[o.action == "walking"]
    ctx = q.contexts("walking")
    assert len(w) == int(q.frame_index().annotations.sum())
    elapsed = []
    for _ in range(5):
        start = time.perf_counter()
        raw("tool_use", "feeding", False)
        elapsed.append(round((time.perf_counter() - start) * 1000, 1))
    payload = dict(
        tables=counts,
        raw_digest=digest(RAW),
        inventory=q.inventory().to_dict("records"),
        clip_query={k: int(v) for k, v in m.items()},
        mixed_excluded={k: int(v) for k, v in clean.items()},
        walking=dict(
            annotations=len(w),
            source_videos=len(w[["source_id", "video_id"]].drop_duplicates()),
            contexts=ctx.to_dict("records"),
        ),
        warm_query_ms=elapsed,
        location="local Python client to Neon, pooled read-only role",
        schema_keys_and_full_tables_equal=True,
    )
    (ROOT / "audit/release.json").write_text(json.dumps(payload, indent=2) + "\n")
    hashes = {
        p.relative_to(RAW).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(RAW.rglob("*"))
        if p.is_file() and p.suffix in [".json", ".csv"]
    }
    (ROOT / "audit/input-checksums.json").write_text(json.dumps(hashes, indent=2) + "\n")
    nums = [int(m.both), int(m.b_without_a)]
    den = [int(m.first_n), int(m.total - m.first_n)]
    fig, ax = plt.subplots(figsize=(7.2, 2.9), layout="constrained")
    fig.set_facecolor("white")
    bars = ax.barh(
        ["Tool use tagged", "Tool use not tagged"],
        [100 * a / b for a, b in zip(nums, den)],
        color=["#24685c", "#8eaaa4"],
        height=0.54,
    )
    ax.invert_yaxis()
    ax.set_xlim(0, 115)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Videos also tagged feeding (%)")
    ax.set_title("Feeding labels in all three PanAf20K splits", loc="left", fontweight="bold")
    for bar, a, b in zip(bars, nums, den):
        ax.text(
            bar.get_width() + 1, bar.get_y() + bar.get_height() / 2, f"{100*a/b:.1f}%", va="center"
        )
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.savefig(ROOT / "docs/feeding-coverage.png", dpi=160)
    plt.close(fig)
    lines = "".join(
        "<tr><td>" + escape(k) + "</td><td>" + f"{v:,}" + "</td></tr>" for k, v in counts.items()
    )
    pct = lambda a, b: f"{100 * a / b:.1f}"
    flagged = int(m.total - clean.total)
    inv = {r.source_id: int(r.videos) for r in q.inventory().itertuples()}
    (ROOT / "docs/release.html").write_text(
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Release evidence</title><style>body{max-width:850px;margin:2rem auto;padding:0 1rem;font:16px/1.55 system-ui;color:#1d3830}a{color:#145749}td,th{text-align:left;padding:.25em 1em .25em 0}img{max-width:100%}h1,h2{font-family:Georgia,serif}</style><a href="index.html">Database guide</a><h1>Annotation release</h1>"""
        + f"""<img src="feeding-coverage.png" alt="Feeding is tagged in {pct(m.both, m.first_n)} percent of tool-use tagged clips and {pct(m.b_without_a, m.total - m.first_n)} percent of clips without a tool-use tag.">"""
        + f"""<p>All three PanAf20K splits. With tool use: {int(m.both):,} of {int(m.first_n):,} clips also tagged feeding. Without tool use: {int(m.b_without_a):,} of {int(m.total - m.first_n):,}. Each clip counts once. These tags indicate co-occurrence within a video. They do not resolve individual actors or event times.</p>"""
        + f"""<p>{flagged:,} of {int(m.total):,} clips contain no_behaviour alongside another label. Keeping those clips gives {int(m.both):,}/{int(m.first_n):,}; excluding them gives {int(clean.both):,}/{int(clean.first_n):,}.</p><h2>Row counts</h2><table><tr><th>Table</th><th>Rows</th></tr>"""
        + lines
        + f"""</table><p>{inv.get("mammalps", 0):,} MammAlps videos and {inv.get("panaf500", 0):,} PanAf500 clips contribute frame records, the complete published annotation sets. IDs are scoped to their collection. The only cross-collection link is video_matches: {counts.get("video_matches", 0):,} PanAf500 clips whose MP4 file is byte-identical, by SHA-256, to a tagged PanAf20K video. These numbers describe annotations, not animal populations.</p><a href="sources.html">Data credits and limitations</a></html>"""
    )
    print(json.dumps(payload))


if __name__ == "__main__":
    run()
