"""Dash application adapted from Kropko's app_render_example.py and project-template/src/app.py."""
import os
from dash import Dash, dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
from flask import jsonify
from . import queries as q
from .extract import MAM, PAN, CSV_URL

app = Dash(__name__, title="Wildlife Behavior Atlas")
server = app.server
REPO = "https://github.com/Y-Yiqing/ds6600-wildlife-atlas"
DOC = "https://y-yiqing.github.io/ds6600-wildlife-atlas/"
ALL = "all"


def opts(values, all_label=None):
    return ([{"label": all_label, "value": ALL}] if all_label else []) + [
        {"label": str(n).replace("_", " "), "value": n} for n in values
    ]


def field(title, id, options, value):
    return html.Div(
        [
            html.Label(title, htmlFor=id),
            dcc.Dropdown(id=id, options=options, value=value, clearable=False),
        ],
        className="field",
    )


def link(label, url):
    return html.A(label, href=url, target="_blank", rel="noopener noreferrer")


def grid(df, labels=None):
    if df.empty:
        return html.P("No matching records for this selection.")
    labels = labels or {}
    # Kropko, contrans2026/app_render_example.py lines 117–128 (fixed link in TEACHING_CODE.md).
    # Display strings keep False visible in the browser and preserve the original source IDs.
    display = df.fillna("—").astype(str)
    display.columns = [labels.get(k, k.replace("_", " ")) for k in display.columns]
    table = dbc.Table.from_dataframe(display, striped=True, bordered=True, hover=True)
    return html.Div(table, className="table-wrap")


