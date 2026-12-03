"""
pages/5_Predictions.py - Surplus Food Prediction Page

Displays a prominent next-day surplus statistical estimate card,
interactive historical vs. predicted Plotly chart, and a clear explanation
of the 7-day Simple Moving Average methodology.
"""

from __future__ import annotations

import streamlit as st

from database import FOOD_CATEGORIES, get_food_records
from prediction import DEFAULT_WINDOW_DAYS, chart_surplus_prediction, estimate_next_day_surplus
from ui_utils import (
    render_data_scope_selector,
    render_page_header,
    setup_page,
)

role = setup_page(page_title="Predictions", page_icon="📈", active_nav="Predictions")

render_page_header(
    title="Surplus Food Predictions",
    subtitle="Transparent statistical baseline estimating next-day leftover food using a 7-day Simple Moving Average.",
    eyebrow="Statistical Forecasting",
    role=role,
)

# Filters Card
with st.container(border=True):
    _, scope_code = render_data_scope_selector(key="pred_data_scope")
    selected_categories = st.multiselect(
        "Filter Categories for Forecast",
        options=FOOD_CATEGORIES,
        default=FOOD_CATEGORIES,
        key="pred_categories",
    )

if not selected_categories:
    st.warning("Select at least one food category to compute the surplus estimate.")
    st.stop()

food_df = get_food_records(categories=selected_categories, data_scope=scope_code)
pred = estimate_next_day_surplus(food_df, window_days=DEFAULT_WINDOW_DAYS)

if not pred["has_sufficient_data"]:
    st.warning(pred["message"])
else:
    # Prominent Statistic Card
    st.markdown(
        f"""
        <div class="fw-prediction-hero">
            <div class="fw-prediction-tag">
                Basic Statistical Estimate · {pred['required_days']}-Day Simple Moving Average (Not ML)
            </div>
            <div class="fw-prediction-number">
                {pred['estimated_surplus_kg']:.2f} kg
                <span style="font-size:1rem; font-weight:500; color:#475569;">
                    predicted surplus for {pred['next_date']}
                </span>
            </div>
            <div style="font-size:0.9rem; color:#334155; display:flex; gap:1.5rem; flex-wrap:wrap;">
                <span>📅 Based on last <strong>{pred['required_days']}</strong> of <strong>{pred['recorded_days']}</strong> recorded days</span>
                <span>📊 Recent range: <strong>{pred['min_recent_kg']:.2f} – {pred['max_recent_kg']:.2f} kg</strong></span>
                <span>📐 Std. Dev: <strong>±{pred['std_dev_kg']:.2f} kg</strong></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Chart Card
    with st.container(border=True):
        fig_pred = chart_surplus_prediction(pred)
        if fig_pred is not None:
            st.plotly_chart(fig_pred, width="stretch")

# Explanation Info Card
with st.container(border=True):
    st.markdown('<div class="fw-section-title">How does the 7-Day Moving Average work?</div>', unsafe_allow_html=True)
    c1, c2 = st.columns([1.4, 1])
    with c1:
        st.markdown(
            """
            1. **Daily Leftover Aggregation:** Records for each calendar date are summed to compute total daily leftover food:
               $$\\text{Daily Leftover}_t = \\text{Prepared}_t - \\text{Consumed}_t$$
            2. **7-Day Simple Moving Average (SMA):** We take the arithmetic mean of the most recent **7 recorded days**:
               $$\\text{Estimated Surplus} = \\frac{1}{7} \\sum_{i=1}^{7} \\text{Daily Leftover}_{t-i}$$
            3. **Transparency & Limitations:** This is a **basic statistical baseline**, not a machine learning model. It requires at least **7 distinct recorded days** to avoid distortion from a single unusual day and does not model holidays, events, or menu changes.
            """
        )
    with c2:
        if pred["has_sufficient_data"]:
            recent_table = (
                pred["daily_df"][["date", "prepared_quantity", "consumed_quantity", "leftover_quantity"]]
                .tail(DEFAULT_WINDOW_DAYS)
                .rename(
                    columns={
                        "date": "Date",
                        "prepared_quantity": "Prepared (kg)",
                        "consumed_quantity": "Consumed (kg)",
                        "leftover_quantity": "Leftover (kg)",
                    }
                )
            )
            st.caption(f"Last {DEFAULT_WINDOW_DAYS} Recorded Days Used in Calculation")
            st.dataframe(recent_table, width="stretch", hide_index=True)
        else:
            st.info(
                f"Currently {pred['recorded_days']} of {pred['required_days']} required recorded days available."
            )
