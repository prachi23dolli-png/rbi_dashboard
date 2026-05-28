"""
market_data.py
--------------
Fetches live and historical market data for macro indicators.
Uses yfinance for USD/INR, DXY, Brent, Nifty, Bank Nifty.
Falls back to realistic simulated data if API call fails.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


# =====================================================
# TICKER MAP
# =====================================================

TICKERS = {
    "USDINR": "INR=X",
    "DXY": "DX-Y.NYB",
    "Brent": "BZ=F",
    "Nifty": "^NSEI",
    "BankNifty": "^NSEBANK",
}


# =====================================================
# FALLBACK VALUES
# =====================================================

FALLBACK_PRICES = {
    "USDINR": 84.30,
    "DXY": 104.50,
    "Brent": 85.20,
    "Nifty": 22350.0,
    "BankNifty": 47800.0,
    "India10Y": 7.18,
}


# =====================================================
# SYNTHETIC DATA GENERATOR
# =====================================================

def _synthetic_series(
    name: str,
    base: float,
    dates: pd.DatetimeIndex,
    vol_pct: float = 0.005
) -> pd.DataFrame:

    """
    Generate synthetic fallback series.
    """

    n = len(dates)

    rng = np.random.default_rng(
        abs(hash(name)) % (2**32)
    )

    noise = rng.normal(
        0,
        base * vol_pct,
        n
    )

    vals = base + np.cumsum(noise)

    return pd.DataFrame(
        {name: vals},
        index=dates
    )


# =====================================================
# DATE RANGE
# =====================================================

def _get_date_range(period: str = "1mo") -> pd.DatetimeIndex:

    end = datetime.today()

    if period == "1mo":
        start = end - timedelta(days=35)

    elif period == "3mo":
        start = end - timedelta(days=95)

    else:
        start = end - timedelta(days=35)

    return pd.bdate_range(
        start=start,
        end=end
    )


# =====================================================
# FETCH SINGLE TICKER
# =====================================================

def _fetch_single(
    name: str,
    ticker: str,
    period: str = "1mo"
) -> pd.DataFrame | None:

    try:

        df = yf.download(
            ticker,
            period=period,
            interval="1d",
            progress=False,
            auto_adjust=True
        )

        if df.empty:
            return None

        # Fix multi-index columns
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # Keep only close column
        close = df[["Close"]].copy()

        # Rename to indicator name
        close.columns = [name]

        return close

    except Exception as e:

        print(f"Error fetching {name}: {e}")

        return None


# =====================================================
# MAIN MARKET DATA FUNCTION
# =====================================================

def get_market_data(
    period: str = "1mo"
) -> tuple[dict, pd.DataFrame]:

    """
    Pull live market data for macro indicators.

    Returns:
    --------
    latest : dict
        Latest prices

    hist : DataFrame
        Historical aligned dataframe
    """

    common_dates = _get_date_range(period)

    frames = []

    latest = {}

    # =================================================
    # FETCH ALL MARKET DATA
    # =================================================

    for name, ticker in TICKERS.items():

        df = _fetch_single(
            name,
            ticker,
            period=period
        )

        # =============================================
        # LIVE DATA SUCCESS
        # =============================================

        if df is not None and not df.empty:

            try:

                latest_price = df[name].dropna().values[-1]

                # Handle arrays safely
                if hasattr(latest_price, "__len__") and not isinstance(latest_price, str):
                    latest_price = latest_price[0]

                latest[name] = round(
                    float(latest_price),
                    2
                )

                # Align dates
                df = df.reindex(common_dates)

                df = df.ffill().bfill()

            except Exception as e:

                print(f"Processing error for {name}: {e}")

                base = FALLBACK_PRICES[name]

                latest[name] = base

                df = _synthetic_series(
                    name,
                    base,
                    common_dates
                )

        # =============================================
        # FALLBACK MODE
        # =============================================

        else:

            base = FALLBACK_PRICES[name]

            latest[name] = base

            df = _synthetic_series(
                name,
                base,
                common_dates
            )

        frames.append(df)

    # =================================================
    # INDIA 10Y SYNTHETIC SERIES
    # =================================================

    yield_base = FALLBACK_PRICES["India10Y"]

    yield_df = _synthetic_series(
        "India10Y",
        yield_base,
        common_dates,
        vol_pct=0.003
    )

    frames.append(yield_df)

    latest["India10Y"] = round(
        float(yield_df["India10Y"].iloc[-1]),
        2
    )

    # =================================================
    # MERGE ALL DATAFRAMES
    # =================================================

    hist = pd.concat(
        frames,
        axis=1
    )

    hist = hist.sort_index()

    hist = hist.ffill().bfill()

    return latest, hist


# =====================================================
# LATEST PRICES ONLY
# =====================================================

def get_latest_prices() -> dict:

    latest, _ = get_market_data()

    return latest