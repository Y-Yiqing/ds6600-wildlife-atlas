"""The instructor's ordered pandas.to_sql loop with constraints retained inside one transaction."""
from pathlib import Path
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from .model import TABLES, table_sql
from .extract import RAW
from .transform import transform, digest


def engine_for(readonly=False):
    load_dotenv()
    key = "NEON_DATABASE_URL_POOLED" if readonly else "NEON_DATABASE_URL_UNPOOLED"
    return create_engine(
        make_url(os.environ[key]).set(drivername="postgresql+psycopg"), pool_pre_ping=True
    )


def load(raw=RAW, engine=None):
    engine = engine or engine_for()
    fingerprint = digest(raw)
    with engine.begin() as con:
        # Never refresh an unrelated database. Both the local demo and Neon use this project name.
        if con.scalar(text("SELECT current_database()")) != "wildlife_atlas_ds6600":
            raise ValueError("Use the dedicated wildlife_atlas_ds6600 database")
        con.execute(text("SELECT pg_advisory_xact_lock(66002026)"))
        con.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS release_manifest (release_key text PRIMARY KEY, input_sha256 text NOT NULL, loaded_at timestamptz NOT NULL DEFAULT now())"
        )
        if (
            con.scalar(
                text("SELECT input_sha256 FROM release_manifest WHERE release_key='atlas-v1'")
            )
            == fingerprint
        ):
            return "unchanged"
        tables = transform(raw)
        for n, t in TABLES.items():
            con.exec_driver_sql(table_sql(n, t))
            # A database built by an earlier edition gains any newer nullable column, e.g. videos.split.
            # Only alter when the column is missing: ALTER locks out readers until the load commits.
            have = set(
                con.scalars(
                    text("SELECT column_name FROM information_schema.columns WHERE table_name=:n"), {"n": n}
                )
            )
            for c, typ, _ in t.fields:
                if c not in have and "NOT NULL" not in typ:
                    con.exec_driver_sql(f"ALTER TABLE {n} ADD COLUMN {c} {typ}")
        for n in reversed(TABLES):
            con.exec_driver_sql("DELETE FROM " + n)
        for n, data in tables.items():
            data.to_sql(n, con=con, index=False, chunksize=1000, if_exists="append")
        for n in (
            "CREATE INDEX IF NOT EXISTS observations_action_idx ON observations(action,source_id,video_id)",
            "CREATE INDEX IF NOT EXISTS clip_label_idx ON video_labels(label,video_id)",
            "CREATE INDEX IF NOT EXISTS observations_animal_idx ON observations(animal_label,source_id,video_id)",
        ):
            con.exec_driver_sql(n)
        con.execute(
            text(
                """INSERT INTO release_manifest(release_key,input_sha256) VALUES ('atlas-v1',:h)
        ON CONFLICT(release_key) DO UPDATE SET input_sha256=excluded.input_sha256,loaded_at=now()"""
            ),
            {"h": fingerprint},
        )
    return {n: len(df) for n, df in tables.items()}


if __name__ == "__main__":
    import sys

    print(load(Path(sys.argv[1]) if len(sys.argv) > 1 else RAW))
