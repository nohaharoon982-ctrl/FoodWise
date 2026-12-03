"""
prediction.py - Simple Moving Average Surplus Prediction for FoodWise

Provides a transparent, beginner-friendly statistical baseline estimate of
next-day surplus/leftover food using a 7-day Simple Moving Average (SMA).
Clearly communicates when historical data is insufficient.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go


DEFAULT_WINDOW_DAYS = 7


def estimate_next_day_surplus(
    food_df: pd.DataFrame, window_days: int = DEFAULT_WINDOW_DAYS
) -> dict:
    """
    Aggregate daily leftover food (Prepared - Consumed) and compute a
    Simple Moving Average over the last `window_days` recorded days.

    Returns a dictionary with status, metrics, and daily DataFrame for plotting.
    """
    if food_df is None or food_df.empty:
        return {
            "has_sufficient_data": False,
            "recorded_days": 0,
            "required_days": window_days,
            "message": (
                f"No food tracking records found in the selected scope. "
                f"At least {window_days} distinct recorded days are required to compute a {window_days}-day moving average."
            ),
            "daily_df": pd.DataFrame(),
        }

    daily = (
        food_df.groupby("date", as_index=False)[
            ["prepared_quantity", "consumed_quantity", "leftover_quantity", "wasted_quantity"]
        ]
        .sum()
        .sort_values("date")
        .reset_index(drop=True)
    )

    recorded_days = len(daily)
    if recorded_days < window_days:
        return {
            "has_sufficient_data": False,
            "recorded_days": recorded_days,
            "required_days": window_days,
            "message": (
                f"Insufficient historical data: found {recorded_days} distinct recorded day(s), "
                f"but at least {window_days} distinct recorded days are needed for a reliable "
                f"{window_days}-day Simple Moving Average estimate."
            ),
            "daily_df": daily,
        }

    # Rolling moving average across recorded days
    daily["moving_avg"] = daily["leftover_quantity"].rolling(window=window_days).mean()

    recent_window = daily["leftover_quantity"].tail(window_days).to_numpy(dtype=float)
    estimated_surplus = float(np.mean(recent_window))
    std_dev = float(np.std(recent_window, ddof=1)) if window_days > 1 else 0.0
    min_recent = float(np.min(recent_window))
    max_recent = float(np.max(recent_window))

    last_date = pd.to_datetime(daily["date"].iloc[-1]).date()
    next_date_str = (last_date + timedelta(days=1)).strftime("%Y-%m-%d")

    return {
        "has_sufficient_data": True,
        "recorded_days": recorded_days,
        "required_days": window_days,
        "estimated_surplus_kg": round(estimated_surplus, 2),
        "std_dev_kg": round(std_dev, 2),
        "min_recent_kg": round(min_recent, 2),
        "max_recent_kg": round(max_recent, 2),
        "last_recorded_date": daily["date"].iloc[-1],
        "next_date": next_date_str,
        "window_values": [round(float(v), 2) for v in recent_window],
        "window_dates": daily["date"].tail(window_days).tolist(),
        "daily_df": daily,
        "message": "Statistical baseline estimate generated successfully.",
    }


def chart_surplus_prediction(prediction_result: dict) -> Optional[go.Figure]:
    """
    Build a Plotly line chart comparing historical daily leftover quantities,
    the rolling moving average, and the next-day estimated surplus value.
    """
    if not prediction_result.get("has_sufficient_data"):
        return None

    daily = prediction_result["daily_df"]
    next_date = prediction_result["next_date"]
    estimate = prediction_result["estimated_surplus_kg"]
    window_days = prediction_result["required_days"]

    fig = go.Figure()

    # Historical daily leftover
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["leftover_quantity"],
            mode="lines+markers",
            name="Historical Daily Leftover (kg)",
            line=dict(color="#1B7A43", width=2.5),
            marker=dict(size=7, color="#1B7A43"),
            hovertemplate="<b>Date:</b> %{x}<br><b>Leftover:</b> %{y:.2f} kg<extra></extra>",
        )
    )

    # Rolling Moving Average line
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["moving_avg"],
            mode="lines",
            name=f"{window_days}-Day Moving Average",
            line=dict(color="#2E86AB", width=2.5, dash="dot"),
            hovertemplate="<b>Date:</b> %{x}<br><b>7-Day SMA:</b> %{y:.2f} kg<extra></extra>",
        )
    )

    # Connector line to next-day estimate
    fig.add_trace(
        go.Scatter(
            x=[daily["date"].iloc[-1], next_date],
            y=[daily["leftover_quantity"].iloc[-1], estimate],
            mode="lines",
            name="Baseline Projection",
            line=dict(color="#D97706", width=2, dash="dash"),
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Estimated next-day marker
    fig.add_trace(
        go.Scatter(
            x=[next_date],
            y=[estimate],
            mode="markers+text",
            name="Next-Day Estimate (SMA)",
            marker=dict(size=14, color="#D97706", symbol="diamond", line=dict(width=2, color="#FFFFFF")),
            text=[f"{estimate:.2f} kg"],
            textposition="top center",
            hovertemplate=(
                f"<b>Estimated Next Day ({next_date}):</b><br>"
                f"<b>Baseline Surplus:</b> {estimate:.2f} kg<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=f"Historical Daily Leftover vs. {window_days}-Day Moving Average Estimate",
        title_font=dict(size=15, color="#0F172A"),
        template="plotly_white",
        xaxis_title="Date",
        yaxis_title="Leftover / Surplus Quantity (kg)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#0F172A", size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=16, r=16, t=60, b=24),
        height=400,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="#EEF2F6"),
    )
    return fig
