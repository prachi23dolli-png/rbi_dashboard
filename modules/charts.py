"""
charts.py
---------
Plotly chart factory for the macro dashboard.
All charts use a dark finance-terminal aesthetic with consistent styling.
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# ── Shared style constants ───────────────────────────────────────────────────
BG_COLOR    = "#0a0e17"
PAPER_COLOR = "#0f1623"
GRID_COLOR  = "#1e2a3a"
TEXT_COLOR  = "#c8d6e8"
ACCENT_1    = "#00c8ff"   # cyan  – primary
ACCENT_2    = "#00e5a0"   # teal  – positive
ACCENT_3    = "#ff7b5e"   # coral – negative/stress
ACCENT_4    = "#f0c040"   # amber – neutral/warning
FONT_FAMILY = "IBM Plex Mono, Courier New, monospace"


def _base_layout(title: str = "", height: int = 320) -> dict:
    """Shared Plotly layout settings."""
    return dict(
        title=dict(text=title, font=dict(size=13, color=TEXT_COLOR, family=FONT_FAMILY), x=0.02),
        paper_bgcolor=PAPER_COLOR,
        plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY, size=11),
        margin=dict(l=50, r=20, t=45, b=40),
        height=height,
        xaxis=dict(gridcolor=GRID_COLOR, showline=False, zeroline=False),
        yaxis=dict(gridcolor=GRID_COLOR, showline=False, zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
    )


def chart_usdinr(hist: pd.DataFrame) -> go.Figure:
    """USD/INR historical trend with a shaded band."""
    s = hist["USDINR"].dropna()
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=s.index, y=s.values,
        mode="lines", name="USD/INR",
        line=dict(color=ACCENT_1, width=2),
        fill="tozeroy",
        fillcolor="rgba(0,200,255,0.07)",
    ))

    # 5-day moving average
    ma5 = s.rolling(5).mean()
    fig.add_trace(go.Scatter(
        x=ma5.index, y=ma5.values,
        mode="lines", name="5D MA",
        line=dict(color=ACCENT_4, width=1.2, dash="dot"),
    ))

    fig.update_layout(**_base_layout("USD / INR Spot Rate", height=280))
    fig.update_yaxes(tickprefix="₹ ")
    return fig


def chart_dxy(hist: pd.DataFrame) -> go.Figure:
    """DXY trend chart."""
    s = hist["DXY"].dropna()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=s.index, y=s.values,
        mode="lines", name="DXY",
        line=dict(color=ACCENT_4, width=2),
    ))
    fig.update_layout(**_base_layout("DXY — US Dollar Index", height=280))
    return fig


def chart_brent(hist: pd.DataFrame) -> go.Figure:
    """Brent crude trend chart."""
    s = hist["Brent"].dropna()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=s.index, y=s.values,
        mode="lines", name="Brent",
        line=dict(color=ACCENT_3, width=2),
        fill="tozeroy",
        fillcolor="rgba(255,123,94,0.06)",
    ))
    fig.update_layout(**_base_layout("Brent Crude (USD/bbl)", height=280))
    fig.update_yaxes(tickprefix="$ ")
    return fig


def chart_nifty(
    df,
    title="Nifty 50",
    line_color="#00E5A8",
    fill_color="rgba(0,229,168,0.15)"
) -> go.Figure:

    """
    Institutional-style equity index chart.
    """

    # =================================================
    # SAFE SERIES EXTRACTION
    # =================================================

    s = df.iloc[:, 0].dropna()

    # Convert safely to numeric
    s = pd.to_numeric(s, errors="coerce")

    s = s.dropna()

    # =================================================
    # TREND DETECTION
    # =================================================

    latest_value = float(s.iloc[-1])

    start_value = float(s.iloc[0])

    trend_up = latest_value >= start_value

    # Auto bearish coloring if falling
    if not trend_up:

        line_color = "#FF5B6E"

        fill_color = "rgba(255,91,110,0.12)"

    # =================================================
    # FIGURE
    # =================================================

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=s.index,

            y=s.values,

            mode="lines",

            name=title,

            line=dict(
                color=line_color,
                width=4,
                shape="spline",
                smoothing=1.15
            ),

            fill="tozeroy",

            fillcolor=fill_color,

            hovertemplate=
        "<b>%{x}</b><br>" +
        title + ": %{y:,.0f}" +
        "<extra></extra>"
        )
    )

    # =================================================
    # LAYOUT
    # =================================================

    fig.update_layout(

        title=dict(
            text=title,
            font=dict(
                size=22,
                color=TEXT_COLOR,
                family=FONT_FAMILY
            ),
            x=0.02
        ),

        template="plotly_dark",

        height=380,

        paper_bgcolor=PAPER_COLOR,

        plot_bgcolor=BG_COLOR,

        hovermode="x unified",

        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        ),

        font=dict(
            family=FONT_FAMILY,
            size=12,
            color=TEXT_COLOR
        ),

        showlegend=False
    )

    # =================================================
    # X AXIS
    # =================================================

    fig.update_xaxes(

        showgrid=False,

        zeroline=False,

        showline=False,

        tickfont=dict(
            size=11
        )
    )

    # =================================================
    # Y AXIS
    # =================================================

    fig.update_yaxes(

        showgrid=True,

        gridcolor="rgba(255,255,255,0.06)",

        zeroline=False,

        tickfont=dict(
            size=11
        ),

        tickformat=",",

        separatethousands=True
    )

    return fig


def chart_liquidity_score(score: float, history: list[float] | None = None) -> go.Figure:
    """Gauge-style indicator for liquidity score."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        number=dict(font=dict(size=36, color=ACCENT_1, family=FONT_FAMILY)),
        delta=dict(reference=50, valueformat=".1f"),
        gauge=dict(
            axis=dict(range=[0, 100], tickfont=dict(color=TEXT_COLOR, size=10)),
            bar=dict(color=ACCENT_1, thickness=0.25),
            bgcolor=BG_COLOR,
            steps=[
                dict(range=[0,   30], color="#3d1010"),
                dict(range=[30,  50], color="#3d2e0a"),
                dict(range=[50,  70], color="#0a2e2a"),
                dict(range=[70, 100], color="#0a3d2e"),
            ],
            threshold=dict(line=dict(color=ACCENT_4, width=2), thickness=0.75, value=50),
        ),
        title=dict(text="Liquidity Score", font=dict(color=TEXT_COLOR, size=13, family=FONT_FAMILY)),
    ))
    fig.update_layout(
        paper_bgcolor=PAPER_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY),
        margin=dict(l=30, r=30, t=50, b=30),
        height=260,
    )
    return fig


