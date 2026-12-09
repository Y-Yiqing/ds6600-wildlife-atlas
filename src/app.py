"""Dash application adapted from Kropko's app_render_example.py and project-template/src/app.py."""
import os
import json
import numpy as np
import pandas as pd
from functools import lru_cache
from pathlib import Path
from dash import Dash, dcc, html, Input, Output, State, ALL as EVERY, ctx, no_update
import dash_bootstrap_components as dbc
import plotly.express as px
from flask import jsonify
from . import queries as q
from .extract import MAM, CSV_DIR, BRIS

# Add a custom style sheet to control how the dashboard looks
# (Kropko, contrans2026/app_render_example.py lines 44-49; same pattern, a lighter Bootswatch theme).
external_stylesheets = [dbc.themes.FLATLY]

# Define the Dash app as a Python variable
app = Dash(__name__, external_stylesheets=external_stylesheets, title="Wildlife Behavior Atlas")
server = app.server
REPO = "https://github.com/Y-Yiqing/ds6600-wildlife-atlas"
DOC = "https://dbdocs.io/y-yiqing/ds6600-wildlife-atlas"
ALL = "all"
SOURCES = {"mammalps": "MammAlps (Swiss Alps wildlife)", "panaf500": "PanAf500 (African apes)"}
NAMES = {"mammalps": "MammAlps", "panaf20k": "PanAf20K", "panaf500": "PanAf500"}
GRAIN = {"frame": "One animal in one video frame", "video": "One whole video"}
SPLIT_NAMES = {"train": "Training", "val": "Validation", "test": "Test"}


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
    display = display.astype("string").fillna("—")
    display.columns = [labels.get(k, nice(k)) for k in display.columns]
    # Kropko, contrans2026/app_render_example.py line 127 (fixed link in TEACHING_CODE.md).
    return dbc.Table.from_dataframe(
        display, striped=True, bordered=True, hover=True, responsive=True, size="sm", className="small"
    )


ACCENT = "#2c7a6b"  # one accent color for every chart
MUTED = "#b8c4bf"  # the comparison group


def player(folder, vid):
    """Stream an ape clip from the University of Bristol deposit; nothing is copied to this site."""
    url = f"{BRIS}{folder}/videos/{vid}.mp4"
    return html.Figure(
        [
            html.Video(
                src=url,
                key=url,
                controls=True,
                preload="metadata",
                title=f"{folder} camera-trap recording {vid}",
                className="w-100 rounded bg-dark",
                style={"maxHeight": "350px", "aspectRatio": "16 / 9", "objectFit": "contain"},
            ),
            html.Figcaption(
                [
                    html.Span(f"{folder} · {vid} · University of Bristol", className="me-2"),
                    link("Open original MP4", url),
                ],
                className="text-muted small mt-1",
            ),
        ],
        className="mb-2",
    )


@lru_cache(maxsize=1)
def mammalps_media():
    return json.loads(Path(__file__).with_name("mammalps-media.json").read_text())


def mammalps_player(vid):
    entry = mammalps_media().get(vid)
    if entry is None:
        return note("The release has no playback entry for this recording.")
    return html.Figure(
        [
            html.Button(
                f"Play MammAlps recording ({entry['compressed'] / 1_000_000:.1f} MB)",
                className="btn btn-primary",
                type="button",
                **{"data-load-mammalps": "true"},
            ),
            html.Span(role="status", className="ms-2 small"),
            html.Video(
                controls=True, hidden=True, preload="none",
                title=f"MammAlps camera-trap recording {vid}",
                className="w-100 rounded bg-dark", style={"maxHeight": "350px"},
            ),
            html.Figcaption(
                [f"{vid} · Gabeff et al. · ", link("MammAlps v3 on Zenodo", MAM),
                 " · ", link("CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/")],
                className="text-muted small mt-1",
            ),
        ],
        key=vid, className="mb-3",
        **{"data-recording": vid, **{f"data-{k}": str(v) for k, v in entry.items()}},
    )


def note(text):
    """A short grey line for caveats, so the main sentence stays easy to find."""
    return html.P(text, className="text-muted small mb-2")


def controls(children):
    """Menus sit on a light panel, so readers can tell what they change from what they read."""
    return html.Div(children, className="bg-light rounded-3 px-3 pt-3 pb-1 mb-3")


