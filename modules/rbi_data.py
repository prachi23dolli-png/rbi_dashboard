"""
rbi_data.py
------------
Real RBI Liquidity Operations Engine

Loads actual RBI liquidity operation data from Excel.

Covers:
- Repo
- Reverse Repo
- VRR
- VRRR
- SDF
- MSF
- OMO Purchase
- OMO Sale

All values in ₹ Crore.
"""

import pandas as pd
import numpy as np
from pathlib import Path


# =============================================================================
# FILE LOCATION
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent.parent

RBI_FILE = BASE_DIR / "data" / "rbi_liquidity.xlsx"


# =============================================================================
# OPERATION LABELS
# =============================================================================

OPERATION_LABELS = {

    "repo":
        "Repo Injection (LAF)",

    "reverse_repo":
        "Reverse Repo Absorption",

    "vrr":
        "Variable Rate Repo (VRR)",

    "vrrr":
        "Variable Rate Reverse Repo (VRRR)",

    "msf":
        "MSF Borrowing",

    "sdf":
        "Standing Deposit Facility (SDF)",

    "omo_sale":
        "OMO Sale",

    "omo_purchase":
        "OMO Purchase",
    
    "net_liquidity":
        "Net RBI Liquidity",
}


# =============================================================================
# LOAD + CLEAN RBI DATA
# =============================================================================

def _load_rbi_data():

    # -------------------------------------------------------------------------
    # LOAD RAW FILE
    # -------------------------------------------------------------------------

    raw = pd.read_excel(
        RBI_FILE,
        sheet_name=0,
        header=None
    )

    # -------------------------------------------------------------------------
    # FIND HEADER ROW DYNAMICALLY
    # -------------------------------------------------------------------------

    header_row = None

    for i in range(len(raw)):

        row = raw.iloc[i].astype(str).str.lower()

        if "repo" in row.to_string():

            header_row = i
            break

    if header_row is None:

        raise ValueError(
            "Could not locate RBI liquidity headers."
        )

    # -------------------------------------------------------------------------
    # RELOAD WITH CORRECT HEADER
    # -------------------------------------------------------------------------

    df = pd.read_excel(
        RBI_FILE,
        sheet_name=0,
        header=header_row
    )

    # -------------------------------------------------------------------------
    # CLEAN COLUMN NAMES
    # -------------------------------------------------------------------------

    df.columns = (

        df.columns
        .astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("/", "_")
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
        .str.replace("-", "_")

    )

    # -------------------------------------------------------------------------
    # REMOVE EMPTY / UNNAMED COLUMNS
    # -------------------------------------------------------------------------

    df = df.loc[
        :,
        ~df.columns.str.contains("^unnamed", case=False)
    ]

    # -------------------------------------------------------------------------
    # DEBUG (RUN ONCE)
    # -------------------------------------------------------------------------

    print(df.columns.tolist())

    # -------------------------------------------------------------------------
    # FIND DATE COLUMN DYNAMICALLY
    # -------------------------------------------------------------------------

    date_col = None

    for col in df.columns:

        col_lower = str(col).lower()

        if "date" in col_lower:

            date_col = col
            break

    if date_col is None:

        raise ValueError(
            f"Could not find date column. Columns found: {df.columns.tolist()}"
        )

    # -------------------------------------------------------------------------
    # CLEAN DATES
    # -------------------------------------------------------------------------

    df["date"] = pd.to_datetime(
        df[date_col],
        errors="coerce"
    )

    df = df.dropna(subset=["date"])

    # -------------------------------------------------------------------------
# ENSURE NET LIQUIDITY COLUMN EXISTS
# -------------------------------------------------------------------------

    if "net_liquidity" not in df.columns:

        raise ValueError(
        f"net_liquidity column missing. Columns found: {df.columns.tolist()}"
    )
    # -------------------------------------------------------------------------
    # EXPECTED NUMERIC COLUMNS
    # -------------------------------------------------------------------------

    numeric_cols = [

        "repo",
        "reverse_repo",
        "vrr",
        "vrrr",
        "msf",
        "sdf",
        "omo_sale",
        "omo_purchase",
        "net_liquidity",

    ]

    # -------------------------------------------------------------------------
    # CREATE MISSING COLUMNS
    # -------------------------------------------------------------------------

    for col in numeric_cols:

        if col not in df.columns:

            df[col] = 0

    # -------------------------------------------------------------------------
    # CLEAN NUMERIC DATA
    # -------------------------------------------------------------------------

    for col in numeric_cols:

        df[col] = (

            df[col]
            .replace("-", np.nan)

        )

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

        df[col] = df[col].fillna(0)

    # -------------------------------------------------------------------------
    # SORT + INDEX
    # -------------------------------------------------------------------------

    df = df.sort_values("date")

    df = df.set_index("date")

    return df


# =============================================================================
# LATEST SNAPSHOT
# =============================================================================

def get_rbi_liquidity_data():

    df = _load_rbi_data()

    latest = df.iloc[-1]

    ops = {

        "repo":
            float(latest["repo"]),

        "reverse_repo":
            float(latest["reverse_repo"]),

        "vrr":
            float(latest["vrr"]),

        "vrrr":
            float(latest["vrrr"]),

        "msf":
            float(latest["msf"]),

        "sdf":
            float(latest["sdf"]),

        "omo_sale":
            float(latest["omo_sale"]),

        "omo_purchase":
            float(latest["omo_purchase"]),

        "net_liquidity":
            float(latest["net_liquidity"]),

    }

    return {

        "operations": ops,

        "labels": OPERATION_LABELS,

        "as_of":
            latest.name.strftime("%d %b %Y"),

        "net_liquidity":
            float(latest["net_liquidity"]),

        "note":
            "Real RBI liquidity operations loaded from RBI statistical releases."

    }


# =============================================================================
# HISTORICAL DATA
# =============================================================================

def get_rbi_liquidity_history(days=30):

    df = _load_rbi_data()

    return df.tail(days)