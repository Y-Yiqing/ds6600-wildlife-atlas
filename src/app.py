"""Dash application adapted from Kropko's app_render_example.py and project-template/src/app.py."""
import os
import json
import numpy as np
import pandas as pd
from dash import Dash, dcc, html, Input, Output, no_update
import dash_bootstrap_components as dbc
import plotly.express as px
from flask import jsonify
from . import queries as q
from .extract import MAM, PAN, CSV_URL

# Add a custom style sheet to control how the dashboard looks
# (Kropko, contrans2026/app_render_example.py lines 44-49; same pattern, a lighter Bootswatch theme).
external_stylesheets = [dbc.themes.FLATLY]

# Define the Dash app as a Python variable
app = Dash(__name__, external_stylesheets=external_stylesheets, title="Wildlife Behavior Atlas")
server = app.server
REPO = "https://github.com/Y-Yiqing/ds6600-wildlife-atlas"
DOC = "https://y-yiqing.github.io/ds6600-wildlife-atlas/"
ALL = "all"
SOURCES = {"mammalps": "MammAlps (Swiss Alps wildlife)", "panaf500": "PanAf500 (African apes)"}
NAMES = {"mammalps": "MammAlps", "panaf20k": "PanAf20K", "panaf500": "PanAf500"}
GRAIN = {"frame": "One animal in one video frame", "video": "One whole video"}


def nice(label):
    return str(label).replace("_", " ")


def opts(values, all_label=None, names=None):
    names = names or {}
    return ([{"label": all_label, "value": ALL}] if all_label else []) + [
        {"label": names.get(n, nice(n)), "value": n} for n in values
    ]


def field(title, id, options, value, width=4):
    return dbc.Col(
        [
            dbc.Label(title, html_for=id, className="fw-semibold"),
            dcc.Dropdown(id=id, options=options, value=value, clearable=False),
        ],
        xs=12,
        md=width,
        className="mb-3",
    )


def link(label, url):
    return html.A(label, href=url, target="_blank", rel="noopener noreferrer")


def box(text):
    """Turn the stored [x1,y1,x2,y2] pixel box into words a visitor can read."""
    x1, y1, x2, y2 = (round(float(v)) for v in json.loads(text))
    return f"x {x1}–{x2}, y {y1}–{y2}"


def grid(df, labels=None):
    if df.empty:
        return html.P("No matching records for this selection.")
    labels = labels or {}
    display = df.copy()
    for c in display.columns:
        if display[c].dtype == bool:
            display[c] = display[c].map({True: "Yes", False: "No"})
    display = display.fillna("—").astype(str)
    display.columns = [labels.get(k, nice(k)) for k in display.columns]
    # Kropko, contrans2026/app_render_example.py line 127 (fixed link in TEACHING_CODE.md).
    return dbc.Table.from_dataframe(display, striped=True, bordered=True, hover=True, responsive=True)


def guide():
    return dbc.Alert(
        [
            html.H2("How to use this page in 3 steps", className="h5"),
            html.Ol(
                [
                    html.Li(
                        "Pick a tab. The first asks whether two behaviors are tagged in the same video. "
                        "The second shows which animal did what in which frame."
                    ),
                    html.Li("Change the menus. Every number, chart and table on that tab updates at once."),
                    html.Li(
                        "Read the large sentence for the answer. The table below it lists the original "
                        "video IDs, so you can find each one in the source file."
                    ),
                ],
                className="mb-0",
            ),
        ],
        color="light",
        className="my-3",
    )


