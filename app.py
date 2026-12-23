import math
import re
from io import StringIO
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State, callback

CSV_PATH = Path(__file__).parent / "timeline.csv"

# Datum for "years before present" (ka/Ma/Ga dates), the standard BP convention.
PRESENT_YEAR = 1950

# Deep-time units accepted in the date columns, e.g. "2.58 Ma", "11.7 ka".
TIME_UNITS = {"ka": 1_000, "ma": 1_000_000, "ga": 1_000_000_000}

DEFAULT_COLOR = "#999999"

TYPE_COLORS = {
    "Economic": "#F5A623",              # amber — money, markets, caution
    "Hominin": "#556B2F",               # dark olive — savanna; species' fossil ranges
    "Pandemic": "#7C3AED",              # deep violet — death, plague, biohazard purple
    "Period": "#A0785A",                # warm ochre — parchment, broad historical eras
    "Person": "#C68642",                # warm tan — skin/human
    "Polity": "#008080",                # teal — maps, territory, statehood
    "US president": "#6A6A9F",          # muted indigo — bars are colored by party instead
    "War": "#B22222",                   # firebrick red — blood, conflict
    "event": "#444444",                 # near-black — point-in-time markers
    "Astronomical": "#1F3A93",          # deep space blue — point-in-time sky events
    "Evolution": "#228B22",             # forest green — life; first appearances in the fossil record
    "Mass extinction": "#5C0A0A",       # dark maroon — die-offs; darker than War's red
    "Cosmic Epoch": "#2E1A47",          # near-black violet — the deepest spans of all
    # Geologic ranks. Darkened takes on the conventional geologic-chart hues
    # (Cenozoic yellows, Mesozoic blue-greens, Paleozoic olives) so that the
    # white bar labels stay readable.
    "Eon": "#6B4E71",                   # deep plum — the coarsest division
    "Era": "#4E7A6B",                   # muted teal-green
    "Geologic Period": "#8A6D3B",       # dark ochre
    "Epoch": "#A05A2C",                 # burnt sienna — the finest division shown
}

# US presidents are colored by party rather than by type.
PARTY_COLORS = {
    "Democratic": "#0015BC",            # party blue
    "Republican": "#E9141D",            # party red
    "Federalist": "#4A3728",            # dark brown — ink/quill era, founding-era gravitas
    "Democratic-Republican": "#2D6A4F", # dark green — Jefferson's agrarian roots
    "Whig": "#D4A017",                  # muted gold — Whig party used gold/buff historically
    "Unaffiliated": "#808080",          # neutral grey
    "National Union": "#1A3A5C",        # Union navy blue — Lincoln's wartime fusion party
}


# Types drawn as vertical markers at a single instant rather than as bars.
POINT_TYPES = ("event", "Astronomical", "Evolution", "Mass extinction")

# Coarsest to finest; deep-time ranks sort in this order rather than alphabetically.
DEEP_RANKS = ["Cosmic Epoch", "Eon", "Era", "Geologic Period", "Epoch"]


def type_sort_key(type_name):
    """Human-history types first (alphabetical), then deep-time ranks by rank."""
    if type_name in DEEP_RANKS:
        return (1, DEEP_RANKS.index(type_name), "")
    return (0, 0, type_name)


def band_sort_key(band):
    """Order a y-axis band, keeping overflow rows ("Polity (2)") with their parent."""
    return (type_sort_key(band.split(" (")[0]), band)


def parse_year(val):
    """Convert a date value to a float year, supporting BCE notation and pre-1677 dates."""
    if pd.isna(val) or str(val).strip() == "":
        return None
    s = str(val).strip()

    if s.lower() == "present":
        return float(pd.Timestamp.today().year)

    # Deep time: "2.58 Ma" / "11.7 ka" / "4.567 Ga", counted back from PRESENT_YEAR.
    deep = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*(ka|Ma|Ga)", s, re.IGNORECASE)
    if deep:
        return PRESENT_YEAR - float(deep.group(1)) * TIME_UNITS[deep.group(2).lower()]

    bce = bool(re.search(r"\b(BCE|BC|B\.C\.E\.|B\.C\.)\b", s, re.IGNORECASE))
    s = re.sub(r"\s*(BCE|BC|B\.C\.E\.|B\.C\.)\s*", "", s, flags=re.IGNORECASE).strip()

    try:
        dt = pd.Timestamp(s)
        year = dt.year + (dt.timetuple().tm_yday - 1) / 365.25
        return -year if bce else year
    except Exception:
        pass

    match = re.fullmatch(r"(-?\d+)", s)
    if match:
        year = int(match.group(1))
        return -year if bce else year

    return None