def chart_inr_stress_score(score: float) -> go.Figure:
    """Gauge for INR stress score."""
    # Pick color based on severity
    if score < 30:
        bar_color = ACCENT_2
    elif score < 55:
        bar_color = ACCENT_4
    elif score < 75:
        bar_color = ACCENT_3
    else:
        bar_color = "#ff2b2b"

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number=dict(font=dict(size=36, color=bar_color, family=FONT_FAMILY)),
        gauge=dict(
            axis=dict(range=[0, 100], tickfont=dict(color=TEXT_COLOR, size=10)),
            bar=dict(color=bar_color, thickness=0.25),
            bgcolor=BG_COLOR,
            steps=[
                dict(range=[0,  30], color="#0a2e1a"),
                dict(range=[30, 55], color="#3d3000"),
                dict(range=[55, 75], color="#3d1a00"),
                dict(range=[75,100], color="#3d0000"),
            ],
        ),
        title=dict(text="INR Stress Score", font=dict(color=TEXT_COLOR, size=13, family=FONT_FAMILY)),
    ))
    fig.update_layout(
        paper_bgcolor=PAPER_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY),
        margin=dict(l=30, r=30, t=50, b=30),
        height=260,
    )
    return fig

def chart_rbi_liquidity_corridor(
    injection_df: pd.DataFrame,
    absorption_df: pd.DataFrame
) -> go.Figure:

    """
    Institutional-style RBI liquidity corridor chart.
    Separates injections vs absorptions.
    """

    fig = make_subplots(
        rows=1,
        cols=2,

        subplot_titles=(
            "Liquidity Injection",
            "Liquidity Absorption"
        ),

        horizontal_spacing=0.15
    )

    # =========================================================
    # INJECTION SIDE
    # =========================================================

    fig.add_trace(

        go.Bar(

            y=injection_df["Operation"],

            x=injection_df["Value"] / 1000,

            orientation="h",

            marker=dict(
                color="#00C8FF"
            ),

            text=[
                f"₹{v/1000:,.0f}K Cr"
                for v in injection_df["Value"]
            ],

            textposition="outside",

            textfont=dict(
                size=10,
                color=TEXT_COLOR
            ),

            hovertemplate=
            "<b>%{y}</b><br>" +
            "Injection: ₹%{x:,.0f}K Cr" +
            "<extra></extra>"

        ),

        row=1,
        col=1
    )

    # =========================================================
    # ABSORPTION SIDE
    # =========================================================

    fig.add_trace(

        go.Bar(

            y=absorption_df["Operation"],

            x=absorption_df["Value"].abs() / 1000,

            orientation="h",

            marker=dict(
                color="#FF7B5E"
            ),

            text=[
                f"₹{abs(v)/1000:,.0f}K Cr"
                for v in absorption_df["Value"]
            ],

            textposition="outside",

            textfont=dict(
                size=10,
                color=TEXT_COLOR
            ),

            hovertemplate=
            "<b>%{y}</b><br>" +
            "Absorption: ₹%{x:,.0f}K Cr" +
            "<extra></extra>"

        ),

        row=1,
        col=2
    )

    fig.update_layout(

        title=dict(
            text="RBI Liquidity Corridor",
            font=dict(
                size=16,
                color=TEXT_COLOR,
                family=FONT_FAMILY
            ),
            x=0.02
        ),

        template="plotly_dark",

        paper_bgcolor=PAPER_COLOR,

        plot_bgcolor=BG_COLOR,

        font=dict(
            color=TEXT_COLOR,
            family=FONT_FAMILY,
            size=11
        ),

        margin=dict(
            l=30,
            r=30,
            t=60,
            b=30
        ),

        height=420,

        showlegend=False
    )

    fig.update_xaxes(
        title="₹ '000 Crore",
        gridcolor=GRID_COLOR
    )

    fig.update_yaxes(
        gridcolor=GRID_COLOR
    )

    return fig


