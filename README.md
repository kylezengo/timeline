# World History Timeline

An interactive timeline visualization of world history built with Plotly and Dash.

![Timeline](https://img.shields.io/badge/Python-Dash-blue)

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
