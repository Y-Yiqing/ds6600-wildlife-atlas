"""Plant one known bug at a time in a temporary copy of the repository and confirm pytest fails.

Run from the repository root: python tools/check_planted_bugs.py
Nothing in the working tree is changed.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUGS = {
    "False flags also become labels": (
        "src/transform.py",
        'positives = long.loc[long.value, ["video_id", "label"]].copy()',
        'positives = long[["video_id", "label"]].copy()',
    ),
    "activity and secondary action swapped": (
        "src/transform.py",
        'a.get("activity"),\n                            a.get("action2"),',
        'a.get("action2"),\n                            a.get("activity"),',
    ),
    "dashboard counts a OR b as both": (
        "src/queries.py",
        "count(*) FILTER(WHERE a AND b) AS both",
        "count(*) FILTER(WHERE a OR b) AS both",
    ),
    "GBIF rank check removed": (
        "src/transform.py",
        '            or u["rank"] != ("SPECIES" if " " in name else "GENUS")\n',
        "",
    ),
    "frame number shifted by one": (
        "src/transform.py",
        'int(frame["frame_id"]),',
        'int(frame["frame_id"]) + 1,',
    ),
    "doubtful no-behaviour flag never set": ("src/transform.py", "bool(flag)]", "False]"),
}
skip = shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache", "raw", "audit", "docs")
missed = []
for name, (path, before, after) in BUGS.items():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(ROOT, work, ignore=skip)
        target = work / path
        text = target.read_text()
        if before not in text:
            raise SystemExit(f"Cannot plant '{name}': the original line changed")
        target.write_text(text.replace(before, after, 1))
        run = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            cwd=work,
            capture_output=True,
            text=True,
        )
        summary = run.stdout.strip().splitlines()[-1]
        print(("caught" if run.returncode else "MISSED") + f" | {name} | {summary}")
        if not run.returncode:
            missed.append(name)
sys.exit(1 if missed else 0)
