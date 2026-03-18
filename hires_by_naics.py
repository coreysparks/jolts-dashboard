"""
Bar chart of Texas hires in November 2024 by NAICS supersector.
Run: python hires_by_naics.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px

jolts = pd.read_parquet(Path("data/processed/jolts_state_monthly.parquet"))

df = jolts[
    (jolts["metric"]      == "Hires (Level - In Thousands)") &
    (jolts["state_text"]  == "Texas") &
    (jolts["year"]        == 2024) &
    (jolts["month"]       == 11) &
    (jolts["seasonal"]    == "S") &
    (jolts["industry_code"] != "000000")          # exclude the total nonfarm rollup
].copy()

df = df[["industry_text", "value"]].dropna().sort_values("value", ascending=True)

fig = px.bar(
    df,
    x="value",
    y="industry_text",
    orientation="h",
    title="Texas Hires by Industry — November 2024 (Seasonally Adjusted, Thousands)",
    labels={"value": "Hires (thousands)", "industry_text": "Industry"},
)
fig.update_layout(yaxis_title=None, margin=dict(l=0, r=20, t=50, b=40))
fig.show()
