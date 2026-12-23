# World History Timeline

An interactive timeline visualization of world history built with Plotly and Dash.

![Timeline](https://img.shields.io/badge/Python-Dash-blue)

## Running

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:8050 in a browser. Use the checkboxes to filter by type (bar types and event-line types are on separate rows),
drag on the chart to zoom, and click any bar to open its Wikipedia article.

### Views

Geologic time is about six orders of magnitude longer than recorded history, so one
linear axis can't show both. Pick a scale with the radio buttons:

| View | Scale |
|---|---|
| **Linear** | True proportion — the default |
| **Log** | log₁₀(years before present), giving each order of magnitude equal width |

Both fit the axis to the types that are checked. With everything checked, the Big Bang
sets the left edge and linear squeezes recorded history to a couple of pixels; uncheck
the deep-time types (`Cosmic Epoch`, the geologic ranks, `Astronomical`, `Evolution`, `Mass extinction`, `Hominin`) and
recorded history fills the screen. The log view does the opposite at the far end: the
Big Bang and the cosmic microwave background, 380,000 years apart out of 13.787
billion, land 0.0014px apart.

## Data

All data lives in [`timeline.csv`](timeline.csv). Each row has:

| Column | Description |
|---|---|
| `Event` | Name of the event, period, or polity |
| `Type` | Category — see the type list below |
| `Party` | For US presidents only — determines bar color |
| `Start Date` | Start date: `1939-09-01`, `27 BC`, `3100 BC`, `2.58 Ma`, `11.7 ka`, `4.567 Ga`, `present` |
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
Types fall into three groups: human history (`War`, `Polity`, `Period`, `Pandemic`,
`Economic`, `Person`, `US president`, and `Hominin` for species' fossil ranges), deep-time spans ranked coarse to fine
(`Cosmic Epoch`, `Eon`, `Era`, `Geologic Period`, `Epoch`), and point-in-time markers
drawn as vertical rules rather than bars (`event` for human moments, `Astronomical`
for sky events, `Evolution` for first appearances in the history of life, and
`Mass extinction` for the five great die-offs). Point types are the only ones that don't need an `End Date`.

Deep-time dates use `ka`/`Ma`/`Ga` (thousand/million/billion years before present,
counted from 1950), and `present` means the current year. Geologic units are typed by
rank — `Eon`, `Era`, `Geologic Period`, `Epoch` — which puts each rank on its own row
band, so they nest the way a geologic column does. The rank is `Geologic Period`
rather than `Period` because `Period` already means Bronze Age, Renaissance, and so on.

- **Warnings** — the row is drawn, but probably not how you meant: a `Type` that isn't
  in `TYPE_COLORS`, or a `US president` whose `Party` isn't in `PARTY_COLORS`. Both
  render grey.

A clean file shows no panel at all.

Bar colors come from `TYPE_COLORS` in [`app.py`](app.py), except `US president`
rows, which are colored by `Party` via `PARTY_COLORS`. Rows typed `event` are drawn
as vertical marker lines rather than bars.
