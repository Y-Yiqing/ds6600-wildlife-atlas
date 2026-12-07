"""Course approach: contrans.py acquisition methods and the 09/17 requests notebook."""
import hashlib
import io
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZipFile

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
SAMPLE = ROOT / "data/sample"
ARCHIVE = "https://zenodo.org/records/15588220/files/dense_annotations_v1.zip"
BRIS = "https://data.bris.ac.uk/datasets/1h73erszj3ckn2qjwm4sqmr2wt/"
# PanAf20K publishes one whole-video label CSV per official split.
SPLITS = ("train", "val", "test")
CSV_DIR = BRIS + "PanAf20K/annotations/"
CSV_URL = CSV_DIR + "test.csv"
# PanAf500 keeps one frame annotation JSON per video, in train/, validation/ and test/ folders.
PAN = BRIS + "PanAf500/annotations/"
MAM = "https://zenodo.org/records/15588220"
MATCH = "https://api.gbif.org/v2/species/match"
# Deliberately conservative for common-name-only labels.
NAMES = {
    "red_deer": "Cervus elaphus",
    "roe_deer": "Capreolus",
    "wolf": "Canis lupus",
    "fox": "Vulpes",
    "hare": "Lepus",
    "gorilla": "Gorilla",
    "chimpanzee": "Pan",
}


def gbif_url(name):
    families = {
        "Cervus elaphus": "Cervidae",
        "Capreolus": "Cervidae",
        "Canis lupus": "Canidae",
        "Vulpes": "Canidae",
        "Lepus": "Leporidae",
        "Gorilla": "Hominidae",
        "Pan": "Hominidae",
    }
    return (
        MATCH
        + "?"
        + urlencode(
            {
                "scientificName": "Lepus Linnaeus, 1758" if name == "Lepus" else name,
                "kingdom": "Animalia",
                "class": "Mammalia",
                "family": families[name],
            }
        )
    )


def pull(raw=RAW, *, live_taxonomy=False):
    # User agent as in Kropko's contrans.__init__ (contrans.py lines 21-25).
    useragent = f"wildlife-atlas/1.0 (https://github.com/Y-Yiqing/ds6600-wildlife-atlas) python-requests/{requests.__version__}"
    headers = {"User-Agent": useragent}

    def read(url):
        # Rate-limit handling from contrans.get_sponsored_legislation_member (contrans.py lines 144-149).
        # Any other failure raises; flow.py retries the whole task as Kropko's flow.py does.
        while True:
            r = requests.get(url, headers=headers, timeout=(10, 90))
            if r.status_code == 429:  # rate limited: wait, then retry the same request
                time.sleep(60)
                continue
            r.raise_for_status()
            return r.content

    def cached(path, url):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            data = read(url)
            tmp = path.with_suffix(path.suffix + ".part")
            tmp.write_bytes(data)
            tmp.replace(path)

    for folder in ("mammalps", "panaf500", "gbif"):
        (raw / folder).mkdir(parents=True, exist_ok=True)
    names = json.loads((ROOT / "tools/mammalps-members.json").read_text())
    if any(not (raw / "mammalps" / Path(n).name).exists() for n in names):
        data = read(ARCHIVE)
        if (
            hashlib.sha256(data).hexdigest()
            != "7f187704702ad387cb9a1dc3babdf8f477942878e12d98529877e4a4ef3a2ad4"
        ):
            raise ValueError("Zenodo v3 archive changed; review before replacing this edition.")
        with ZipFile(io.BytesIO(data)) as z:
            for n in names:
                (raw / "mammalps" / Path(n).name).write_bytes(z.read(n))
    for n in json.loads((ROOT / "tools/panaf500-members.json").read_text()):
        cached(raw / "panaf500" / n, PAN + n)
    for split in SPLITS:
        cached(raw / f"panaf20k_{split}.csv", CSV_DIR + split + ".csv")
    # Byte-identical PanAf500/PanAf20K pairs, frozen by tools/match_panaf_videos.py.
    matches = ROOT / "tools/panaf-video-matches.csv"
    if matches.exists():
        (raw / matches.name).write_bytes(matches.read_bytes())
    for label, name in NAMES.items():
        dest = raw / "gbif" / (label + ".json")
        frozen = SAMPLE / "gbif" / (label + ".json")
        if not dest.exists() and frozen.exists() and not live_taxonomy:
            dest.write_bytes(frozen.read_bytes())
        else:
            cached(dest, gbif_url(name))
    lock = ROOT / "audit/input-checksums.json"
    if lock.is_file() and not live_taxonomy:
        expected_files = json.loads(lock.read_text())
        found = {
            p.relative_to(raw).as_posix()
            for p in raw.rglob("*")
            if p.is_file() and p.suffix in {".json", ".csv"}
        }
        if found != set(expected_files):
            raise ValueError("File list differs from the frozen edition")
        for rel, expected in expected_files.items():
            if hashlib.sha256((raw / rel).read_bytes()).hexdigest() != expected:
                raise ValueError("Input differs from the frozen edition: " + rel)
    return raw


if __name__ == "__main__":
    pull()