def guide():
    steps = ["Pick a tab", "Change a menu", "Read the bold answer"]
    return html.Div(
        [html.Span("How to use", className="fw-semibold me-3")]
        + [
            html.Span(
                [html.Span(str(i + 1), className="badge rounded-pill bg-primary me-1"), s],
                className="me-4 text-nowrap",
            )
            for i, s in enumerate(steps)
        ],
        className="my-3",
    )


def swatch(color, text):
    return html.Span(
        [
            html.Span(
                style={
                    "display": "inline-block",
                    "width": "0.9em",
                    "height": "0.9em",
                    "background": color,
                    "borderRadius": "2px",
                    "verticalAlign": "-0.1em",
                },
                className="me-1",
            ),
            text,
        ],
        className="me-4 text-nowrap",
    )


def strongest_pairs(d, top=3):
    """Pairs that show up together far more often than chance and are common enough to matter:
    at least 100 videos with the row tag, 30 with both, and 10% of the row videos carrying the column tag."""
    d = d[(d.first_tag != "no_behaviour") & (d.second_tag != "no_behaviour")]
    total = int(d.total.iloc[0])
    n = d[d.first_tag == d.second_tag].set_index("first_tag").n_both
    d = d[d.first_tag != d.second_tag].assign(n_a=lambda x: x.first_tag.map(n), n_b=lambda x: x.second_tag.map(n))
    d = d.assign(share=d.n_both / d.n_a, other=(d.n_b - d.n_both) / (total - d.n_a))
    d = d.assign(ratio=d.share / d.other)
    d = d[(d.n_a >= 100) & (d.n_both >= 30) & (d.share >= 0.10)]
    d = d[~d[["first_tag", "second_tag"]].apply(frozenset, axis=1).isin([frozenset({"tool_use", "feeding"})])]
    d = d.sort_values("ratio", ascending=False)
    d = d[~d[["first_tag", "second_tag"]].apply(frozenset, axis=1).duplicated()]
    return d.head(top)


def show(label, a, b, mode="both"):
    """A small link that loads a pair (and list mode) into the first tab."""
    return dbc.Button(
        label,
        id={"type": "show", "index": f"{a}|{b}|{mode}"},
        color="primary",
        outline=True,
        size="sm",
        className="py-0 px-2 ms-2 align-baseline",
    )


def findings():
    m = q.clip_summary("tool_use", "feeding", False)
    first, both, other, oo = int(m.first_n), int(m.both), int(m.total - m.first_n), int(m.b_without_a)
    exceptions = q.clip_ids("tool_use", "feeding", False, None, ALL, "first_only")
    boxed = int(exceptions.frame_video_id.notna().sum())
    pairs = strongest_pairs(q.pair_counts(False))
    top = pairs.iloc[0] if len(pairs) else None
    items = [
        html.Li(
            [
                html.B("Tool use almost always comes with feeding. "),
                f"{both:,} of {first:,} tool-use videos ({100 * both / first:.1f}%) are also tagged feeding, "
                f"against {100 * oo / other:.1f}% of the others.",
                show("Show", "tool_use", "feeding"),
            ]
        ),
        html.Li(
            [html.B("Other pairs that go together: ")]
            + [
                html.Span(
                    [nice(r.first_tag), " + ", nice(r.second_tag), f" {r.ratio:.0f}×", show("Show", r.first_tag, r.second_tag)],
                    className="d-inline-block me-3",
                )
                for r in pairs.itertuples()
            ]
            + (
                [
                    html.Div(
                        f"× = how many times as common. For example, {100 * top.share:.1f}% of {nice(top.first_tag)} "
                        f"videos are tagged {nice(top.second_tag)}, against {100 * top.other:.1f}% of the others.",
                        className="text-muted small",
                    )
                ]
                if top is not None
                else []
            )
        ),
        html.Li(
            [
                html.B(f"{len(exceptions):,} tool-use videos have no feeding tag. "),
                "Either the tool served another purpose or the feeding tag was missed, so these are worth a look"
                + (f". {boxed} also has frame-by-frame boxes." if boxed == 1 else f". {boxed} also have frame-by-frame boxes." if boxed else "."),
                show("List them", "tool_use", "feeding", "first_only"),
            ]
        ),
    ]
    return html.Div(
        [html.Div("What the data shows", className="fw-semibold mb-1"), html.Ol(items, className="mb-0 ps-3")],
        className="rounded-3 bg-light p-3 my-3",
        style={"borderLeft": f"4px solid {ACCENT}"},
    )


def make_layout():
    # The page text and menus depend only on the loaded release, so build them once per release.
    return layout_for(q.release())


