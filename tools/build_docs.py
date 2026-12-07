"""Generate the public field dictionary and ER diagram from the same model as PostgreSQL."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from html import escape
from src.model import TABLES, Table, fields
import subprocess
import pandas as pd

out = Path(__file__).resolve().parents[1] / "docs"
model = dict(TABLES)
model["release_manifest"] = Table(
    "One active pipeline edition; used to skip identical inputs.",
    fields(
        """
release_key|text NOT NULL|Identifier of the loader edition.
input_sha256|text NOT NULL|SHA-256 over sorted source paths and raw content digests.
loaded_at|timestamp with time zone NOT NULL|UTC-aware database time of the last successful content replacement.
"""
    ),
    ("release_key",),
    [],
)
dot = [
    'digraph wildlife { rankdir=LR; graph [bgcolor="transparent",pad=.22,ranksep=.7]; node [shape=box,style="rounded,filled",fontname="Helvetica",color="#417968",fillcolor="#edf5ed",margin=".15,.1"]; edge [fontname=Helvetica,fontsize=10,color="#49655d",arrowsize=.65];'
]


# Kropko, contrans2026/contrans.py lines 422-449 (notebooks/demo_10_15_2026.ipynb), copied as written
# except for one added line so boolean columns are not reported as varchar.
def pandas_df_to_dbml(df: pd.DataFrame, table_name: str) -> str:
    """
    Converts a pandas DataFrame to a DBML string.

    Args:
        df: The pandas DataFrame to convert.
        table_name: The name of the table in the DBML schema.

    Returns:
        A DBML string representing the DataFrame schema.
    """
    dbml_string = f"Table {table_name} {{\n"
    for column_name, column_type in df.dtypes.items():
        dbml_type = map_pandas_dtype_to_dbml_type(column_type)
        dbml_string += f"  {column_name} {dbml_type}\n"
    dbml_string += "}\n"
    return dbml_string


def map_pandas_dtype_to_dbml_type(dtype) -> str:
    """Maps a pandas dtype to a DBML type."""
    dtype_name = str(dtype)
    if "int" in dtype_name:
        return "int"
    if "float" in dtype_name:
        return "float"
    if "datetime" in dtype_name:
        return "datetime"
    if "bool" in dtype_name:  # added for quality_flag
        return "boolean"
    return "varchar"


# An empty DataFrame typed like each PostgreSQL table, so the instructor's function sees the database types.
PANDAS = {
    "text": "object",
    "integer": "int64",
    "bigint": "int64",
    "double precision": "float64",
    "boolean": "bool",
    "timestamp with time zone": "datetime64[ns, UTC]",
}


def typed_frame(t):
    return pd.DataFrame(
        {c: pd.Series(dtype=PANDAS[typ.split(" NOT NULL")[0]]) for c, typ, _ in t.fields}
    )


def with_keys(block, t):
    """Add each field's key, nullability and meaning to the instructor's table block.

    The instructor's function writes only names and types, so the dictionary page and the DBML file
    would otherwise disagree. dbdiagram and dbdocs read the same settings syntax.
    """
    info = {c: (typ, note) for c, typ, note in t.fields}
    lines = []
    for x in block.splitlines():
        name = x.split()[0] if x.startswith("  ") and x.split() else None
        if name in info:
            typ, note = info[name]
            settings = ["pk"] if len(t.pk) == 1 and name == t.pk[0] else []
            if "NOT NULL" in typ:
                settings.append("not null")
            settings.append("note: '" + note.replace("\\", "\\\\").replace("'", "\\'") + "'")
            x += " [" + ", ".join(settings) + "]"
        lines.append(x)
    block = "\n".join(lines) + "\n"
    if len(t.pk) == 1:
        return block
    extra = "    (clip_source_id, clip_video_id) [unique]\n" if any(c == "clip_video_id" for c, _, _ in t.fields) else ""
    return block[: -len("}\n")] + "  indexes {\n    (" + ", ".join(t.pk) + ") [pk]\n" + extra + "  }\n}\n"


dbml = []
sections = []
for name, t in model.items():
    pk_text = ", ".join(t.pk)
    dot.append(f'"{name}" [label=<<B>{name}</B><BR/><FONT POINT-SIZE="10">PK: {pk_text}</FONT>>];')
    rows = []
    for c, typ, note in t.fields:
        pk = c in t.pk
        parents = [p + "." + r[l.index(c)] for l, p, r in t.refs if c in l]
        keystatus = ("PK" if pk else "") + (" → " + ", ".join(parents) if parents else "")
        rows.append(
            "<tr>"
            + "".join("<td>" + escape(str(z)) + "</td>" for z in [c, typ, keystatus or "—", note])
            + "</tr>"
        )
    dbml.append(with_keys(pandas_df_to_dbml(typed_frame(t), name), t).rstrip("\n"))
    sections.append(
        f'<section id="{name}"><h2>{name}</h2><p>{escape(t.grain)}</p><div class="scroll"><table><thead><tr><th>Field</th><th>Type and nullability</th><th>Key / target</th><th>Meaning</th></tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table></div></section>"
    )
for name, t in model.items():
    for cols, parent, refs in t.refs:
        # Each video appears at most once in video_matches: PK on the frame side, UNIQUE on the clip side.
        single = name == "video_matches"
        dot.append(f'"{parent}" -> "{name}" [label="{"1 to 0 or 1" if single else "1 to many"}"];')

        def ref(n, c):
            return n + "." + (c[0] if len(c) == 1 else "(" + ", ".join(c) + ")")

        dbml.append("Ref: " + ref(name, cols) + (" - " if single else " > ") + ref(parent, refs))
dot.append("}")
(out / "wildlife.dbml").write_text("\n".join(dbml) + "\n")
(out / "schema.dot").write_text("\n".join(dot))
subprocess.run(["dot", "-Tsvg", str(out / "schema.dot"), "-o", str(out / "schema.svg")], check=True)
style = "body{font:16px/1.55 system-ui,sans-serif;color:#1d3830;background:#f7f8f4;margin:0}main{max-width:1050px;margin:auto;padding:2rem 1rem}h1,h2{font-family:Georgia,serif}h1{font-size:clamp(2.3rem,6vw,4rem);line-height:1.12;margin:.3em 0}h2{margin-top:1.6em}a{color:#145749}nav a{display:inline-block;margin:.25rem .7rem .25rem 0}table{border-collapse:collapse;width:100%;background:white}td,th{border-bottom:1px solid #ccd7ce;text-align:left;padding:.55rem;vertical-align:top}th{background:#e9f2e9}.scroll{overflow-x:auto}img{max-width:100%;height:auto}.tag{letter-spacing:.1em;font-size:.83em;color:#3e6658}pre{overflow:auto;padding:1rem;background:#e8eee9}code{font-size:.92em}"
header = (
    '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Wildlife Atlas · Database guide</title><style>'
    + style
    + "</style><main>"
)
nav = "<nav>" + "".join(f'<a href="#{n}">{n}</a>' for n in model) + "</nav>"
(out / "index.html").write_text(
    header
    + '<span class="tag">DS 6600 / DATABASE DOCUMENTATION</span><h1>Wildlife Behavior Atlas</h1><p>Field dictionary and relationships for the published annotation release.</p><p><a href="https://ds6600-wildlife-atlas.onrender.com">Open dashboard</a> · <a href="https://github.com/Y-Yiqing/ds6600-wildlife-atlas">Project repository</a> · <a href="wildlife.dbml">DBML schema</a> · <a href="sources.html">Sources &amp; attribution</a> · <a href="release.html">Release evidence</a></p>'
    + nav
    + '<h2>Entity relationships</h2><img src="schema.svg" alt="Taxa to taxon_map to observations. Videos to observations and video_labels. Behavior_labels to video_labels. These arrows show one to many. Videos to video_matches twice, one to zero or one, linking a PanAf500 video to its PanAf20K copy. Release_manifest is standalone."><p>Video and frame identifiers are scoped to their source. One video can have many whole-clip labels. Frame tracks are local to a video. video_matches links a PanAf500 video to the PanAf20K video with the same MP4 file, so a video can have at most one twin.</p>'
    + "".join(sections)
    + "<h2>An example lookup</h2><pre>SELECT a.video_id FROM video_labels a\nJOIN video_labels b USING (source_id,video_id)\nWHERE a.source_id = 'panaf20k' AND a.label = 'tool_use'\n  AND b.label = 'feeding' ORDER BY a.video_id;</pre></main></html>"
)
(out / "sources.html").write_text(
    header
    + """<a href="index.html">Database guide</a><h1>Sources and attribution</h1>
