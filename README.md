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
| `Wikipedia` | Optional — article title to link to when the label isn't one |

To add entries just edit the CSV and click **Refresh Data** in the app.

### Wikipedia links

Clicking a bar or event marker opens the matching Wikipedia article. Titles are
taken from `Event`, which works for entries like `Korean War` but not for
descriptive labels — `Moon landing` and `Magna Carta signed` aren't article
titles. Fill in the optional `Wikipedia` column for those (`Apollo 11`,
`Magna Carta`); leave it blank and the label is used as before. The column is
optional in every sense — a CSV without it still loads.

### Validation

The CSV is checked on every load, and problems appear in a collapsible panel above
the chart, each with its line number:

- **Errors** — the row can't be drawn, so it is skipped: a missing `Event` or `Type`,
  a `Start Date` (or, for non-`event` rows, an `End Date`) that can't be read, or an
  `End Date` that falls before the `Start Date`.
- **Warnings** — the row is drawn, but probably not how you meant: a `Type` that isn't
  in `TYPE_COLORS`, or a `US president` whose `Party` isn't in `PARTY_COLORS`. Both
  render grey.

A clean file shows no panel at all.

Bar colors come from `TYPE_COLORS` in [`app.py`](app.py), except `US president`
rows, which are colored by `Party` via `PARTY_COLORS`. Rows typed `event` are drawn
as vertical marker lines rather than bars.
