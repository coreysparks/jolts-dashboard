"""
prep_jolts.py — run once to download BLS JOLTS raw files and build the
processed parquet that the dashboard reads.

    python prep_jolts.py
"""

import urllib.request
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
PROC_DIR = Path("data/processed")
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)

PARQUET_PATH = PROC_DIR / "jolts_state_monthly.parquet"

BASE = "https://download.bls.gov/pub/time.series/jt/"

FILES = {
    "data_all":   "jt.data.1.AllItems",
    "series":     "jt.series",
    "state":      "jt.state",
    "industry":   "jt.industry",
    "dataelement":"jt.dataelement",
    "ratelevel":  "jt.ratelevel",
    "period":     "jt.period",
    "seasonal":   "jt.seasonal",
}


# ---------------------------------------------------------------------------
# I/O helpers
# ---------------------------------------------------------------------------

def download_if_missing(filename: str) -> Path:
    """Download a BLS JOLTS file using a browser-like User-Agent."""
    dest = RAW_DIR / filename
    if dest.exists():
        return dest

    req = urllib.request.Request(
        BASE + filename,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/122.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Connection": "keep-alive",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req) as resp, open(dest, "wb") as f:
            f.write(resp.read())
        print(f"Downloaded {filename}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(
            f"Failed to download {filename}. HTTP {e.code}. "
            "Download manually into data/raw/ if this persists."
        ) from e
    return dest


def _strip_df(df: pd.DataFrame) -> pd.DataFrame:
    """Strip leading/trailing whitespace from column names and string columns."""
    df.columns = df.columns.str.strip()
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()
    return df


def read_mapping_tsv(path: Path) -> pd.DataFrame:
    return _strip_df(pd.read_csv(path, sep="\t", dtype=str))


def read_data_file(path: Path) -> pd.DataFrame:
    # jt.data.* is whitespace-delimited with fixed-width series_id padding;
    # \s+ correctly collapses that padding into the field separator.
    df = pd.read_csv(
        path,
        sep=r"\s+",
        dtype={"series_id": str, "year": int, "period": str, "footnote_codes": str},
        na_values=["-", ""],
        keep_default_na=True,
    )
    df.columns = df.columns.str.strip()
    return df


def read_series_file(path: Path) -> pd.DataFrame:
    # jt.series is tab-delimited with an empty footnote_codes field mid-row;
    # sep="\t" preserves that empty cell — sep=r"\s+" would collapse the two
    # consecutive tabs and cause a column-count mismatch.
    return _strip_df(pd.read_csv(path, sep="\t", dtype=str))


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def build_dataset() -> pd.DataFrame:
    print("Downloading raw JOLTS files…")
    p_data       = download_if_missing(FILES["data_all"])
    p_series     = download_if_missing(FILES["series"])
    p_state      = download_if_missing(FILES["state"])
    p_industry   = download_if_missing(FILES["industry"])
    p_dataelement= download_if_missing(FILES["dataelement"])
    p_ratelevel  = download_if_missing(FILES["ratelevel"])
    p_period     = download_if_missing(FILES["period"])
    p_seasonal   = download_if_missing(FILES["seasonal"])

    print("Reading raw files…")
    df_data   = read_data_file(p_data)
    df_series = read_series_file(p_series)

    # Keep only the label columns needed — mapping files share display_level /
    # selectable / sort_sequence which would collide across multiple merges.
    m_state    = read_mapping_tsv(p_state)      [["state_code",        "state_text"]]
    m_industry = read_mapping_tsv(p_industry)   [["industry_code",     "industry_text"]]
    m_de       = read_mapping_tsv(p_dataelement)[["dataelement_code",  "dataelement_text"]]
    m_rl       = read_mapping_tsv(p_ratelevel)  [["ratelevel_code",    "ratelevel_text"]]
    m_period   = read_mapping_tsv(p_period)     [["period",            "period_name"]]
    m_seas     = read_mapping_tsv(p_seasonal)   [["seasonal_code",     "seasonal_text"]]

    print("Processing…")
    df = df_data.merge(df_series, on="series_id", how="left")

    # Monthly observations only
    df = df[df["period"].str.match(r"^M(0[1-9]|1[0-2])$")].copy()

    df["month"] = df["period"].str[1:].astype(int)
    df["date"]  = pd.to_datetime(
        dict(year=df["year"], month=df["month"], day=1), errors="coerce"
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    # Drop non-state rows (state_code "00" = Total US, etc.)
    df = df[df["state_code"].notna()].copy()

    # Add human-readable labels
    m_seas = m_seas.rename(columns={"seasonal_code": "seasonal"})
    df = (
        df.merge(m_state,    on="state_code",       how="left")
          .merge(m_industry, on="industry_code",     how="left")
          .merge(m_de,       on="dataelement_code",  how="left")
          .merge(m_rl,       on="ratelevel_code",    how="left")
          .merge(m_period,   on="period",            how="left")
          .merge(m_seas,     on="seasonal",          how="left")
    )

    df["metric"] = (
        df["dataelement_text"].fillna(df["dataelement_code"])
        + " ("
        + df["ratelevel_text"].fillna(df["ratelevel_code"])
        + ")"
    )

    df.to_parquet(PARQUET_PATH, index=False)
    print(f"Saved {len(df):,} rows → {PARQUET_PATH}")
    return df


if __name__ == "__main__":
    build_dataset()
