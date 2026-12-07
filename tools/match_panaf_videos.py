"""Find which PanAf500 videos are byte-for-byte copies of PanAf20K videos.

The two collections name the same recordings differently (1nMkeYyJVn vs acp000byjf) and
publish no crosswalk. The deposit's directory pages list every MP4 with its exact size, so a
PanAf500 file can only equal a PanAf20K file of the same size. Each same-size candidate is
then streamed and hashed with SHA-256; only identical files are written out. No video is saved
to disk. PanAf20K itself holds some MP4 files twice under different names, so one PanAf500
video can equal several PanAf20K files. All identical pairs are written; src/transform.py
decides which to keep.

Run from the repository root: python tools/match_panaf_videos.py [--cache digests.json]
Writes tools/panaf-video-matches.csv, which src/extract.py copies into data/raw/.
"""
import argparse
import json
import csv
import hashlib
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.extract import BRIS

OUT = Path(__file__).resolve().parent / "panaf-video-matches.csv"
HEADERS = {"User-Agent": f"wildlife-atlas/1.0 (https://github.com/Y-Yiqing/ds6600-wildlife-atlas) python-requests/{requests.__version__}"}
ROW = re.compile(r'<a href="([^"]+)\.mp4">[^<]*</a></td>\s*<td>[^<]*</td>\s*<td>(\d+)</td>')


def listing(folder):
    """Video name -> size in bytes, read from the deposit's directory page."""
    r = requests.get(BRIS + folder + "/videos/", headers=HEADERS, timeout=(10, 120))
    r.raise_for_status()
    return {name: int(size) for name, size in ROW.findall(r.text)}


session = requests.Session()


def sha256(folder, name):
    h = hashlib.sha256()
    with session.get(BRIS + f"{folder}/videos/{name}.mp4", headers=HEADERS, stream=True, timeout=(10, 120)) as r:
        r.raise_for_status()
        for chunk in r.iter_content(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, help="JSON file that keeps digests between runs")
    args = ap.parse_args()
    small, large = listing("PanAf500"), listing("PanAf20K")
    by_size = defaultdict(list)
    for name, size in large.items():
        by_size[size].append(name)
    pairs = [(a, b) for a, size in small.items() for b in by_size[size]]
    print(f"{len(small)} PanAf500 videos, {len(large)} PanAf20K videos, {len(pairs)} same-size candidates")
    jobs = {("PanAf500", a) for a, _ in pairs} | {("PanAf20K", b) for _, b in pairs}
    known = json.loads(args.cache.read_text()) if args.cache and args.cache.exists() else {}
    todo = sorted(j for j in jobs if "/".join(j) not in known)
    with ThreadPoolExecutor(8) as pool:
        known |= dict(zip(("/".join(j) for j in todo), pool.map(lambda j: sha256(*j), todo)))
    if args.cache:
        args.cache.write_text(json.dumps(known, indent=0, sort_keys=True))
    digest = {j: known["/".join(j)] for j in jobs}
    rows = sorted(
        (a, b, small[a], digest["PanAf500", a])
        for a, b in pairs
        if digest["PanAf500", a] == digest["PanAf20K", b]
    )
    many = len(rows) - len({r[0] for r in rows})
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["panaf500_video", "panaf20k_video", "mp4_bytes", "sha256"])
        w.writerows(rows)
    print(f"{len(rows)} identical pairs for {len({r[0] for r in rows})} PanAf500 videos written to {OUT.name}; "
          f"{many} extra pairs come from PanAf20K files stored twice")


if __name__ == "__main__":
    main()
