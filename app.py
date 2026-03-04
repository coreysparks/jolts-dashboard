from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_widget

PARQUET_PATH = Path("data/processed/jolts_state_monthly.parquet")

if not PARQUET_PATH.exists():
    raise FileNotFoundError(
        f"{PARQUET_PATH} not found. Run  python prep_jolts.py  first."
    )

jolts = pd.read_parquet(PARQUET_PATH)

_states  = sorted(jolts["state_text"].dropna().unique().tolist())
_metrics = sorted(jolts["metric"].dropna().unique().tolist())

# Map helpers
_STATE_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA",
    "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN",
    "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI",
    "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
    "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
    "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY",
}

_MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December",
}

_latest      = jolts["date"].max()
_avail_years = sorted(jolts["year"].dropna().unique().tolist(), reverse=True)
_avail_months = sorted(jolts["month"].dropna().unique().tolist())

# ---------------------------------------------------------------------------
# Page layout
# ---------------------------------------------------------------------------

ui.page_opts(title="JOLTS State Explorer", fillable=True)

with ui.sidebar():
    ui.markdown(
        "**Corey Sparks, Ph.D.**  \n"
        "[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?logo=linkedin)]"
        "(https://www.linkedin.com/in/corey-sparks-ph-d/)  \n\n"
        "**Data:** [BLS Job Openings and Labor Turnover Survey (JOLTS)]"
        "(https://www.bls.gov/jlt/)"
    )

    ui.hr()
    ui.h6("Single-state view")
    ui.input_selectize(
        "state", "State",
        choices=_states,
        selected="Texas" if "Texas" in _states else _states[0],
    )

    ui.hr()
    ui.h6("State comparison")
    ui.input_selectize(
        "state2", "Compare with",
        choices=_states,
        selected="California" if "California" in _states else _states[1],
    )

    ui.hr()
    ui.input_selectize(
        "metric", "Metric",
        choices=_metrics,
        selected=_metrics[0],
    )
    ui.input_checkbox("seasonally_adjusted_only", "Seasonally adjusted only", True)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _filter(state_val: str) -> pd.DataFrame:
    df = jolts[
        (jolts["state_text"] == state_val) &
        (jolts["metric"]     == input.metric())
    ].copy()
    if input.seasonally_adjusted_only():
        df = df[df["seasonal"] == "S"]
    return df.sort_values("date")


@reactive.calc
def filtered() -> pd.DataFrame:
    return _filter(input.state())


@reactive.calc
def filtered2() -> pd.DataFrame:
    return _filter(input.state2())


@reactive.calc
def map_data() -> pd.DataFrame:
    df = jolts[
        (jolts["metric"] == input.metric()) &
        (jolts["year"]   == int(input.map_year())) &
        (jolts["month"]  == int(input.map_month()))
    ].copy()
    if input.seasonally_adjusted_only():
        df = df[df["seasonal"] == "S"]
    df["state_abbr"] = df["state_text"].map(_STATE_ABBR)
    return df[df["state_abbr"].notna()].copy()


_PREVIEW_COLS = ["date", "value", "state_text", "dataelement_text",
                 "ratelevel_text", "seasonal_text"]


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

with ui.navset_tab():

    # ── Single-state ──────────────────────────────────────────────────────
    with ui.nav_panel("Single State"):

        with ui.card(full_screen=True):
            @render_widget
            def trend():
                df = filtered()
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df["date"], y=df["value"],
                    mode="lines",
                    name=input.state(),
                    hovertemplate="%{x|%b %Y}: %{y:,.0f}<extra></extra>",
                ))
                fig.update_layout(
                    title=f"{input.state()} — {input.metric()}",
                    xaxis_title="Month",
                    yaxis_title="Value",
                    hovermode="x unified",
                )
                return fig

        with ui.card():
            @render.data_frame
            def preview():
                return filtered()[_PREVIEW_COLS].tail(24)

    # ── Compare two states ────────────────────────────────────────────────
    with ui.nav_panel("Compare States"):

        with ui.card(full_screen=True):
            @render_widget
            def compare_trend():
                df1 = filtered()
                df2 = filtered2()
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df1["date"], y=df1["value"],
                    mode="lines",
                    name=input.state(),
                    hovertemplate="%{x|%b %Y}: %{y:,.0f}<extra></extra>",
                ))
                fig.add_trace(go.Scatter(
                    x=df2["date"], y=df2["value"],
                    mode="lines",
                    name=input.state2(),
                    hovertemplate="%{x|%b %Y}: %{y:,.0f}<extra></extra>",
                ))
                fig.update_layout(
                    title=input.metric(),
                    xaxis_title="Month",
                    yaxis_title="Value",
                    hovermode="x unified",
                    legend=dict(orientation="h", yanchor="bottom", y=1.02),
                )
                return fig

        with ui.card():
            @render.data_frame
            def compare_preview():
                df1 = filtered()[_PREVIEW_COLS]
                df2 = filtered2()[_PREVIEW_COLS]
                return (
                    pd.concat([df1, df2])
                    .sort_values(["date", "state_text"])
                    .tail(48)
                )

    # ── National map ──────────────────────────────────────────────────────
    with ui.nav_panel("National Map"):

        with ui.layout_columns(col_widths=[3, 3, 6]):
            ui.input_select(
                "map_year", "Year",
                choices=[str(y) for y in _avail_years],
                selected=str(_latest.year),
            )
            ui.input_select(
                "map_month", "Month",
                choices={str(m): _MONTH_NAMES[m] for m in _avail_months},
                selected=str(_latest.month),
            )

        with ui.card(full_screen=True):
            @render_widget
            def choropleth():
                df = map_data()
                month_label = _MONTH_NAMES[int(input.map_month())]
                fig = px.choropleth(
                    df,
                    locations="state_abbr",
                    locationmode="USA-states",
                    color="value",
                    scope="usa",
                    color_continuous_scale="Blues",
                    hover_name="state_text",
                    hover_data={"value": ":,.0f", "state_abbr": False},
                    title=f"{input.metric()} — {month_label} {input.map_year()}",
                )
                fig.update_layout(margin=dict(l=0, r=0, t=40, b=0))
                return fig
