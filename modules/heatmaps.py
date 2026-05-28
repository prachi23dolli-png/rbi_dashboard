"""
heatmaps.py
-----------
Institutional-style Plotly heatmap factory.
Covers: sector sensitivity, macro pressure, liquidity regime, INR stress components.
"""

import plotly.graph_objects as go
import plotly.figure_factory as ff
import pandas as pd
import numpy as np

# ── Shared palette ───────────────────────────────────────────────────────────
BG_COLOR    = "#0a0e17"
PAPER_COLOR = "#0f1623"
GRID_COLOR  = "#1e2a3a"
TEXT_COLOR  = "#c8d6e8"
FONT_FAMILY = "IBM Plex Mono, Courier New, monospace"

# Bloomberg-style diverging colorscale: deep red → white → deep teal
DIVERG_SCALE = [
    [0.0,  "#8b0000"],
    [0.2,  "#cc3300"],
    [0.35, "#ff7b5e"],
    [0.5,  "#1e2a3a"],
    [0.65, "#4dd9ac"],
    [0.8,  "#00c8a0"],
    [1.0,  "#005f46"],
]

# Sequential green (good) scale
SEQ_GREEN = [
    [0.0, "#1a0a0a"],
    [0.3, "#3d1010"],
    [0.6, "#ff7b5e"],
    [0.8, "#f0c040"],
    [1.0, "#00e5a0"],
]


def _base_layout(title: str, height: int = 400) -> dict:
    return dict(
        title=dict(text=title, font=dict(size=12, color=TEXT_COLOR, family=FONT_FAMILY), x=0.02),
        paper_bgcolor=PAPER_COLOR,
        plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY, size=10),
        margin=dict(l=90, r=20, t=50, b=60),
        height=height,
    )


def heatmap_sector_sensitivity(sens_df: pd.DataFrame) -> go.Figure:
    """
    Heatmap of raw sector × macro-factor sensitivity coefficients.
    Diverging color: green = positive sensitivity, red = negative.
    """
    z = sens_df.values.tolist()
    x = list(sens_df.columns)
    y = list(sens_df.index)

    text = [[str(int(v)) for v in row] for row in sens_df.values]

    fig = go.Figure(go.Heatmap(
        z=z, x=x, y=y,
        colorscale=DIVERG_SCALE,
        zmid=0, zmin=-2, zmax=2,
        text=text,
        texttemplate="%{text}",
        textfont=dict(size=11, family=FONT_FAMILY),
        showscale=True,
        colorbar=dict(
            title=dict(text="Sensitivity", font=dict(size=10, color=TEXT_COLOR)),
            tickfont=dict(color=TEXT_COLOR, size=9),
            bgcolor=PAPER_COLOR,
            bordercolor=GRID_COLOR,
            len=0.8,
        ),
        hovertemplate="<b>%{y}</b><br>%{x}: %{z:.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Sector Macro Sensitivity Matrix", height=380))
    fig.update_xaxes(side="bottom", tickangle=-20)
    return fig


def heatmap_sector_outlook(outlook_df: pd.DataFrame) -> go.Figure:
    """
    Single-column heatmap of current sector macro outlook scores.
    """
    sectors = list(outlook_df["Sector"])
    scores  = list(outlook_df["Score"])

    # Normalise scores to 0–1 for colorscale
    norm = [(s + 2) / 4 for s in scores]

    fig = go.Figure(go.Heatmap(
        z=[[s] for s in scores],
        x=["Macro View"],
        y=sectors,
        colorscale=DIVERG_SCALE,
        zmid=0, zmin=-2, zmax=2,
        text=[[v] for v in outlook_df["Macro View"].tolist()],
        texttemplate="%{text}",
        textfont=dict(size=10, family=FONT_FAMILY),
        showscale=False,
        hovertemplate="<b>%{y}</b><br>Score: %{z:.2f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Current Sector Macro Outlook", height=380))
    return fig


def heatmap_macro_pressure(
    inr_stress: float,
    liquidity_score: float,
    gsec_bond_stress: float,
    squeeze_score: float,
    fii_flow_score: float,
    reserve_score: float,
    carry_score: float,
    rate_hike_prob: float,
) -> go.Figure:
    """
    Macro pressure heatmap — single-row summary of all macro stress indicators.
    Red = stress, Green = supportive.
    """
    labels = [
        "INR Stress", "Liquidity", "Bond Stress",
        "Squeeze Risk", "FII Flows", "FX Reserves",
        "Carry", "Rate Hike Risk",
    ]

    # Convert all to 0–100 stress scale (higher = more stress)
    stress_vals = [
        inr_stress,
        100 - liquidity_score,
        gsec_bond_stress,
        squeeze_score,
        100 - fii_flow_score,
        100 - reserve_score,
        100 - carry_score,
        rate_hike_prob,
    ]

    z = [stress_vals]   # single row

    text_vals = [[f"{v:.0f}" for v in stress_vals]]

    fig = go.Figure(go.Heatmap(
        z=z,
        x=labels,
        y=["Stress Level"],
        colorscale=SEQ_GREEN,
        zmin=0, zmax=100,
        text=text_vals,
        texttemplate="%{text}",
        textfont=dict(size=12, family=FONT_FAMILY, color="#ffffff"),
        showscale=True,
        colorbar=dict(
            title=dict(text="Stress →", font=dict(size=10, color=TEXT_COLOR)),
            tickfont=dict(color=TEXT_COLOR, size=9),
            bgcolor=PAPER_COLOR,
            bordercolor=GRID_COLOR,
        ),
        hovertemplate="<b>%{x}</b><br>Stress: %{z:.0f}/100<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Macro Pressure Dashboard (0=Calm, 100=Max Stress)", height=180))
    fig.update_yaxes(showticklabels=False)
    return fig