def format_year(y):
    y = int(round(y))
    return f"{-y} BCE" if y < 0 else str(y)


def format_age(y):
    """Label a year the way its scale reads: 4.03 Ga, 2.58 Ma, 11.7 ka, 3100 BCE, 1945."""
    ybp = PRESENT_YEAR - y
    if ybp >= 1e9:
        return f"{ybp / 1e9:.3g} Ga"
    if ybp >= 1e6:
        return f"{ybp / 1e6:.3g} Ma"
    if ybp >= 1e4:
        return f"{ybp / 1e3:.3g} ka"
    return format_year(y)


def nice_ticks(x_min, x_max, target=25):
    """Tick positions at a round interval, for any span from decades to gigayears."""
    span = max(x_max - x_min, 1)
    rough = span / target
    magnitude = 10 ** math.floor(math.log10(rough))
    interval = next(
        (magnitude * m for m in (1, 2, 2.5, 5, 10) if rough <= magnitude * m),
        magnitude * 10,
    )
    start = math.floor(x_min / interval) * interval
    vals = []
    while start <= x_max + interval:
        vals.append(start)
        start += interval
    return vals


# Decade markers for the log view, as (years before present, label).
LOG_BP_TICKS = [
    (1, "now"), (10, "10 yr"), (100, "100 yr"), (1e3, "1 ka"), (1e4, "10 ka"),
    (1e5, "100 ka"), (1e6, "1 Ma"), (1e7, "10 Ma"), (1e8, "100 Ma"),
    (1e9, "1 Ga"), (4.567e9, "4.57 Ga"), (1.3787e10, "13.8 Ga"),
]

# Both views fit the axis to whatever types are checked.
VIEWS = {
    "linear": {"label": "Linear", "scale": "linear"},
    "log": {"label": "Log", "scale": "log_bp"},
}


def to_plot_x(years, scale):
    """Map real years onto axis coordinates.

    "log_bp" plots -log10(years before present), which spreads recent time.
    """
    years = np.asarray(years, dtype=float)
    if scale == "log_bp":
        return -np.log10(np.maximum(PRESENT_YEAR - years, 1.0))
    return years


def _blank(val):
    return pd.isna(val) or str(val).strip() == ""


def _date_problem(field, val):
    if _blank(val):
        return f"missing {field}"
    return f"could not read {field} {str(val).strip()!r}"


def validate(df):
    """Split a raw frame into plottable rows and a list of problems to report.

    Rows that cannot be drawn are dropped and reported as errors; rows that draw
    but probably don't look the way you meant are kept and reported as warnings.
    """
    issues = []
    keep = []

    for idx, row in df.iterrows():
        line = idx + 2  # CSV line number, counting the header row
        event = "" if _blank(row.get("Event")) else str(row["Event"]).strip()
        etype = "" if _blank(row.get("Type")) else str(row["Type"]).strip()

        def report(level, message):
            issues.append(
                {"line": line, "event": event or "(unnamed)", "level": level, "message": message}
            )

        errors_before = sum(1 for i in issues if i["level"] == "error")

        if not event:
            report("error", "missing Event name")
        if not etype:
            report("error", "missing Type")
        if pd.isna(row["start_year"]):
            report("error", _date_problem("Start Date", row["Start Date"]))

        # Point types are single instants, so they legitimately have no end.
        if etype not in POINT_TYPES:
            if pd.isna(row["end_year"]):
                report("error", _date_problem("End Date", row["End Date"]))
            elif not pd.isna(row["start_year"]) and row["end_year"] < row["start_year"]:
                report(
                    "error",
                    f"End Date ({format_year(row['end_year'])}) is before "
                    f"Start Date ({format_year(row['start_year'])})",
                )

        if sum(1 for i in issues if i["level"] == "error") > errors_before:
            continue  # unplottable — drop it rather than drawing something wrong

        if etype not in TYPE_COLORS:
            report("warning", f"unknown Type {etype!r} — drawn in grey on its own row")
        elif etype == "US president":
            party = "" if _blank(row.get("Party")) else str(row["Party"]).split(",")[0].strip()
            if party not in PARTY_COLORS:
                report("warning", f"unknown Party {party!r} — drawn in grey")

        keep.append(idx)

    return df.loc[keep].reset_index(drop=True), issues


