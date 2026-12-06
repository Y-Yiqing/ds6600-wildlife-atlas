"""Prove transaction behavior in a fresh, loopback-only throwaway PostgreSQL instance.

Run with TEST_DATABASE_URL for an EMPTY localhost database named wildlife_atlas_ds6600.
This script refuses any other host, name or nonempty public schema.
"""
import csv
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from src.extract import SAMPLE
from src.load import load


def main():
    url = make_url(os.environ["TEST_DATABASE_URL"])
    if url.host not in {"127.0.0.1", "localhost", "::1"} or url.database != "wildlife_atlas_ds6600":
        raise SystemExit("Use an empty loopback test database only.")
    db = create_engine(url.set(drivername="postgresql+psycopg"))
    if inspect(db).get_table_names(schema="public"):
        raise SystemExit("Test requires an empty schema. No changes made.")

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "sample"
        shutil.copytree(SAMPLE, raw)
        initial = load(raw, db)
        assert load(raw, db) == "unchanged"
        csvpath = raw / "panaf20k_test.csv"
        with csvpath.open(newline="") as f:
            records = list(csv.DictReader(f))
        record = next(row for row in records if row["tool_use"] == "True")
        vec = json.loads(record["label"])
        vec[1] = 0
        record.update(tool_use="False", label=json.dumps(vec))
        with csvpath.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
        changed = load(raw, db)
        assert changed["video_labels"] == initial["video_labels"] - 1
        with db.connect() as con:
            assert (
                con.scalar(
                    text(
                        "SELECT count(*) FROM video_labels WHERE label='tool_use' AND video_id=:v"
                    ),
                    {"v": record["video"]},
                )
                == 0
            )
            fingerprint = con.scalar(text("SELECT input_sha256 FROM release_manifest"))
        # This failure occurs during SQL insertion, after deleting old rows in the same transaction.
        mammal = next((raw / "mammalps").glob("*.json"))
        obj = json.loads(mammal.read_text())
        obj["info"]["fps"] = -1
        mammal.write_text(json.dumps(obj))
        try:
            load(raw, db)
        except IntegrityError as error:
            if error.orig.sqlstate != "23514":
                raise
        else:
            raise AssertionError("An invalid frame rate must fail the SQL CHECK")
        with db.connect() as con:
            assert fingerprint == con.scalar(text("SELECT input_sha256 FROM release_manifest"))
            for name, count in changed.items():
                assert con.scalar(text("SELECT count(*) FROM " + name)) == count
        print(
            json.dumps(
                {
                    "initial_load": True,
                    "identical_skipped": True,
                    "corrected_tag_removed": True,
                    "failed_transaction_rolled_back": True,
                    "tables_rechecked": len(changed),
                }
            )
        )


if __name__ == "__main__":
    main()