def make_layout():
    inv = q.inventory()
    counts = {r.source_id: int(r.videos) for r in inv.itertuples()}
    tags = q.read("SELECT label FROM behavior_labels ORDER BY label").label
    animals = q.read(
        "SELECT DISTINCT animal_label FROM observations ORDER BY animal_label"
    ).animal_label
    actions = q.read("SELECT DISTINCT action FROM observations ORDER BY action").action
    return html.Main(
        [
            html.Header(
                [
                    html.Div("Field annotations   /   DS 6600", className="eyebrow"),
                    html.H1("Wildlife Behavior Atlas"),
                    html.P(
                        "Find videos annotated with a behavior. Check whether the evidence identifies a whole clip or a specific animal in a specific frame."
                    ),
                    html.Div(link("中文使用指南", REPO + "/blob/main/START_HERE_ZH.md")),
                    html.Small(
                        "Current release · "
                        + "  /  ".join(f"{s}: {n:,} videos" for s, n in counts.items())
                    ),
                ]
            ),
            dcc.Tabs(
                value="clips",
                id="view",
                children=[
                    dcc.Tab(
                        label="Whole-video labels",
                        value="clips",
                        children=html.Section(
                            [
                                html.H2("Which labels appear in the same clip?"),
                                html.P(
                                    "Select two labels from the PanAf20K test split. Each clip counts once. Co-occurring tags do not establish which animal acted or when."
                                ),
                                html.Div(
                                    [
                                        field(
                                            "Start with clips tagged",
                                            "tag-a",
                                            opts(tags),
                                            "tool_use",
                                        ),
                                        field("Also tagged", "tag-b", opts(tags), "feeding"),
                                    ],
                                    className="controls",
                                ),
                                dcc.Checklist(
                                    id="quality",
                                    options=[
                                        {
                                            "label": " Exclude clips tagged both no behaviour and another label",
                                            "value": "exclude",
                                        }
                                    ],
                                    value=[],
                                ),
                                html.Div(id="clip-count", className="metric", role="status"),
                                html.Div(id="contrast"),
                                dcc.Graph(
                                    id="clip-plot",
                                    config={"displayModeBar": False, "responsive": True},
                                ),
                                html.H3("Matching source records"),
                                html.P(
                                    "Each row is one clip carrying both selected labels. Use its source ID to find it in the original CSV. Changing the results page only changes the IDs shown."
                                ),
                                html.Div(id="clip-rows"),
                                field("Results page", "page", [], 0),
                                link("Original PanAf20K test CSV", CSV_URL),
                            ],
                            className="panel",
                        ),
                    ),
                    dcc.Tab(
                        label="Frame evidence",
                        value="frames",
                        children=html.Section(
                            [
                                html.H2("Find the frames behind a label"),
                                html.P(
                                    "A record is one annotated animal in one frame. Filters match native action labels exactly. A short clip can contain hundreds of records."
                                ),
                                html.Div(
                                    [
                                        field(
                                            "Collection",
                                            "src",
                                            opts(["mammalps", "panaf500"], "Both collections"),
                                            ALL,
                                        ),
                                        field(
                                            "Animal label",
                                            "animal",
                                            opts(animals, "All animals"),
                                            ALL,
                                        ),
                                        field(
                                            "Primary action",
                                            "action",
                                            opts(actions, "All actions"),
                                            "walking",
                                        ),
                                    ],
                                    className="controls",
                                ),
                                html.Div(id="frame-count", className="metric", role="status"),
                                field("Matching video", "video", [], None),
                                html.P(
                                    "Each row below is one animal in one frame of this video. The same animal can appear in many rows. A frame ID refers to the original annotation."
                                ),
                                html.Div(id="frame-detail"),
                                html.H3("MammAlps activity context"),
                                html.P(
                                    "Among the selected primary action's MammAlps records, which higher-level activities were annotated? This panel covers all included MammAlps animals and videos and follows the action filter only."
                                ),
                                dcc.Graph(
                                    id="context-plot",
                                    config={"displayModeBar": False, "responsive": True},
                                ),
                            ],
                            className="panel",
                        ),
                    ),
                    dcc.Tab(
                        label="Sources & quality",
                        value="sources",
                        children=html.Section(
                            [
                                html.H2("What each source can tell you"),
                                html.P(
                                    "Each row below is one annotation collection. Grain tells you whether its records describe an entire clip or a particular frame."
                                ),
                                grid(inv),
                                html.P(
                                    [
                                        link("MammAlps v3", MAM),
                                        " supplies frame-localized actions and higher-level activities. The course subset includes a fixed list of videos selected for taxon coverage.",
                                    ]
                                ),
                                html.P(
                                    [
                                        link(
                                            "PanAf500 and PanAf20K",
                                            "https://obrookes.github.io/panaf.github.io/",
                                        ),
                                        " belong to the same project. PanAf500 gives frame-level tracks; PanAf20K contributes all clip-level indicators in its test CSV. This release does not link video identities across collections.",
                                    ]
                                ),
                                html.P(
                                    [
                                        link(
                                            "GBIF species matching",
                                            "https://techdocs.gbif.org/en/openapi/v1/species",
                                        ),
                                        " provides reviewed taxonomic IDs. Genus-only matches stay at genus level. Clip-level labels alone do not identify a species.",
                                    ]
                                ),
                                html.P(
                                    "Original tags and mixed no_behaviour records are retained. The filters describe the released annotations, not population frequencies in the wild. Videos and precise camera coordinates are not hosted here."
                                ),
                                link("Database dictionary, ER diagram and source credits", DOC),
                            ],
                            className="panel",
                        ),
                    ),
                ],
            ),
            html.Footer(
                [
                    link("Database documentation", DOC),
                    "  ·  ",
                    link("Code and reproducibility", REPO),
                    "  ·  Noncommercial course project. The free host may need time to wake.",
                ]
            ),
        ]
    )


# A callable layout avoids live database access at import during offline testing.
app.layout = html.Main("Loading the atlas…")
app.validation_layout = html.Div([])
app.config.suppress_callback_exceptions = True
app.layout = make_layout