def load_data():
    """Read the CSV and return (plottable rows, problems found)."""
    df = pd.read_csv(CSV_PATH)
    if "Wikipedia" not in df.columns:
        df["Wikipedia"] = None
    # Display labels are often descriptions ("Magna Carta signed"), so an optional
    # Wikipedia column overrides the article title; blank falls back to the label.
    df["wiki"] = [
        str(e).strip() if _blank(w) else str(w).strip()
        for w, e in zip(df["Wikipedia"], df["Event"])
    ]
    df["start_year"] = df["Start Date"].apply(parse_year)
    df["end_year"] = df["End Date"].apply(parse_year)
    return validate(df)


ISSUE_COLORS = {"error": "#B22222", "warning": "#B7791F"}


def issues_panel(issues):
    """Collapsible summary of CSV problems; renders nothing when the data is clean."""
    if not issues:
        return None

    n_err = sum(1 for i in issues if i["level"] == "error")
    n_warn = len(issues) - n_err
    parts = []
    if n_err:
        parts.append(f"{n_err} error{'s' if n_err != 1 else ''} (rows skipped)")
    if n_warn:
        parts.append(f"{n_warn} warning{'s' if n_warn != 1 else ''}")

    rows = [
        html.Li(
            [
                html.Span(f"line {i['line']}", style={"color": "#666666"}),
                html.Span(" · "),
                html.Strong(i["event"]),
                html.Span(f" — {i['message']}"),
            ],
            style={"color": ISSUE_COLORS[i["level"]], "marginBottom": "2px"},
        )
        for i in sorted(issues, key=lambda i: (i["level"] != "error", i["line"]))
    ]

    return html.Details(
        [
            html.Summary(
                f"⚠ {CSV_PATH.name}: " + ", ".join(parts),
                style={"cursor": "pointer", "color": ISSUE_COLORS["error" if n_err else "warning"]},
            ),
            html.Ul(rows, style={"margin": "6px 0 0", "paddingLeft": "20px"}),
        ],
        open=bool(n_err),
        style={"fontSize": "13px", "marginTop": "4px"},
    )


def get_color(row):
    if row["Type"] == "US president":
        party = str(row["Party"]).split(",")[0].strip()
        return PARTY_COLORS.get(party, DEFAULT_COLOR)
    return TYPE_COLORS.get(row["Type"], DEFAULT_COLOR)


def stack_overlaps(group):
    group = group.sort_values("start_year").copy()
    slots = []
    for idx, row in group.iterrows():
        placed = False
        for i, slot_end in enumerate(slots):
            if row["start_year"] >= slot_end:
                slots[i] = row["end_year"]
                group.at[idx, "y_pos"] = i
                placed = True
                break
        if not placed:
            slots.append(row["end_year"])
            group.at[idx, "y_pos"] = len(slots) - 1
    return group


def empty_figure(message="Nothing selected"):
    """Placeholder figure for when no rows are left to plot."""
    fig = go.Figure()
    fig.update_layout(
        title="History",
        height=800,
        template="plotly_white",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=40, r=40, t=60, b=40),
        annotations=[
            dict(
                text=message,
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=14, color="#888888"),
            )
        ],
    )
    return fig