<h2>MammAlps</h2><p><a href="https://eceo-epfl.github.io/MammAlps/">MammAlps project and authors</a> · <a href="https://zenodo.org/records/15588220">Version 3 source archive and citation</a> · <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>. Source annotation JSON is provided by the dataset creators. This noncommercial educational project selects, reshapes and aggregates annotations. No media is redistributed.</p>
<h2>PanAf</h2><p>Brookes and colleagues, <a href="https://doi.org/10.1007/s11263-024-02003-z">PanAf20K (IJCV, 2024)</a> and <a href="https://doi.org/10.5523/bris.1h73erszj3ckn2qjwm4sqmr2wt">University of Bristol dataset deposit</a>. Data from the Pan African Programme and Chimp&amp;See contributors. Contains public sector information licensed under the <a href="https://www.nationalarchives.gov.uk/doc/non-commercial-government-licence/version/2/">Non-Commercial Government Licence</a>. Transformations include combining the train, validation and test annotations, reshaping the 18 indicators, counting co-labels and linking PanAf500 videos to byte-identical PanAf20K videos by SHA-256. No endorsement is implied.</p>
<h2>Taxonomy</h2><p><a href="https://www.gbif.org/">GBIF</a> species-matching API. See each row in taxon_map for the actual request. Animal common names are not treated as globally unique identifiers.</p>
<h2>Teaching code</h2><p>Jonathan Kropko, University of Virginia. <a href="https://github.com/jkropko/ds6600-project-template">DS 6600 project template</a> and <a href="https://github.com/jkropko/contrans2026">Congress Transparency Dashboard</a>. See the <a href="https://github.com/Y-Yiqing/ds6600-wildlife-atlas/blob/main/TEACHING_CODE.md">code provenance</a> for reuse and topic-specific adaptations.</p></main></html>"""
)