@lru_cache(maxsize=2)
def layout_for(release):
    inv = q.inventory()
    counts = {r.source_id: int(r.videos) for r in inv.itertuples()}
    tags = q.read("SELECT label FROM behavior_labels ORDER BY label").label
    animals = q.read(
        "SELECT DISTINCT animal_label FROM observations ORDER BY animal_label"
    ).animal_label
    actions = q.read("SELECT DISTINCT action FROM observations ORDER BY action").action
    about = inv.assign(
        source_id=inv.source_id.map(lambda s: SOURCES.get(s, "PanAf20K (African apes)")),
        grain=inv.grain.map(GRAIN),
        videos=inv.videos.map(lambda n: f"{int(n):,}"),
    )
    return dbc.Container(
        [
            dcc.Location(id="atlas-location", refresh=False),
            html.Header(
                [
                    html.Div("DS 6600 · Field annotations", className="text-uppercase small fw-semibold mt-4"),
                    html.H1("Wildlife Behavior Atlas", className="display-5"),
                    html.P(
                        "Search what wild animals were doing in camera-trap videos.",
                        className="lead mb-1",
                    ),
                    html.Small(
                        "Labels written by the dataset researchers · "
                        + " · ".join(f"{n:,} {NAMES.get(s, s)} videos" for s, n in counts.items()),
                        className="text-muted",
                    ),
                ]
            ),
            guide(),
            findings(),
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
                                    f"Each of the {counts.get('panaf20k', 0):,} ape videos is tagged with the "
                                    f"behaviors seen in it, from a list of {len(tags)}.",
                                    className="mb-1",
                                ),
                                note("Same video does not mean same animal or same moment."),
                                controls(
                                    [
                                        dbc.Row(
                                            [
                                                field(
                                                    "1. Start with videos tagged",
                                                    "tag-a",
                                                    opts(tags),
                                                    "tool_use",
                                                ),
                                                field(
                                                    "2. Count how many are also tagged",
                                                    "tag-b",
                                                    opts(tags),
                                                    "feeding",
                                                ),
                                                field(
                                                    "Official split",
                                                    "split",
                                                    opts(q.splits(), "All splits", SPLIT_NAMES),
                                                    ALL,
                                                ),
                                            ]
                                        ),
                                        dcc.Checklist(
                                            id="quality",
                                            options=[
                                                {
                                                    "label": " Hide videos tagged both “no behaviour” and another "
                                                    "behavior (likely labelling slips)",
                                                    "value": "exclude",
                                                }
                                            ],
                                            value=[],
                                            className="small mb-2",
                                        ),
                                    ]
                                ),
                                html.P(id="clip-count", className="fs-4 fw-semibold mb-1", role="status"),
                                html.P(id="contrast"),
                                dbc.Row(
                                    [
                                        dbc.Col(
                                            [
                                                html.H3("Watch a matching clip", className="h4"),
                                                dbc.Row([field("Recording on this results page", "watch", [], None, 12)]),
                                                html.Div(id="watch-player", **{"aria-live": "polite"}),
                                            ],
                                            xs=12, lg=6,
                                        ),
                                        dbc.Col(
                                            dcc.Graph(
                                                id="clip-plot",
                                                config={"displayModeBar": False, "responsive": True},
                                            ),
                                            xs=12, lg=6,
                                        ),
                                    ],
                                    className="gy-3 align-items-start",
                                ),
                                html.H3("All pairs at a glance", className="h4 mt-4"),
                                html.P(
                                    "Each square asks the same question for one pair. Click a square to load it above.",
                                    className="mb-1",
                                ),
                                html.P(
                                    [
                                        swatch("#b2182b", "Column behavior more common with the row behavior"),
                                        swatch("#2166ac", "Less common"),
                                        swatch("#d9d9d9", "Too few videos to judge"),
                                    ],
                                    className="small",
                                ),
                                dcc.Graph(
                                    id="pair-map",
                                    config={"displayModeBar": False, "responsive": True},
                                ),
                                note("“No behaviour” is left out, since it means none of the others happened."),
                                html.H3("Video list", className="h4 mt-4"),
                                dbc.RadioItems(
                                    id="list-mode",
                                    options=[
                                        {"label": "Both tags", "value": "both"},
                                        {"label": "First tag only, the exceptions", "value": "first_only"},
                                    ],
                                    value="both",
                                    inline=True,
                                    className="mb-1",
                                ),
                                note("12 per page. Look up each ID in the original CSV. A frame-by-frame copy is the "
                                     "same MP4 in PanAf500, open it on the second tab."),
                                html.Div(id="clip-rows"),
                                dbc.Row(
                                    [
                                        field("Page", "page", [], 0, 3),
                                        dbc.Col(
                                            dbc.Button(
                                                "Download the full list (CSV)",
                                                id="clip-csv",
                                                color="primary",
                                                outline=True,
                                                size="sm",
                                            ),
                                            xs=12,
                                            md=4,
                                            className="mb-3 d-flex align-items-end",
                                        ),
                                    ]
                                ),
                                dcc.Download(id="clip-download"),
                                dcc.Store(id="scroll-sink"),
                                link("Original PanAf20K label CSVs", CSV_DIR),
                            ],
                            className="pb-4",
                        ),
                    ),
                    dcc.Tab(
                        label="Animals, frame by frame",
                        value="frames",
                        children=html.Section(
                            [
                                html.H2("What is the animal doing in this frame?", className="h3 mt-4"),
                                html.P("Choose a recording to watch, then compare the footage with the frame annotations below.", className="mb-1"),
                                note("Each row describes one animal in one frame. Two animals in the same frame have separate rows."),
                                controls(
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
                                                "Action",
                                                "action",
                                                opts(actions, "Any action"),
                                                "walking",
                                            ),
                                        ]
                                    )
                                ),
                                html.P(id="frame-count", className="fs-4 fw-semibold mb-2", role="status"),
                                dbc.Row(
                                    [
                                        field("Recording", "video", [], None, 8),
                                        dbc.Col(
                                            dbc.Button(
                                                "Download this video list (CSV)",
                                                id="frame-csv",
                                                color="primary",
                                                outline=True,
                                                size="sm",
                                            ),
                                            xs=12,
                                            md=4,
                                            className="mb-3 d-flex align-items-end",
                                        ),
                                    ]
                                ),
                                dcc.Download(id="frame-download"),
                                html.Div(id="frame-detail"),
                                html.H3("Alps videos only: what was the animal doing overall?", className="h4 mt-4"),
                                html.P(
                                    "MammAlps also records a broader activity, such as walking while foraging.",
                                    className="mb-1",
                                ),
                                note("This chart follows the Action menu only."),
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
                                note("One record is either a whole video or one animal in one frame."),
                                grid(
                                    about,
                                    {
                                        "source_id": "Dataset",
                                        "grain": "One record is",
                                        "videos": "Videos",
                                    },
                                ),
                                html.H3("The sources", className="h5 mt-4"),
                                html.Ul(
                                    [
                                        html.Li(
                                            [
                                                link("MammAlps v3", MAM),
                                                ": Alpine mammals, frame by frame, with a broader activity. "
                                                f"All {counts.get('mammalps', 0):,} annotation files.",
                                            ]
                                        ),
                                        html.Li(
                                            [
                                                link("PanAf500", "https://obrookes.github.io/panaf.github.io/"),
                                                f": African apes, frame by frame, with boxes. All {counts.get('panaf500', 0):,} "
                                                "files from its training, validation and test folders.",
                                            ]
                                        ),
                                        html.Li(
                                            [
                                                link("PanAf20K", "https://obrookes.github.io/panaf.github.io/"),
                                                ": the same ape project, whole-video tags for all three official splits. "
                                                f"{q.match_count():,} PanAf500 clips are byte-identical copies of tagged PanAf20K "
                                                "videos and are linked in both tabs.",
                                            ]
                                        ),
                                        html.Li(
                                            [
                                                link(
                                                    "GBIF species matching",
                                                    "https://techdocs.gbif.org/en/openapi/v1/species",
                                                ),
                                                ": turns each animal name into a scientific name. "
                                                "If only the genus fits, as with Gorilla, it stays a genus.",
                                            ]
                                        ),
                                    ]
                                ),
                                html.H3("Keep in mind", className="h5 mt-4"),
                                html.Ul(
                                    [
                                        html.Li("Counts describe these labelled videos, not wild animals in general."),
                                        html.Li("Doubtful “no behaviour” tags are kept. The first tab can hide them."),
                                        html.Li(
                                            f"The two ape collections split videos differently. {q.split_overlap():,} PanAf20K "
                                            "test videos are PanAf500 training videos, so check the links before training "
                                            "on one and testing on the other."
                                        ),
                                        html.Li("No videos or exact camera locations are hosted here. Ape clips play straight from the Bristol deposit."),
                                    ]
                                ),
                                link("Database dictionary and ER diagram on dbdocs", DOC),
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


