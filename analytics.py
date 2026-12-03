"""
analytics.py - Data Processing, KPIs, and Plotly Visualizations for FoodWise

Uses Pandas and NumPy to compute genuine food preparation, waste, and
donation impact metrics, and generates 6 interactive Plotly visualizations.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Consistent FoodWise color palette (Green, Teal, Neutral, Warm Amber/Coral)
COLOR_PREPARED = "#1B7A43"
COLOR_CONSUMED = "#2E86AB"
COLOR_WASTED = "#D9534F"
COLOR_DONATED = "#16A34A"
COLOR_AVAILABLE = "#F59E0B"
CATEGORY_COLORS = {
    "Rice": "#1B7A43",
    "Vegetables": "#27AE60",
    "Bread": "#D97706",
    "Dairy": "#2E86AB",
    "Other": "#64748B",
}

PLOTLY_LAYOUT_DEFAULTS = dict(
    template="plotly_white",
    font=dict(family="Inter, Segoe UI, sans-serif", color="#0F172A", size=12),
    title_font=dict(size=15, color="#0F172A"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=16, r=16, t=54, b=24),
    height=370,
    hoverlabel=dict(bgcolor="#FFFFFF", font_size=12, font_color="#0F172A"),
)


def compute_kpis(food_df: pd.DataFrame, donations_df: pd.DataFrame) -> dict:
    """
    Compute core FoodWise KPIs from filtered food_records and donations DataFrames.
    Handles empty datasets gracefully without fabricating numbers.
    """
    if food_df is not None and not food_df.empty:
        total_prepared = float(np.sum(food_df["prepared_quantity"].to_numpy(dtype=float)))
        total_consumed = float(np.sum(food_df["consumed_quantity"].to_numpy(dtype=float)))
        total_wasted = float(np.sum(food_df["wasted_quantity"].to_numpy(dtype=float)))
        total_leftover = float(np.sum(food_df["leftover_quantity"].to_numpy(dtype=float)))
        waste_pct = (total_wasted / total_prepared * 100.0) if total_prepared > 0 else 0.0
        food_record_count = int(len(food_df))
    else:
        total_prepared = 0.0
        total_consumed = 0.0
        total_wasted = 0.0
        total_leftover = 0.0
        waste_pct = 0.0
        food_record_count = 0

    if donations_df is not None and not donations_df.empty:
        total_donations = int(len(donations_df))
        successful_mask = donations_df["status"].isin(["Claimed", "Completed"])
        available_mask = donations_df["status"] == "Available"
        expired_mask = donations_df["status"] == "Expired"

        total_donated_kg = float(
            np.sum(donations_df.loc[successful_mask, "quantity"].to_numpy(dtype=float))
        )
        available_surplus_kg = float(
            np.sum(donations_df.loc[available_mask, "quantity"].to_numpy(dtype=float))
        )
        successful_count = int(successful_mask.sum())
        expired_count = int(expired_mask.sum())
        donation_success_rate: Optional[float] = (
            (successful_count / total_donations) * 100.0 if total_donations > 0 else None
        )
    else:
        total_donations = 0
        total_donated_kg = 0.0
        available_surplus_kg = 0.0
        successful_count = 0
        expired_count = 0
        donation_success_rate = None

    return {
        "total_prepared": round(total_prepared, 2),
        "total_consumed": round(total_consumed, 2),
        "total_wasted": round(total_wasted, 2),
        "total_leftover": round(total_leftover, 2),
        "waste_percentage": round(waste_pct, 2),
        "food_record_count": food_record_count,
        "total_donated_kg": round(total_donated_kg, 2),
        "available_surplus_kg": round(available_surplus_kg, 2),
        "total_donations": total_donations,
        "successful_donations": successful_count,
        "expired_donations": expired_count,
        "donation_success_rate": (
            round(donation_success_rate, 2) if donation_success_rate is not None else None
        ),
    }


def chart_prepared_consumed_wasted(food_df: pd.DataFrame) -> Optional[go.Figure]:
    """1. Grouped bar chart showing food prepared, consumed, and wasted by category."""
    if food_df is None or food_df.empty:
        return None

    grouped = (
        food_df.groupby("category", as_index=False)[
            ["prepared_quantity", "consumed_quantity", "wasted_quantity"]
        ]
        .sum()
        .sort_values("prepared_quantity", ascending=False)
    )

    fig = go.Figure(
        data=[
            go.Bar(
                name="Prepared (kg)",
                x=grouped["category"],
                y=grouped["prepared_quantity"],
                marker_color=COLOR_PREPARED,
                text=grouped["prepared_quantity"].round(1),
                textposition="outside",
            ),
            go.Bar(
                name="Consumed (kg)",
                x=grouped["category"],
                y=grouped["consumed_quantity"],
                marker_color=COLOR_CONSUMED,
                text=grouped["consumed_quantity"].round(1),
                textposition="outside",
            ),
            go.Bar(
                name="Wasted (kg)",
                x=grouped["category"],
                y=grouped["wasted_quantity"],
                marker_color=COLOR_WASTED,
                text=grouped["wasted_quantity"].round(1),
                textposition="outside",
            ),
        ]
    )
    fig.update_layout(
        title="Food Prepared, Consumed, and Wasted by Category",
        barmode="group",
        xaxis_title="Food Category",
        yaxis_title="Quantity (kg)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        **PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def chart_daily_waste_trend(food_df: pd.DataFrame) -> Optional[go.Figure]:
    """2. Line chart showing daily food waste trends over time."""
    if food_df is None or food_df.empty:
        return None

    daily = (
        food_df.groupby("date", as_index=False)[["wasted_quantity", "prepared_quantity"]]
        .sum()
        .sort_values("date")
    )
    daily["waste_pct"] = np.where(
        daily["prepared_quantity"] > 0,
        (daily["wasted_quantity"] / daily["prepared_quantity"]) * 100.0,
        0.0,
    )

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["wasted_quantity"],
            mode="lines+markers",
            name="Daily Waste (kg)",
            line=dict(color=COLOR_WASTED, width=3),
            marker=dict(size=8, color=COLOR_WASTED),
            fill="tozeroy",
            fillcolor="rgba(217, 83, 79, 0.12)",
            customdata=np.stack([daily["prepared_quantity"], daily["waste_pct"]], axis=-1),
            hovertemplate=(
                "<b>Date:</b> %{x}<br>"
                "<b>Wasted:</b> %{y:.2f} kg<br>"
                "<b>Prepared:</b> %{customdata[0]:.2f} kg<br>"
                "<b>Waste %:</b> %{customdata[1]:.1f}%<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        title="Daily Food Waste Trend",
        xaxis_title="Date",
        yaxis_title="Food Wasted (kg)",
        **PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def chart_waste_by_category(food_df: pd.DataFrame) -> Optional[go.Figure]:
    """3. Pie chart showing waste distribution by food category."""
    if food_df is None or food_df.empty:
        return None

    cat_waste = food_df.groupby("category", as_index=False)["wasted_quantity"].sum()
    cat_waste = cat_waste[cat_waste["wasted_quantity"] > 0]
    if cat_waste.empty:
        return None

    fig = px.pie(
        cat_waste,
        names="category",
        values="wasted_quantity",
        title="Waste Distribution by Food Category",
        color="category",
        color_discrete_map=CATEGORY_COLORS,
        hole=0.42,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="<b>%{label}</b><br>Wasted: %{value:.2f} kg (%{percent})<extra></extra>",
    )
    fig.update_layout(**PLOTLY_LAYOUT_DEFAULTS)
    return fig


def chart_top_wasted_items(food_df: pd.DataFrame, top_n: int = 8) -> Optional[go.Figure]:
    """4. Bar chart showing the most frequently / heavily wasted food items."""
    if food_df is None or food_df.empty:
        return None

    wasted_only = food_df[food_df["wasted_quantity"] > 0]
    if wasted_only.empty:
        return None

    item_stats = (
        wasted_only.groupby("food_name", as_index=False)
        .agg(
            total_wasted_kg=("wasted_quantity", "sum"),
            waste_incidents=("id", "count"),
        )
        .sort_values(["total_wasted_kg", "waste_incidents"], ascending=[False, False])
        .head(top_n)
    )

    # Sort ascending for horizontal bar chart so highest appears at top
    item_stats = item_stats.sort_values("total_wasted_kg", ascending=True)

    fig = go.Figure(
        go.Bar(
            x=item_stats["total_wasted_kg"],
            y=item_stats["food_name"],
            orientation="h",
            marker_color="#C0392B",
            text=item_stats.apply(
                lambda r: f"{r['total_wasted_kg']:.1f} kg ({int(r['waste_incidents'])}x)",
                axis=1,
            ),
            textposition="outside",
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Total Wasted: %{x:.2f} kg<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        title=f"Top {len(item_stats)} Most Wasted Food Items",
        xaxis_title="Total Quantity Wasted (kg)",
        yaxis_title="",
        **PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def chart_donated_vs_wasted(
    food_df: pd.DataFrame, donations_df: pd.DataFrame
) -> Optional[go.Figure]:
    """5. Comparative bar chart showing Donated (Claimed/Completed), Available Surplus, and Wasted food."""
    kpis = compute_kpis(food_df, donations_df)
    if (
        kpis["total_wasted"] == 0
        and kpis["total_donated_kg"] == 0
        and kpis["available_surplus_kg"] == 0
    ):
        return None

    labels = [
        "Donated (Claimed & Completed)",
        "Available Surplus Listed",
        "Food Wasted",
    ]
    values = [
        kpis["total_donated_kg"],
        kpis["available_surplus_kg"],
        kpis["total_wasted"],
    ]
    colors = [COLOR_DONATED, COLOR_AVAILABLE, COLOR_WASTED]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            marker_color=colors,
            text=[f"{v:.2f} kg" for v in values],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Quantity: %{y:.2f} kg<extra></extra>",
        )
    )
    fig.update_layout(
        title="Donated vs. Available Surplus vs. Wasted Food",
        xaxis_title="",
        yaxis_title="Quantity (kg)",
        **PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig


def chart_monthly_waste_comparison(food_df: pd.DataFrame) -> Optional[go.Figure]:
    """6. Monthly food waste comparison bar chart."""
    if food_df is None or food_df.empty:
        return None

    temp = food_df.copy()
    temp["month"] = pd.to_datetime(temp["date"]).dt.strftime("%Y-%m")
    monthly = (
        temp.groupby("month", as_index=False)[
            ["prepared_quantity", "consumed_quantity", "wasted_quantity"]
        ]
        .sum()
        .sort_values("month")
    )
    monthly["waste_pct"] = np.where(
        monthly["prepared_quantity"] > 0,
        (monthly["wasted_quantity"] / monthly["prepared_quantity"]) * 100.0,
        0.0,
    )

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Prepared (kg)",
            x=monthly["month"],
            y=monthly["prepared_quantity"],
            marker_color="#A7F3D0",
            text=monthly["prepared_quantity"].round(1),
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Wasted (kg)",
            x=monthly["month"],
            y=monthly["wasted_quantity"],
            marker_color=COLOR_WASTED,
            text=monthly.apply(
                lambda r: f"{r['wasted_quantity']:.1f} kg ({r['waste_pct']:.1f}%)",
                axis=1,
            ),
            textposition="outside",
        )
    )
    fig.update_layout(
        title="Monthly Food Waste Comparison",
        barmode="group",
        xaxis_title="Month (YYYY-MM)",
        yaxis_title="Quantity (kg)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        **PLOTLY_LAYOUT_DEFAULTS,
    )
    return fig