def make_layout():
    inv = q.inventory()
    counts = {r.source_id: int(r.videos) for r in inv.itertuples()}
    tags = q.read("SELECT label FROM behavior_labels ORDER BY label").label
    animals = q.read(
        "SELECT DISTINCT animal_label FROM observations ORDER BY animal_label"
    ).animal_label
    actions = q.read("SELECT DISTINCT action FROM observations ORDER BY action").action
    about = inv.assign(
        source_id=inv.source_id.map(lambda s: SOURCES.get(s, "PanAf20K test split (African apes)")),
        grain=inv.grain.map(GRAIN),
    )
    return dbc.Container(
        [
            html.Header(
                [
                    html.Div("DS 6600 · Field annotations", className="text-uppercase small fw-semibold mt-4"),
                    html.H1("Wildlife Behavior Atlas", className="display-5"),
                    html.P(
                        "Researchers watched camera-trap videos of wild animals and wrote down what each animal "
                        "was doing. This page lets you search those notes.",
                        className="lead",
                    ),
                    html.Small(
                        "This release covers "
                        + ", ".join(f"{n:,} {NAMES.get(s, s)} videos" for s, n in counts.items())
                        + ".",
                        className="text-muted",
                    ),
                ]
            ),
            guide(),
            dcc.Tabs(
                value="clips",
                id="view",
                children=[
                    dcc.Tab(
                        label="Behaviors seen together",
                        value="clips",
                        children=html.Section(
                            [
                                html.H2("Do two behaviors show up in the same video?", className="h3 mt-4"),
                                html.P(
                                    "Every chimpanzee and gorilla video in the PanAf20K test set was tagged with any "
                                    "of 18 behaviors. Pick two tags to see how often they appear together. A shared "
                                    "tag means both happened somewhere in the video. It does not say the same animal "
                                    "did both, or that they happened at the same moment."
                                ),
                                dbc.Row(
                                    [
                                        field(
                                            "1. Start with videos tagged…",
                                            "tag-a",
                                            opts(tags),
                                            "tool_use",
                                            6,
                                        ),
                                        field(
                                            "2. How many of them are also tagged…",
                                            "tag-b",
                                            opts(tags),
                                            "feeding",
                                            6,
                                        ),
                                    ]
                                ),
                                dcc.Checklist(
                                    id="quality",
                                    options=[
                                        {
                                            "label": " Leave out videos tagged both “no behaviour” and another behavior "
                                            "(a likely labelling slip)",
                                            "value": "exclude",
                                        }
                                    ],
                                    value=[],
                                ),
                                html.P(id="clip-count", className="fs-4 fw-semibold mt-3 mb-1", role="status"),
                                html.P(id="contrast"),
                                dcc.Graph(
                                    id="clip-plot",
                                    config={"displayModeBar": False, "responsive": True},
                                ),
                                html.H3("Compare every pair of behaviors at once", className="h4 mt-4"),
                                html.P(
                                    "Each square compares two behaviors the same way as the sentence above. Red means "
                                    "the column behavior is more common in videos that have the row behavior than in "
                                    "videos that do not. Blue means it is less common. Grey squares either pair a "
                                    "behavior with itself or have fewer than five videos in the row, too few to judge. "
                                    "“No behaviour” is left out because it means none of the others. Click a square to "
                                    "load that pair into the two menus."
                                ),
                                dcc.Graph(
                                    id="pair-map",
                                    config={"displayModeBar": False, "responsive": True},
                                ),
                                html.H3("Videos that have both tags", className="h4 mt-4"),
                                html.P(
                                    "Each row is one video with both tags. Use its ID to find it in the original CSV. "
                                    "Twelve videos are shown at a time."
                                ),
                                html.Div(id="clip-rows"),
                                dbc.Row(field("Show results page", "page", [], 0, 3)),
                                link("Original PanAf20K test CSV", CSV_URL),
                            ],
                            className="pb-4",
                        ),
                    ),
                    dcc.Tab(
                        label="Animals, frame by frame",
                        value="frames",
                        children=html.Section(
                            [
                                html.H2("Which animal did what, in which frame?", className="h3 mt-4"),
                                html.P(
                                    "Here each row is one animal in one frame of a video, as boxed and labelled by the "
                                    "dataset's annotators. Choose an animal and an action to find the videos that "
                                    "contain them. A few seconds of video can give hundreds of rows, because the same "
                                    "animal is labelled again in every frame."
                                ),
                                dbc.Row(
                                    [
                                        field(
                                            "Dataset",
                                            "src",
                                            opts(["mammalps", "panaf500"], "Both datasets", SOURCES),
                                            ALL,
                                        ),
                                        field(
                                            "Animal",
                                            "animal",
                                            opts(animals, "All animals"),
                                            ALL,
                                        ),
                                        field(
                                            "What it is doing",
                                            "action",
                                            opts(actions, "Any action"),
                                            "walking",
                                        ),
                                    ]
                                ),
                                html.P(id="frame-count", className="fs-4 fw-semibold mb-1", role="status"),
                                dbc.Row(field("Pick one matching video to inspect", "video", [], None, 8)),
                                html.P(
                                    "Each row below is one animal in one frame of this video. The same animal appears "
                                    "in many rows. Frame and animal numbers are the ones in the original annotation "
                                    "file. The box gives the animal's position in pixels."
                                ),
                                html.Div(id="frame-detail"),
                                html.H3(
                                    "In the Alps videos, what larger activity was this action part of?",
                                    className="h4 mt-4",
                                ),
                                html.P(
                                    "MammAlps annotators also recorded a broader activity, for example walking while "
                                    "foraging. For the chosen action, this chart counts those activities across all "
                                    "MammAlps videos. It follows only the “What it is doing” menu."
                                ),
                                dcc.Graph(
                                    id="context-plot",
                                    config={"displayModeBar": False, "responsive": True},
                                ),
                            ],
                            className="pb-4",
                        ),
                    ),
                    dcc.Tab(
                        label="Where the data comes from",
                        value="sources",
                        children=html.Section(
                            [
                                html.H2("What each source can tell you", className="h3 mt-4"),
                                html.P(
                                    "Each row below is one annotation collection. The middle column says whether one of "
                                    "its records describes a whole video or one animal in one frame."
                                ),
                                grid(
                                    about,
                                    {
                                        "source_id": "Dataset",
                                        "grain": "What one record describes",
                                        "videos": "Videos",
                                    },
                                ),
                                html.P(
                                    [
                                        link("MammAlps v3", MAM),
                                        " supplies frame-by-frame actions and broader activities for Alpine mammals. "
                                        "This project uses a fixed list of its videos chosen to cover every species.",
                                    ]
                                ),
                                html.P(
                                    [
                                        link(
                                            "PanAf500 and PanAf20K",
                                            "https://obrookes.github.io/panaf.github.io/",
                                        ),
                                        " come from the same African ape project. PanAf500 gives frame-by-frame boxes; "
                                        "PanAf20K gives the whole-video tags of its full test split. The two are not "
                                        "linked video by video here.",
                                    ]
                                ),
                                html.P(
                                    [
                                        link(
                                            "GBIF species matching",
                                            "https://techdocs.gbif.org/en/openapi/v1/species",
                                        ),
                                        " checks each animal name against a scientific name. When the name only fits a "
                                        "genus (for example Gorilla), it stays at genus level.",
                                    ]
                                ),
                                html.P(
                                    "Original tags are kept, including the doubtful “no behaviour” combinations. The counts "
                                    "describe these annotated videos, not how often animals behave this way in the wild. "
                                    "Videos and exact camera locations are not hosted here."
                                ),
                                link("Database dictionary, diagram and source credits", DOC),
                            ],
                            className="pb-4",
                        ),
                    ),
                ],
            ),
            html.Footer(
                [
                    link("Database documentation", DOC),
                    "  ·  ",
                    link("Code and reproducibility", REPO),
                    "  ·  Noncommercial course project. The free host may need a minute to wake.",
                ],
                className="border-top pt-3 my-4 small",
            ),
        ],
        fluid="lg",
    )