app.clientside_callback(
    """function(path) {
        return path === "/frames" ? "frames" : dash_clientside.no_update;
    }""",
    Output("view", "value", allow_duplicate=True),
    Input("atlas-location", "pathname"),
    prevent_initial_call="initial_duplicate",
)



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
    Input("split", "value"),
    Input("list-mode", "value"),
)
def clips(a, b, quality, split=ALL, mode="both"):
    m = q.clip_summary(a, b, bool(quality), split)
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
        ctx += f" So {B} is {rr:.1f} times as common when {A} is tagged."
    elif rr is not None:
        ctx += f" So {B} is less common when {A} is tagged, at {rr:.2f} times the rate."
    ctx += f" Total: {int(m.total):,} videos."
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
        color="group",
        color_discrete_sequence=[ACCENT, MUTED],
        category_orders={"group": [f"With {A}", f"Without {A}"]},
        template="plotly_white",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        height=200,
        bargap=0.35,
        showlegend=False,
        margin=dict(l=10, r=90, t=10, b=40),
    )
    return (
        phr,
        ctx,
        fig,
        [{"label": str(i + 1), "value": i} for i in range(max(1, ((both if mode == "both" else base - both) + 11) // 12))],
        0,
    )


@app.callback(Output("pair-map", "figure"), Input("quality", "value"), Input("split", "value"))
def pair_map(quality, split=ALL):
    d = q.pair_counts(bool(quality), split)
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
    Output("list-mode", "value"),
    Output("view", "value"),
    Input("pair-map", "clickData"),
    Input({"type": "show", "index": EVERY}, "n_clicks"),
    prevent_initial_call=True,
)
def pick_pair(click, shown=None):
    """A heatmap square or a link in the findings box loads its pair into the two menus."""
    t = ctx.triggered_id
    if isinstance(t, dict):
        if not any(shown or []):
            return no_update, no_update, no_update, no_update
        a, b, mode = t["index"].split("|")
        return a, b, mode, "clips"
    if not click or click["points"][0]["x"] == click["points"][0]["y"]:
        return no_update, no_update, no_update, no_update
    p = click["points"][0]
    return p["y"].replace(" ", "_"), p["x"].replace(" ", "_"), no_update, no_update


# After a findings link loads its pair, scroll to what changed: the list for exceptions, else the answer.
app.clientside_callback(
    """function (clicks) {
        const t = dash_clientside.callback_context.triggered;
        if (!t.length || !clicks.some(Boolean)) return dash_clientside.no_update;
        const target = t[0].prop_id.includes("first_only") ? "list-mode" : "clip-count";
        setTimeout(() => document.getElementById(target)?.scrollIntoView({behavior: "smooth", block: "start"}), 400);
        return dash_clientside.no_update;
    }""",
    Output("scroll-sink", "data"),
    Input({"type": "show", "index": EVERY}, "n_clicks"),
    prevent_initial_call=True,
)


@app.callback(
    Output("clip-rows", "children"),
    Output("watch", "options"),
    Output("watch", "value"),
    Input("tag-a", "value"),
    Input("tag-b", "value"),
    Input("quality", "value"),
    Input("page", "value"),
    Input("split", "value"),
    Input("list-mode", "value"),
)
def clips_page(a, b, quality, page, split=ALL, mode="both"):
    rows = q.clip_ids(a, b, bool(quality), page or 0, split, mode)
    ids = rows.video_id.tolist()
    return grid(rows, CLIP_COLUMNS), [{"label": i, "value": i} for i in ids], (ids[0] if ids else None)


@app.callback(Output("watch-player", "children"), Input("watch", "value"))
def watch(vid):
    if not vid:
        return note("No clips match this selection. Try another tag, split or list mode.")
    labels = q.read(
        "SELECT label FROM video_labels WHERE source_id='panaf20k' AND video_id=:v ORDER BY label",
        v=vid,
    ).label
    return [
        player("PanAf20K", vid),
        html.P([html.Strong("Whole-video tags: "), ", ".join(nice(tag) for tag in labels)], className="small"),
    ]


CLIP_COLUMNS = {
    "video_id": "Video ID in the source CSV",
    "split": "Split",
    "quality_flag": "Also tagged “no behaviour”?",
    "frame_video_id": "Frame-by-frame copy (PanAf500)",
}


@app.callback(
    Output("clip-download", "data"),
    Input("clip-csv", "n_clicks"),
    State("tag-a", "value"),
    State("tag-b", "value"),
    State("quality", "value"),
    State("split", "value"),
    State("list-mode", "value"),
    prevent_initial_call=True,
)
def clip_csv(_, a, b, quality, split, mode):
    d = q.clip_ids(a, b, bool(quality), None, split, mode)
    name = f"panaf20k_{a}_{'and' if mode == 'both' else 'without'}_{b}_{split}.csv"
    return dcc.send_data_frame(d.to_csv, name, index=False)


@app.callback(
    Output("frame-download", "data"),
    Input("frame-csv", "n_clicks"),
    State("src", "value"),
    State("animal", "value"),
    State("action", "value"),
    prevent_initial_call=True,
)
def frame_csv(_, s, a, b):
    d = q.frame_index(s, a, b)
    return dcc.send_data_frame(d.to_csv, f"frames_{s}_{a}_{b}.csv", index=False)


@app.callback(
    Output("animal", "options"),
    Output("animal", "value"),
    Output("action", "options"),
    Output("action", "value"),
    Input("src", "value"),
    Input("animal", "value"),
    Input("action", "value"),
)
def menus(s, animal, action):
    """Offer only animals and actions that the chosen dataset contains."""
    m = q.menu_options(s)
    animals = sorted(set(m.animal_label))
    rows = m if animal == ALL else m[m.animal_label == animal]
    actions = sorted(set(rows.action))
    animal = animal if animal == ALL or animal in animals else ALL
    if animal != ALL:
        actions = sorted(set(m[m.animal_label == animal].action))
    action = action if action == ALL or action in actions else ALL
    return opts(animals, "All animals"), animal, opts(actions, "Any action"), action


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
    # Start with a direct MP4 when possible. In an Alps-only result, keep the
    # first download small without changing which recordings the search lists.
    selected = next((c["value"] for c in choices if c["value"].startswith("panaf500|")), None)
    if selected is None and choices:
        media = mammalps_media()
        selected = min(
            (c["value"] for c in choices),
            key=lambda v: media.get(v.split("|", 1)[1], {}).get("compressed", float("inf")),
        )
    return (
        f"{len(found):,} matching videos · {int(found.annotations.sum()):,} animal-in-frame rows",
        choices,
        selected,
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
            [
                html.Span("Name checked with GBIF: ", className="text-muted"),
                html.Strong(
                    ", ".join(f"{r.scientific_name} ({r.matched_rank.lower()})" for r in tax.itertuples())
                ),
            ],
            className="mb-1",
        ),
        player("PanAf500", i) if s == "panaf500" else mammalps_player(i),
        *twin_line(s, i),
        note("Showing up to eight matching annotations in frame order. Frame and animal IDs follow the source file. Bounding boxes use pixel coordinates."),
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
            MAM if s == "mammalps" else q.video_url(s, i),
        ),
    ]


