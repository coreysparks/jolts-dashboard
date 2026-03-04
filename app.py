from pathlib import Path

import pandas as pd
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