def heatmap_inr_components(component_scores: dict) -> go.Figure:
    """
    Detailed INR stress component heatmap with annotations.
    """
    comp_labels = {
        "dxy":    "DXY Pressure",
        "brent":  "Oil Price Pressure",
        "usdinr": "USD/INR Level",
        "yield":  "Yield Stress",
    }

    keys   = list(component_scores.keys())
    labels = [comp_labels.get(k, k) for k in keys]
    vals   = [component_scores[k] for k in keys]

    fig = go.Figure(go.Heatmap(
        z=[[v] for v in vals],
        x=["Stress Score"],
        y=labels,
        colorscale=SEQ_GREEN,
        zmin=0, zmax=100,
        text=[[f"{v:.0f}"] for v in vals],
        texttemplate="%{text}",
        textfont=dict(size=13, family=FONT_FAMILY),
        showscale=False,
        hovertemplate="<b>%{y}</b><br>Score: %{z:.0f}/100<extra></extra>",
    ))
    fig.update_layout(**_base_layout("INR Stress Components", height=220))
    fig.update_xaxes(side="top")
    return fig


def heatmap_liquidity_regime_map(
    liquidity_score: float,
    squeeze_score: float,
    fii_flow_score: float,
    reserve_score: float,
) -> go.Figure:
    """
    2×2 liquidity regime map (system liquidity vs squeeze risk).
    """
    labels_x = ["System Liquidity", "FX Reserves"]
    labels_y = ["Squeeze Risk", "FII Flow"]

    # Arrange as 2×2 grid (stress-normalised: high = stressed)
    z = [
        [100 - liquidity_score, 100 - reserve_score],
        [squeeze_score,         100 - fii_flow_score],
    ]
    text = [
        [f"{z[0][0]:.0f}", f"{z[0][1]:.0f}"],
        [f"{z[1][0]:.0f}", f"{z[1][1]:.0f}"],
    ]

    fig = go.Figure(go.Heatmap(
        z=z, x=labels_x, y=labels_y,
        colorscale=SEQ_GREEN,
        zmin=0, zmax=100,
        text=text,
        texttemplate="%{text}",
        textfont=dict(size=18, family=FONT_FAMILY, color="#ffffff"),
        showscale=False,
        hovertemplate="<b>%{y} × %{x}</b><br>Stress: %{z:.0f}/100<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Liquidity Regime Map (Stress %)", height=200))
    return fig
# =====================================================
# SECTOR HEATMAP — Enhanced Dashboard Version
# =====================================================


def sector_heatmap(sector_scores_df, sector_outlook_df=None):
    """
    Institutional-grade sector sensitivity heatmap.
    Displays sector × macro-factor sensitivity coefficients
    with a diverging color scale (green = positive, red = negative).

    If sector_outlook_df is provided, sectors are ordered by
    overall outlook score (best at top).
    """
    df = sector_scores_df.copy()

    # Reorder rows by outlook score if available
    if sector_outlook_df is not None:
        ranked = sector_outlook_df.sort_values("Score", ascending=True)["Sector"].tolist()
        df = df.reindex([s for s in ranked if s in df.index])

    z = df.values.tolist()
    x = list(df.columns)
    y = list(df.index)

    text = [[str(int(v)) for v in row] for row in df.values]

    fig = go.Figure(go.Heatmap(
        z=z,
        x=x,
        y=y,
        colorscale=[
            [0.0,  "#8b0000"],
            [0.2,  "#cc3300"],
            [0.35, "#ff7b5e"],
            [0.5,  "#1e2a3a"],
            [0.65, "#4dd9ac"],
            [0.8,  "#00c8a0"],
            [1.0,  "#005f46"],
        ],
        zmin=-2,
        zmax=2,
        zmid=0,
        text=text,
        texttemplate="%{text}",
        textfont=dict(size=13, family=FONT_FAMILY, color="#ffffff"),
        showscale=True,
        colorbar=dict(
            title=dict(text="Sensitivity", font=dict(size=10, color=TEXT_COLOR)),
            tickfont=dict(color=TEXT_COLOR, size=9),
            bgcolor=PAPER_COLOR,
            bordercolor=GRID_COLOR,
            len=0.85,
            thickness=14,
            x=1.02,
        ),
        hoverongaps=False,
        hovertemplate="<b>%{y}</b><br>%{x}: %{z:+d}<extra></extra>",
    ))

    fig.update_layout(
        title=dict(
            text="Sector × Macro Factor Sensitivity Matrix",
            font=dict(size=12, color=TEXT_COLOR, family=FONT_FAMILY),
            x=0.02,
        ),
        paper_bgcolor=PAPER_COLOR,
        plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY, size=10),
        margin=dict(l=80, r=60, t=50, b=30),
        height=420,
        xaxis=dict(
            side="bottom",
            tickangle=-25,
            tickfont=dict(size=10, color=TEXT_COLOR),
            gridcolor=GRID_COLOR,
            zeroline=False,
        ),
        yaxis=dict(
            tickfont=dict(size=11, color=TEXT_COLOR),
            gridcolor=GRID_COLOR,
            zeroline=False,
        ),
    )

    # Add subtle annotation for scale
    fig.add_annotation(
        x=1.0, y=-0.12,
        xref="paper", yref="paper",
        text="−2 = Strongly Negative &nbsp;&nbsp;&nbsp; 0 = Neutral &nbsp;&nbsp;&nbsp; +2 = Strongly Positive",
        showarrow=False,
        font=dict(size=8, color="#5A738A", family=FONT_FAMILY),
    )

    return fig