def twin_line(s, i):
    """For a PanAf500 clip, the whole-video tags of its byte-identical PanAf20K copy."""
    if s != "panaf500":
        return []
    t = q.twin(s, i)
    if t.empty:
        return [note("No tagged PanAf20K video has the same MP4 file.")]
    r = t.iloc[0]
    return [
        html.P(
            [
                html.Span("Same MP4 as PanAf20K video ", className="text-muted"),
                html.Strong(r.clip_video_id),
                html.Span(f" ({SPLIT_NAMES.get(r.split, r.split).lower()} split), tagged: ", className="text-muted"),
                ", ".join(nice(x) for x in (r.tags or "").split(", ") if x) or "no behavior",
            ],
            className="mb-1",
        )
    ]


@app.callback(Output("context-plot", "figure"), Input("action", "value"))
def context(a):
    d = q.contexts(a)
    d = d.assign(activity=d.activity.fillna("not recorded").map(nice))
    d = d.sort_values("observations", ascending=False)
    d = d.assign(text=[f"{o:,} rows · {v} video{'s' if v != 1 else ''}" for o, v in zip(d.observations, d.videos)])
    fig = px.bar(
        d,
        x="observations",
        y="activity",
        orientation="h",
        text="text",
        labels={"activity": "", "observations": "Animal-in-frame rows"},
        template="plotly_white",
        color_discrete_sequence=[ACCENT],
    )
    fig.update_traces(textposition="outside", cliponaxis=False, hoverinfo="skip", hovertemplate=None)
    fig.update_layout(
        height=110 + 48 * max(len(d), 1),
        bargap=0.35,
        margin=dict(l=10, r=110, t=10, b=40),
        yaxis={"autorange": "reversed"},
    )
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