@app.callback(
    Output("clip-count", "children"),
    Output("contrast", "children"),
    Output("clip-plot", "figure"),
    Output("page", "options"),
    Output("page", "value"),
    Input("tag-a", "value"),
    Input("tag-b", "value"),
    Input("quality", "value"),
)
def clips(a, b, quality):
    m = q.clip_summary(a, b, bool(quality))
    base = int(m.first_n)
    both = int(m.both)
    other = int(m.total) - base
    oo = int(m.b_without_a)
    pc = lambda n, d: f"{100*n/d:.1f}%" if d else "n/a"
    phr = f"{both:,} of {base:,} clips tagged {a.replace('_',' ')} also carry {b.replace('_',' ')} ({pc(both,base)})."
    ctx = f"Without the first tag: {oo:,} of {other:,} clips ({pc(oo,other)}). Eligible test clips: {int(m.total):,}."
    if a == b:
        ctx += " You selected the same label twice. The first group therefore matches itself."
    import pandas as pd

    frame = pd.DataFrame(
        {
            "group": ["First tag present", "First tag absent"],
            "percent": [100 * both / base if base else None, 100 * oo / other if other else None],
            "counts": [f"{both}/{base}", f"{oo}/{other}"],
        }
    )
    fig = px.bar(
        frame,
        x="percent",
        y="group",
        orientation="h",
        text="counts",
        range_x=[0, 100],
        labels={"percent": "Clips with second tag (%)", "group": ""},
        color_discrete_sequence=["#286559"],
        template="plotly_white",
    )
    fig.update_layout(
        height=230, margin=dict(l=10, r=28, t=10, b=40), yaxis={"autorange": "reversed"}
    )
    return (
        phr,
        ctx,
        fig,
        [{"label": str(i + 1), "value": i} for i in range(max(1, (both + 11) // 12))],
        0,
    )


@app.callback(
    Output("clip-rows", "children"),
    Input("tag-a", "value"),
    Input("tag-b", "value"),
    Input("quality", "value"),
    Input("page", "value"),
)
def clips_page(a, b, quality, page):
    return grid(
        q.clip_ids(a, b, bool(quality), page or 0),
        {"video_id": "Source video ID", "quality_flag": "Mixed no-behaviour flag"},
    )


@app.callback(
    Output("frame-count", "children"),
    Output("video", "options"),
    Output("video", "value"),
    Input("src", "value"),
    Input("animal", "value"),
    Input("action", "value"),
)
def frames(s, a, b):
    found = q.frame_index(s, a, b)
    choices = [
        {
            "value": r.source_id + "|" + r.video_id,
            "label": f"{r.source_id} · {r.video_id} · {r.annotations:,} records",
        }
        for r in found.itertuples()
    ]
    return (
        f"{len(found):,} matching source videos · {int(found.annotations.sum()):,} animal-frame records",
        choices,
        (choices[0]["value"] if choices else None),
    )


@app.callback(
    Output("frame-detail", "children"),
    Input("video", "value"),
    Input("animal", "value"),
    Input("action", "value"),
)
def detail(v, animal, action):
    if not v:
        return html.P("No matching video. Try another action, animal or collection.")
    s, i = v.split("|", 1)
    rows = q.records(s, i, animal, action)
    if rows.empty:
        return html.P("No matching records for this selection.")
    tax = q.read(
        """SELECT DISTINCT t.scientific_name,t.matched_rank FROM observations o JOIN taxon_map m USING(source_id,animal_label) JOIN taxa t USING(taxon_key) WHERE o.source_id=:s AND o.video_id=:i AND (:a='all' OR o.animal_label=:a) AND (:b='all' OR o.action=:b)""",
        s=s,
        i=i,
        a=animal,
        b=action,
    )
    return [
        html.P(
            "First 8 matching animal-frame records in original frame order. Reviewed classification: "
            + ", ".join(f"{r.scientific_name} ({r.matched_rank.lower()})" for r in tax.itertuples())
        ),
        grid(rows),
        link(
            "Original annotation archive · locate " + i + ".json"
            if s == "mammalps"
            else "Original frame annotation JSON",
            MAM if s == "mammalps" else PAN + i + ".json",
        ),
    ]


@app.callback(Output("context-plot", "figure"), Input("action", "value"))
def context(a):
    d = q.contexts(a)
    fig = px.bar(
        d,
        x="activity",
        y="observations",
        hover_data=["videos"],
        labels={
            "activity": "Recorded activity",
            "observations": "Animal-frame records",
            "videos": "Distinct videos",
        },
        template="plotly_white",
        color_discrete_sequence=["#7c581d"],
    )
    fig.update_layout(height=285, margin=dict(l=20, r=15, t=18, b=45))
    if d.empty:
        fig.add_annotation(
            text="No MammAlps observations for this action",
            showarrow=False,
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
        )
    return fig


@server.get("/health")
def health():
    try:
        m = q.read("SELECT count(*) AS n FROM videos")
        return jsonify(
            status="ok",
            source_videos=int(m.n.iloc[0]),
            revision=os.environ.get("RENDER_GIT_COMMIT", "local")[:12],
        )
    except Exception:
        return jsonify(status="database unavailable"), 503


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 8066)), debug=False)