# =============================================================================
# YEARLY LIQUIDITY OVERVIEW
# =============================================================================

def chart_yearly_liquidity_overview(
    df: pd.DataFrame
) -> go.Figure:

    """
    12M RBI liquidity overview.
    """

    hist = df.copy()

    # =========================================================
    # INJECTIONS
    # =========================================================

    hist["total_injection"] = (

        hist.get("repo", 0)

        + hist.get("vrr", 0)

        + hist.get("omo_purchase", 0)

    )

    # =========================================================
    # ABSORPTIONS
    # =========================================================

    hist["total_absorption"] = (

        hist.get("reverse_repo", 0)

        + hist.get("vrrr", 0)

        + hist.get("sdf", 0)

        + hist.get("omo_sale", 0)

    )

    fig = go.Figure()

    # ---------------------------------------------------------
    # INJECTION
    # ---------------------------------------------------------

    fig.add_trace(

        go.Scatter(

            x=hist.index,

            y=hist["total_injection"],

            mode="lines",

            fill="tozeroy",

            name="Injection",

            line=dict(
                color="#00C8FF",
                width=2
            )

        )

    )

    # ---------------------------------------------------------
    # ABSORPTION
    # ---------------------------------------------------------

    fig.add_trace(

        go.Scatter(

            x=hist.index,

            y=-hist["total_absorption"],

            mode="lines",

            fill="tozeroy",

            name="Absorption",

            line=dict(
                color="#FF7B5E",
                width=2
            )

        )

    )

    # ---------------------------------------------------------
    # NET LIQUIDITY
    # ---------------------------------------------------------

    fig.add_trace(

        go.Scatter(

            x=hist.index,

            y=hist["net_liquidity"],

            mode="lines",

            name="Net Liquidity",

            line=dict(
                color="#FFFFFF",
                width=3
            )

        )

    )

    fig.update_layout(

        title=dict(
            text="12-Month RBI Liquidity Overview",
            x=0.02
        ),

        template="plotly_dark",

        paper_bgcolor=PAPER_COLOR,

        plot_bgcolor=BG_COLOR,

        font=dict(
            family=FONT_FAMILY,
            color=TEXT_COLOR
        ),

        height=420,

        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        ),

        legend=dict(
            orientation="h",
            y=1.08
        )

    )

    fig.update_yaxes(
        title="₹ Crore",
        gridcolor=GRID_COLOR
    )

    fig.update_xaxes(
        gridcolor=GRID_COLOR
    )

    return fig
    """
    Institutional-style RBI liquidity corridor chart.
    Separates injections vs absorptions.
    """

    fig = make_subplots(
        rows=1,
        cols=2,

        subplot_titles=(
            "Liquidity Injection",
            "Liquidity Absorption"
        ),

        horizontal_spacing=0.15
    )

    # =========================================================
    # INJECTION SIDE
    # =========================================================

    fig.add_trace(

        go.Bar(

            y=injection_df["Operation"],

            x=injection_df["Value"] / 1000,

            orientation="h",

            marker=dict(
                color="#00C8FF"
            ),

            text=[
                f"₹{v/1000:,.0f}K Cr"
                for v in injection_df["Value"]
            ],

            textposition="outside",

            textfont=dict(
                size=10,
                color=TEXT_COLOR
            ),

            hovertemplate=
            "<b>%{y}</b><br>" +
            "Injection: ₹%{x:,.0f}K Cr" +
            "<extra></extra>"

        ),

        row=1,
        col=1
    )

    # =========================================================
    # ABSORPTION SIDE
    # =========================================================

    fig.add_trace(

        go.Bar(

            y=absorption_df["Operation"],

            x=absorption_df["Value"].abs() / 1000,

            orientation="h",

            marker=dict(
                color="#FF7B5E"
            ),

            text=[
                f"₹{abs(v)/1000:,.0f}K Cr"
                for v in absorption_df["Value"]
            ],

            textposition="outside",

            textfont=dict(
                size=10,
                color=TEXT_COLOR
            ),

            hovertemplate=
            "<b>%{y}</b><br>" +
            "Absorption: ₹%{x:,.0f}K Cr" +
            "<extra></extra>"

        ),

        row=1,
        col=2
    )

    # =========================================================
    # LAYOUT
    # =========================================================

    fig.update_layout(

        title=dict(
            text="RBI Liquidity Corridor",
            font=dict(
                size=16,
                color=TEXT_COLOR,
                family=FONT_FAMILY
            ),
            x=0.02
        ),

        template="plotly_dark",

        paper_bgcolor=PAPER_COLOR,

        plot_bgcolor=BG_COLOR,

        font=dict(
            color=TEXT_COLOR,
            family=FONT_FAMILY,
            size=11
        ),

        margin=dict(
            l=30,
            r=30,
            t=60,
            b=30
        ),

        height=420,

        showlegend=False
    )

    fig.update_xaxes(
        title="₹ '000 Crore",
        gridcolor=GRID_COLOR
    )

    fig.update_yaxes(
        gridcolor=GRID_COLOR
    )

    return fig