def build_figure(df_raw, view="linear"):
    if df_raw.empty:
        return empty_figure()

    scale = VIEWS.get(view, VIEWS["linear"])["scale"]

    df = df_raw.loc[~df_raw["Type"].isin(POINT_TYPES)].reset_index(drop=True).copy()
    df_event = df_raw.loc[df_raw["Type"].isin(POINT_TYPES)].reset_index(drop=True)

    # Tick range spans every selected row, bars and point-in-time events alike.
    all_years = pd.concat([df_raw["start_year"], df_raw["end_year"]]).dropna()
    x_min, x_max = all_years.min(), all_years.max()

    fig = go.Figure()

    bar_groups = []
    band_order = []
    if not df.empty:
        df["Color"] = df.apply(get_color, axis=1)
        df = (
            df.groupby("Type")[["start_year", "end_year", "Event", "Color", "wiki"]]
            .apply(stack_overlaps)
            .reset_index()
        )
        df["y_pos"] = df["y_pos"].astype(int)
        df["y_axis"] = df.apply(
            lambda row: f"{row['Type']} ({row['y_pos']})" if row["y_pos"] >= 1 else row["Type"],
            axis=1,
        )
        bar_groups = df.groupby(["Color", "y_axis"])
        band_order = sorted(df["y_axis"].unique(), key=band_sort_key)

    for (color, *_), group in bar_groups:
        starts = to_plot_x(group["start_year"], scale)
        ends = to_plot_x(group["end_year"], scale)
        fig.add_trace(
            go.Bar(
                x=ends - starts,
                y=group["y_axis"],
                base=starts,
                orientation="h",
                marker_color=color,
                text=group["Event"],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="white", size=10),
                customdata=np.stack(
                    [
                        group["start_year"].map(format_age),
                        group["end_year"].map(format_age),
                        group["wiki"],
                    ],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>%{customdata[0]} – %{customdata[1]}<extra></extra>"
                ),
                showlegend=False,
                cliponaxis=False,
            )
        )

    if len(band_order):
        # categoryarray runs bottom-to-top, and the axis is reversed, so feed it as-is.
        fig.update_yaxes(categoryorder="array", categoryarray=band_order)
    fig.update_yaxes(autorange="reversed", fixedrange=True)

    for _, row in df_event.iterrows():
        event_x = float(to_plot_x([row["start_year"]], scale)[0])
        event_color = TYPE_COLORS.get(row["Type"], DEFAULT_COLOR)
        fig.add_vline(x=event_x, line_width=1, line_color=event_color)
        fig.add_annotation(
            x=event_x,
            yref="paper",
            y=1,
            textangle=-90,
            xanchor="right",
            yanchor="top",
            showarrow=False,
            text=row["Event"],
            font=dict(color=event_color, size=10),
        )

    for point_type, group in df_event.groupby("Type"):
        fig.add_trace(
            go.Scatter(
                x=to_plot_x(group["start_year"], scale),
                y=[1] * len(group),
                text=group["Event"],
                customdata=np.stack(
                    [
                        group["start_year"].map(format_age),
                        group["start_year"].map(format_age),
                        group["wiki"],
                    ],
                    axis=-1,
                ),
                mode="markers",
                marker=dict(
                    symbol="triangle-down",
                    size=10,
                    color=TYPE_COLORS.get(point_type, DEFAULT_COLOR),
                ),
                yaxis="y2",
                hovertemplate="<b>%{text}</b><extra></extra>",
                showlegend=False,
            )
        )

    if scale == "log_bp":
        tickvals = [-math.log10(ybp) for ybp, _ in LOG_BP_TICKS]
        ticktext = [label for _, label in LOG_BP_TICKS]
        axis_title = "Years before present (log scale)"
    else:
        tickvals = nice_ticks(x_min, x_max)
        ticktext = [format_age(v) for v in tickvals]
        axis_title = "Year"

    x_range = [float(to_plot_x([x_min], scale)[0]), float(to_plot_x([x_max], scale)[0])]
    padding = (x_range[1] - x_range[0]) * 0.02
    x_range = [x_range[0] - padding, x_range[1] + padding]

    fig.update_layout(
        title="History",
        xaxis=dict(
            title=axis_title,
            tickvals=tickvals,
            ticktext=ticktext,
            range=x_range,
            fixedrange=False,
        ),
        dragmode="zoom",
        yaxis_title="",
        yaxis2=dict(overlaying="y", range=[0, 1], showticklabels=False, showgrid=False, zeroline=False),
        height=800,
        barmode="overlay",
        template="plotly_white",
        showlegend=False,
        margin=dict(l=40, r=40, t=60, b=40),
    )

    return fig


def split_types(types):
    """Sort types and split them into (bar types, point types), for the two selector rows."""
    types = sorted(types, key=type_sort_key)
    return [t for t in types if t not in POINT_TYPES], [t for t in types if t in POINT_TYPES]


def make_type_options(types):
    return [
        {
            "label": html.Span(
                t,
                style={
                    "backgroundColor": TYPE_COLORS.get(t, DEFAULT_COLOR),
                    "color": "white",
                    "padding": "2px 8px",
                    "borderRadius": "4px",
                    "marginRight": "6px",
                    "fontSize": "13px",
                },
            ),
            "value": t,
        }
        for t in types
    ]


