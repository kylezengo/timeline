# World History Timeline

An interactive timeline visualization of world history built with Plotly and Dash.

![Timeline](https://img.shields.io/badge/Python-Dash-blue)

## Running

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:8050 in a browser. Use the checkboxes to filter by type,
drag on the chart to zoom, and click any bar to open its Wikipedia article.

## Data

All data lives in [`timeline.csv`](timeline.csv). Each row has:

| Column | Description |
|---|---|
| `Event` | Name of the event, period, or polity |
| `Type` | Category: `War`, `Polity`, `Period`, `Pandemic`, `Economic`, `Person`, `US president`, `event` |
| `Party` | For US presidents only — determines bar color |
| `Start Date` | Start date, supports formats like `1939-09-01`, `27 BC`, `3100 BC` |
| `End Date` | End date, same formats |

To add entries just edit the CSV and click **Refresh Data** in the app.

Bar colors come from `TYPE_COLORS` in [`app.py`](app.py), except `US president`
rows, which are colored by `Party` via `PARTY_COLORS`. Rows typed `event` are drawn
as vertical marker lines rather than bars.