# A callable layout avoids live database access at import during offline testing.
app.layout = html.Main("Loading the atlas…")
app.validation_layout = html.Div([])
app.config.suppress_callback_exceptions = True
app.layout = make_layout


def times(n, d, n2, d2):
    """How many times as common the second tag is with the first tag present as without it."""
    if not d or not d2 or not n2:
        return None
    return (n / d) / (n2 / d2)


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
    A, B = nice(a), nice(b)
    phr = f"{both:,} of {base:,} videos tagged {A} are also tagged {B} ({pc(both,base)})."
    ctx = f"For comparison, {oo:,} of {other:,} videos without {A} are tagged {B} ({pc(oo,other)})."
    rr = times(both, base, oo, other)
    if a == b:
        ctx = "You picked the same behavior twice, so every video in the first group matches itself."
    elif rr is not None and rr >= 1:
        ctx += f" So {B} is {rr:.1f} times as common in videos with {A} as in videos without it."
    elif rr is not None:
        ctx += f" So {B} is less common in videos with {A}, at {rr:.2f} times the rate in videos without it."
    ctx += f" Videos counted: {int(m.total):,}."
    frame = pd.DataFrame(
        {
            "group": [f"With {A}", f"Without {A}"],
            "percent": [100 * both / base if base else None, 100 * oo / other if other else None],
            "counts": [f"{both:,} of {base:,}", f"{oo:,} of {other:,}"],
        }
    )
    fig = px.bar(
        frame,
        x="percent",
        y="group",
        orientation="h",
        text="counts",
        range_x=[0, 100],
        labels={"percent": f"Share also tagged {B} (%)", "group": ""},
        color_discrete_sequence=["#2c7a6b"],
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


@app.callback(Output("pair-map", "figure"), Input("quality", "value"))
def pair_map(quality):
    d = q.pair_counts(bool(quality))
    d = d[(d.first_tag != "no_behaviour") & (d.second_tag != "no_behaviour")]
    if d.empty:
        return px.imshow([[np.nan]], template="plotly_white")
    total = int(d.total.iloc[0])
    both = d.pivot(index="first_tag", columns="second_tag", values="n_both").fillna(0)
    tags = pd.Series(np.diag(both), index=both.index).sort_values(ascending=False).index
    both = both.loc[tags, tags]
    n_a = pd.Series(np.diag(both), index=tags)
    with_a = both.div(n_a, axis=0)
    # Second tag without the first: its own total minus the overlap, over the videos lacking the first tag.
    without_a = (n_a.values[None, :] - both).div(total - n_a, axis=0)
    ratio = with_a / without_a
    color = np.log2(ratio.clip(lower=1 / 8, upper=8)).to_numpy(copy=True)
    color[(n_a < 5).to_numpy(), :] = np.nan
    np.fill_diagonal(color, np.nan)
    names = [nice(t) for t in tags]
    hover = np.dstack(
        [
            np.repeat(n_a.values[:, None], len(tags), axis=1),
            both.values,
            100 * with_a.values,
            100 * without_a.values,
            ratio.values,
        ]
    )
    fig = px.imshow(
        color,
        x=names,
        y=names,
        zmin=-3,
        zmax=3,
        color_continuous_scale="RdBu_r",
        labels={"x": "…also tagged (column)", "y": "Videos tagged (row)", "color": "Times as common"},
        template="plotly_white",
        aspect="auto",
    )
    fig.update_traces(
        customdata=hover,
        hovertemplate=(
            "Videos tagged %{y}: %{customdata[0]:,}<br>"
            "Also tagged %{x}: %{customdata[1]:,} (%{customdata[2]:.1f}%)<br>"
            "Tagged %{x} without %{y}: %{customdata[3]:.1f}%<br>"
            "%{customdata[4]:.2f} times as common<extra></extra>"
        ),
    )
    fig.update_layout(
        height=640,
        margin=dict(l=10, r=10, t=10, b=10),
        plot_bgcolor="#d9d9d9",
        xaxis={"side": "top", "tickangle": -45, "showgrid": False},
        yaxis={"showgrid": False},
        coloraxis_colorbar={
            "tickvals": [-3, -2, -1, 0, 1, 2, 3],
            "ticktext": ["⅛×", "¼×", "½×", "same", "2×", "4×", "8×"],
            "title": "",
        },
    )
    return fig


@app.callback(
    Output("tag-a", "value"),
    Output("tag-b", "value"),
    Input("pair-map", "clickData"),
    prevent_initial_call=True,
)
def pick_pair(click):
    if not click or click["points"][0]["x"] == click["points"][0]["y"]:
        return no_update, no_update
    p = click["points"][0]
    return p["y"].replace(" ", "_"), p["x"].replace(" ", "_")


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
        {"video_id": "Video ID in the source CSV", "quality_flag": "Also tagged “no behaviour”?"},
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
            "label": f"{r.video_id} · {SOURCES[r.source_id].split(' ')[0]} · {r.annotations:,} rows",
        }
        for r in found.itertuples()
    ]
    return (
        f"{len(found):,} matching videos · {int(found.annotations.sum()):,} animal-in-frame rows",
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
        return html.P("No matching video. Try another action, animal or dataset.")
    s, i = v.split("|", 1)
    rows = q.records(s, i, animal, action)
    if rows.empty:
        return html.P("No matching records for this selection.")
    tax = q.taxa_for(s, i, animal, action)
    rows = rows.assign(bbox=rows.bbox.map(box))
    for c in ["animal_label", "action", "activity", "action2"]:
        rows[c] = rows[c].map(nice, na_action="ignore")
    return [
        html.P(
            "First 8 matching rows, in the original frame order. Scientific name checked with GBIF: "
            + ", ".join(f"{r.scientific_name} ({r.matched_rank.lower()})" for r in tax.itertuples())
        ),
        grid(
            rows,
            {
                "frame_id": "Frame",
                "animal_id": "Animal no.",
                "animal_label": "Animal",
                "action": "Action",
                "activity": "Broader activity",
                "action2": "Second action",
                "bbox": "Box in frame (pixels)",
            },
        ),
        link(
            "Original annotation archive · find " + i + ".json"
            if s == "mammalps"
            else "Original frame annotation JSON",
            MAM if s == "mammalps" else PAN + i + ".json",
        ),
    ]


@app.callback(Output("context-plot", "figure"), Input("action", "value"))
def context(a):
    d = q.contexts(a)
    d = d.assign(activity=d.activity.fillna("not recorded").map(nice))
    fig = px.bar(
        d,
        x="activity",
        y="observations",
        hover_data=["videos"],
        labels={
            "activity": "Broader activity",
            "observations": "Animal-in-frame rows",
            "videos": "Different videos",
        },
        template="plotly_white",
        color_discrete_sequence=["#9a6a1f"],
    )
    fig.update_layout(height=285, margin=dict(l=20, r=15, t=18, b=45))
    if d.empty:
        fig.add_annotation(
            text="No MammAlps rows for this action",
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