def type_row(label, checklist_id, types):
    """One labelled row of type checkboxes."""
    return html.Div(
        [
            html.Span(
                label,
                style={"fontSize": "13px", "color": "#555", "width": "130px", "flexShrink": 0,
                       "paddingTop": "2px"},
            ),
            dcc.Checklist(
                id=checklist_id,
                options=make_type_options(types),
                value=types,
                inline=True,
                labelStyle={"marginRight": "4px", "marginBottom": "6px", "cursor": "pointer"},
            ),
        ],
        style={"display": "flex", "alignItems": "flex-start"},
    )


df_initial, issues_initial = load_data()
bar_types_initial, point_types_initial = split_types(df_initial["Type"].unique())

app = Dash(__name__)

app.layout = html.Div(
    [
        html.Div(
            [
                html.Button("Refresh Data", id="refresh-btn", n_clicks=0),
                dcc.Loading(
                    id="loading",
                    type="circle",
                    children=html.Div(id="loading-output", style={"display": "inline-block", "marginLeft": "10px"}),
                ),
            ],
            style={"padding": "10px 40px 4px"},
        ),
        html.Div(
            dcc.RadioItems(
                id="view-select",
                options=[{"label": v["label"], "value": k} for k, v in VIEWS.items()],
                value="linear",
                inline=True,
                labelStyle={"marginRight": "14px", "cursor": "pointer"},
                style={"fontSize": "13px"},
            ),
            style={"padding": "4px 40px 0"},
        ),
        html.Div(
            [
                type_row("Periods (bars)", "type-filter-bars", bar_types_initial),
                type_row("Events (lines)", "type-filter-points", point_types_initial),
            ],
            style={"padding": "4px 40px 10px"},
        ),
        html.Div(
            issues_panel(issues_initial),
            id="data-issues",
            style={"padding": "0 40px 10px"},
        ),
        dcc.Store(id="data-store", data=df_initial.to_json(orient="split")),
        dcc.Graph(id="timeline-graph", style={"width": "100%"}),
        html.Div(id="wikipedia-dummy", style={"display": "none"}),
    ],
    style={"fontFamily": "sans-serif"},
)


@callback(
    Output("data-store", "data"),
    Output("type-filter-bars", "options"),
    Output("type-filter-bars", "value"),
    Output("type-filter-points", "options"),
    Output("type-filter-points", "value"),
    Output("data-issues", "children"),
    Output("loading-output", "children"),
    Input("refresh-btn", "n_clicks"),
    State("type-filter-bars", "value"),
    State("type-filter-bars", "options"),
    State("type-filter-points", "value"),
    State("type-filter-points", "options"),
    prevent_initial_call=True,  # the layout is already seeded from df_initial
)
def refresh_data(_, bars_selected, bars_options, points_selected, points_options):
    df, issues = load_data()
    selected = set(bars_selected or []) | set(points_selected or [])
    known = {opt["value"] for opt in (bars_options or []) + (points_options or [])}
    bar_types, point_types = split_types(df["Type"].unique())

    # Keep whatever is still ticked, and tick any type the CSV has grown since load,
    # so a new category shows up instead of silently vanishing from the chart.
    def ticked(types):
        return [t for t in types if t in selected or t not in known]

    return (
        df.to_json(orient="split"),
        make_type_options(bar_types),
        ticked(bar_types),
        make_type_options(point_types),
        ticked(point_types),
        issues_panel(issues),
        f"{len(df)} rows loaded",
    )


@callback(
    Output("timeline-graph", "figure"),
    Input("data-store", "data"),
    Input("type-filter-bars", "value"),
    Input("type-filter-points", "value"),
    Input("view-select", "value"),
)
def update_figure(data_json, bar_types, point_types, view):
    df = pd.read_json(StringIO(data_json), orient="split")
    df = df[df["Type"].isin((bar_types or []) + (point_types or []))]
    return build_figure(df, view)


app.clientside_callback(
    """
    function(clickData) {
        if (!clickData) return null;
        var pt = clickData.points[0];
        var target = (pt.customdata && pt.customdata[2]) || pt.text;
        if (!target) return null;
        var title = String(target).trim().replace(/ /g, '_');
        window.open('https://en.wikipedia.org/wiki/' + encodeURIComponent(title), '_blank');
        return null;
    }
    """,
    Output("wikipedia-dummy", "children"),
    Input("timeline-graph", "clickData"),
)


if __name__ == "__main__":
    app.run(debug=True)