def chart_net_liquidity_trend(hist_df: pd.DataFrame) -> go.Figure:
    """Area chart of net system liquidity over time."""
    s = hist_df["net_liquidity"] / 1000   # '000 Cr
    colors = [ACCENT_2 if v >= 0 else ACCENT_3 for v in s]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=s.index, y=s.values,
        name="Net Liquidity",
        marker_color=[ACCENT_2 if v >= 0 else ACCENT_3 for v in s.values],
    ))
    fig.add_hline(y=0, line_color=TEXT_COLOR, line_width=1, opacity=0.4)
    fig.update_layout(**_base_layout("Net System Liquidity Trend (₹ '000 Crore)", height=300))
    return fig


def chart_inr_component_radar(component_scores: dict) -> go.Figure:
    """Radar chart showing INR stress component breakdown."""
    labels = {
        "dxy":    "DXY Pressure",
        "brent":  "Oil Pressure",
        "usdinr": "INR Level",
        "yield":  "Yield Stress",
    }
    cats = [labels[k] for k in component_scores]
    vals = [component_scores[k] for k in component_scores]
    cats.append(cats[0])
    vals.append(vals[0])

    fig = go.Figure(go.Scatterpolar(
        r=vals, theta=cats,
        fill="toself",
        fillcolor="rgba(255,123,94,0.15)",
        line=dict(color=ACCENT_3, width=2),
        name="INR Stress Components",
    ))
    fig.update_layout(
        polar=dict(
            bgcolor=BG_COLOR,
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=GRID_COLOR, color=TEXT_COLOR),
            angularaxis=dict(gridcolor=GRID_COLOR, color=TEXT_COLOR),
        ),
        paper_bgcolor=PAPER_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY, size=11),
        margin=dict(l=50, r=50, t=50, b=50),
        height=300,
        title=dict(text="INR Stress Decomposition", font=dict(size=13, color=TEXT_COLOR), x=0.02),
        showlegend=False,
    )
    return fig
