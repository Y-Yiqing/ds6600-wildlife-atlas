"""Build the playback index from the original MammAlps v3 media ZIP."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def media_index(archive):
    annotated = {Path(p).stem for p in json.loads((ROOT / "tools/mammalps-members.json").read_text())}
    index = {}
    with ZipFile(archive) as z:
        for item in z.infolist():
            path = Path(item.filename)
            if path.suffix != ".mp4" or path.parts[0] != "raw_videos" or path.stem not in annotated:
                continue
            site, camera, *_ = path.stem.split("_")
            expected = f"raw_videos/{site}/{camera}/{path.name}"
            if item.filename != expected or path.stem in index or item.compress_type != ZIP_DEFLATED:
                raise ValueError(f"Unexpected archive entry: {item.filename}")
            index[path.stem] = dict(offset=item.header_offset, compressed=item.compress_size,
                                    size=item.file_size, crc=item.CRC)
    if set(index) != annotated:
        raise ValueError("Some annotated recordings are missing from the archive")
    return index


def write_index(archive):
    entries = media_index(archive)
    # One recording per line keeps changes to future releases readable.
    lines = [f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(entries.items())]
    (ROOT / "src/mammalps-media.json").write_text("{\n" + ",\n".join(lines) + "\n}\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Zenodo v3 mammalps_v1.zip")
    write_index(parser.parse_args().archive)
