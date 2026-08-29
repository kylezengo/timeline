import re
from io import StringIO
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, callback

CSV_PATH = Path(__file__).parent / "timeline.csv"

DEFAULT_COLOR = "#999999"

TYPE_COLORS = {
    "Economic": "#F5A623",              # amber — money, markets, caution
    "Pandemic": "#7C3AED",              # deep violet — death, plague, biohazard purple
    "Period": "#A0785A",                # warm ochre — parchment, broad historical eras
    "Person": "#C68642",                # warm tan — skin/human
    "Polity": "#008080",                # teal — maps, territory, statehood
    "US president": "#6A6A9F",          # muted indigo — bars are colored by party instead
    "War": "#B22222",                   # firebrick red — blood, conflict
    "event": "#444444",                 # near-black — point-in-time markers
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


def parse_year(val):
    """Convert a date value to a float year, supporting BCE notation and pre-1677 dates."""
    if pd.isna(val) or str(val).strip() == "":
        return None
    s = str(val).strip()

    bce = bool(re.search(r"\b(BCE|BC|B\.C\.E\.|B\.C\.)\b", s, re.IGNORECASE))
    s = re.sub(r"\s*(BCE|BC|B\.C\.E\.|B\.C\.)\s*", "", s, flags=re.IGNORECASE).strip()

    try:
        dt = pd.Timestamp(s)
        year = dt.year + (dt.timetuple().tm_yday - 1) / 365.25
        return -year if bce else year
    except Exception:
        pass

    match = re.match(r"^(-?\d+)", s)
    if match:
        year = int(match.group(1))
        return -year if bce else year

    return None


def format_year(y):
    y = int(round(y))
    return f"{-y} BCE" if y < 0 else str(y)


def load_data():
    df = pd.read_csv(CSV_PATH)
    df["start_year"] = df["Start Date"].apply(parse_year)
    df["end_year"] = df["End Date"].apply(parse_year)
    df = df.dropna(subset=["start_year"])
    return df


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


def build_figure(df_raw):
    if df_raw.empty:
        return empty_figure()

    df = df_raw.loc[df_raw["Type"] != "event"].reset_index(drop=True).copy()
    df_event = df_raw.loc[df_raw["Type"] == "event"].reset_index(drop=True)

    # Tick range spans every selected row, bars and point-in-time events alike.
    all_years = pd.concat([df_raw["start_year"], df_raw["end_year"]]).dropna()
    x_min, x_max = all_years.min(), all_years.max()

    fig = go.Figure()

    bar_groups = []
    if not df.empty:
        df["Color"] = df.apply(get_color, axis=1)
        df = (
            df.groupby("Type")[["start_year", "end_year", "Event", "Color"]]
            .apply(stack_overlaps)
            .reset_index()
        )
        df["y_pos"] = df["y_pos"].astype(int)
        df["y_axis"] = df.apply(
            lambda row: f"{row['Type']} ({row['y_pos']})" if row["y_pos"] >= 1 else row["Type"],
            axis=1,
        )
        bar_groups = df.groupby(["Color", "y_axis"])

    for (color, *_), group in bar_groups:
        widths = group["end_year"] - group["start_year"]
        fig.add_trace(
            go.Bar(
                x=widths,
                y=group["y_axis"],
                base=group["start_year"],
                orientation="h",
                marker_color=color,
                text=group["Event"],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="white", size=10),
                customdata=group["end_year"],
                hovertemplate="<b>%{text}</b><br>%{base:.0f} – %{customdata:.0f}<extra></extra>",
                showlegend=False,
                cliponaxis=False,
            )
        )

    fig.update_yaxes(autorange="reversed", fixedrange=True)

    for _, row in df_event.iterrows():
        fig.add_vline(x=row["start_year"], line_width=1, line_color="black")
        fig.add_annotation(
            x=row["start_year"],
            yref="paper",
            y=1,
            textangle=-90,
            xanchor="right",
            yanchor="top",
            showarrow=False,
            text=row["Event"],
            font=dict(color="black", size=10),
        )

    if not df_event.empty:
        fig.add_trace(
            go.Scatter(
                x=df_event["start_year"],
                y=[1] * len(df_event),
                text=df_event["Event"],
                mode="markers",
                marker=dict(symbol="triangle-down", size=10, color="black"),
                yaxis="y2",
                hovertemplate="<b>%{text}</b><extra></extra>",
                showlegend=False,
            )
        )

    span = x_max - x_min
    tick_interval = next(
        (n for n in [1, 2, 5, 10, 25, 50, 100, 200, 500, 1000, 2000, 5000] if span / n <= 30),
        5000,
    )
    start_tick = int(x_min // tick_interval) * tick_interval
    tickvals = list(range(start_tick, int(x_max) + tick_interval, tick_interval))
    ticktext = [format_year(v) for v in tickvals]

    fig.update_layout(
        title="History",
        xaxis=dict(title="Year", tickvals=tickvals, ticktext=ticktext, fixedrange=False),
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


def make_type_options(df):
    types = sorted(df["Type"].unique())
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


df_initial = load_data()
all_types = sorted(df_initial["Type"].unique().tolist())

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
            dcc.Checklist(
                id="type-filter",
                options=make_type_options(df_initial),
                value=all_types,
                inline=True,
                labelStyle={"marginRight": "4px", "marginBottom": "6px", "cursor": "pointer"},
            ),
            style={"padding": "4px 40px 10px"},
        ),
        dcc.Store(id="data-store", data=df_initial.to_json(orient="split")),
        dcc.Graph(id="timeline-graph", style={"width": "100%"}),
        html.Div(id="wikipedia-dummy", style={"display": "none"}),
    ],
    style={"fontFamily": "sans-serif"},
)


@callback(
    Output("data-store", "data"),
    Output("loading-output", "children"),
    Input("refresh-btn", "n_clicks"),
    prevent_initial_call=True,  # the Store is already seeded with df_initial
)
def refresh_data(_):
    return load_data().to_json(orient="split"), ""


@callback(
    Output("timeline-graph", "figure"),
    Input("data-store", "data"),
    Input("type-filter", "value"),
)
def update_figure(data_json, selected_types):
    df = pd.read_json(StringIO(data_json), orient="split")
    df = df[df["Type"].isin(selected_types or [])]
    return build_figure(df)


app.clientside_callback(
    """
    function(clickData) {
        if (!clickData) return null;
        var label = clickData.points[0].text;
        var url = 'https://en.wikipedia.org/wiki/' + label.trim().replace(/ /g, '_');
        window.open(url, '_blank');
        return null;
    }
    """,
    Output("wikipedia-dummy", "children"),
    Input("timeline-graph", "clickData"),
)


if __name__ == "__main__":
    app.run(debug=True)
