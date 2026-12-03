"""
pages/3_Analytics.py - Data Science Analytics Dashboard

Computes live KPIs and renders a clean 2-column grid of 6 interactive Plotly
visualizations with unified top date/category filters.
"""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from analytics import (
    chart_daily_waste_trend,
    chart_donated_vs_wasted,
    chart_monthly_waste_comparison,
    chart_prepared_consumed_wasted,
    chart_top_wasted_items,
    chart_waste_by_category,
    compute_kpis,
)
from database import DATE_FORMAT, FOOD_CATEGORIES, get_donations, get_food_records
from ui_utils import (
    render_data_scope_selector,
    render_kpi_card,
    render_page_header,
    setup_page,
)

role = setup_page(page_title="Analytics", page_icon="📊", active_nav="Analytics")

render_page_header(
    title="Waste & Redistribution Analytics",
    subtitle="Explore preparation efficiency, daily and monthly waste patterns, top wasted items, and donation impact.",
    eyebrow="Data Science Insights",
    role=role,
)

# Unified Filter Bar at Top
with st.container(border=True):
    _, scope_code = render_data_scope_selector(key="analytics_data_scope")
    f1, f2, f3 = st.columns([1.1, 1.1, 2.2])
    with f1:
        start_date = st.date_input(
            "Start Date",
            value=date.today() - timedelta(days=45),
            key="ana_start_date",
        )
    with f2:
        end_date = st.date_input(
            "End Date",
            value=date.today(),
            key="ana_end_date",
        )
    with f3:
        selected_categories = st.multiselect(
            "Food Categories",
            options=FOOD_CATEGORIES,
            default=FOOD_CATEGORIES,
            key="ana_categories",
        )

if start_date > end_date:
    st.error("'Start Date' must be on or before 'End Date'.")
    st.stop()

if not selected_categories:
    st.warning("Please select at least one food category to run analytics.")
    st.stop()

start_str = start_date.strftime(DATE_FORMAT)
end_str = end_date.strftime(DATE_FORMAT)

food_df = get_food_records(
    start_date=start_str,
    end_date=end_str,
    categories=selected_categories,
    data_scope=scope_code,
)
donations_df = get_donations(
    categories=selected_categories,
    data_scope=scope_code,
    start_date=start_str,
    end_date=end_str,
)

kpis = compute_kpis(food_df, donations_df)

# Compact 6-KPI Grid (2 rows of 3)
r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    st.markdown(
        render_kpi_card(
            "Total Food Prepared",
            f"{kpis['total_prepared']:.1f} kg",
            f"{kpis['food_record_count']} food record(s) in range",
            icon="🍲",
        ),
        unsafe_allow_html=True,
    )
with r1c2:
    st.markdown(
        render_kpi_card(
            "Total Food Consumed",
            f"{kpis['total_consumed']:.1f} kg",
            "Served and utilized",
            variant="info",
            icon="🍽️",
        ),
        unsafe_allow_html=True,
    )
with r1c3:
    st.markdown(
        render_kpi_card(
            "Total Food Wasted",
            f"{kpis['total_wasted']:.1f} kg",
            f"Total leftover: {kpis['total_leftover']:.1f} kg",
            variant="warn",
            icon="📉",
        ),
        unsafe_allow_html=True,
    )

st.write("")

r2c1, r2c2, r2c3 = st.columns(3)
with r2c1:
    waste_val = f"{kpis['waste_percentage']:.1f}%" if kpis["total_prepared"] > 0 else "N/A"
    st.markdown(
        render_kpi_card(
            "Food Waste Percentage",
            waste_val,
            "(Total Wasted / Total Prepared) × 100",
            variant="danger" if kpis["waste_percentage"] >= 15 else "warn",
            icon="⚖️",
        ),
        unsafe_allow_html=True,
    )
with r2c2:
    st.markdown(
        render_kpi_card(
            "Total Food Donated",
            f"{kpis['total_donated_kg']:.1f} kg",
            f"{kpis['successful_donations']} claimed/completed · {kpis['available_surplus_kg']:.1f} kg open",
            icon="🤝",
        ),
        unsafe_allow_html=True,
    )
with r2c3:
    success_val = (
        f"{kpis['donation_success_rate']:.1f}%"
        if kpis["donation_success_rate"] is not None
        else "N/A"
    )
    success_sub = (
        f"{kpis['successful_donations']} of {kpis['total_donations']} listing(s) claimed/completed"
        if kpis["total_donations"] > 0
        else "No donation listings in period"
    )
    st.markdown(
        render_kpi_card(
            "Donation Success Rate",
            success_val,
            success_sub,
            variant="info",
            icon="✅",
        ),
        unsafe_allow_html=True,
    )

st.write("")

# Clean 2-Column Chart Grid
if food_df.empty and donations_df.empty:
    st.info(
        "No records found for the selected date range, categories, and dataset scope. "
        "Add records in Food Tracking or widen your filters."
    )
else:
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        with st.container(border=True):
            fig1 = chart_prepared_consumed_wasted(food_df)
            if fig1 is not None:
                st.plotly_chart(fig1, width="stretch")
            else:
                st.info("No food preparation records available.")

    with col_g2:
        with st.container(border=True):
            fig2 = chart_daily_waste_trend(food_df)
            if fig2 is not None:
                st.plotly_chart(fig2, width="stretch")
            else:
                st.info("No daily food records available.")

    col_g3, col_g4 = st.columns(2)
    with col_g3:
        with st.container(border=True):
            fig3 = chart_waste_by_category(food_df)
            if fig3 is not None:
                st.plotly_chart(fig3, width="stretch")
            else:
                st.info("No non-zero waste data available for category distribution.")

    with col_g4:
        with st.container(border=True):
            fig4 = chart_top_wasted_items(food_df)
            if fig4 is not None:
                st.plotly_chart(fig4, width="stretch")
            else:
                st.info("No wasted food items recorded in the selected scope.")

    col_g5, col_g6 = st.columns(2)
    with col_g5:
        with st.container(border=True):
            fig5 = chart_donated_vs_wasted(food_df, donations_df)
            if fig5 is not None:
                st.plotly_chart(fig5, width="stretch")
            else:
                st.info("No donation or waste quantities available for comparison.")

    with col_g6:
        with st.container(border=True):
            fig6 = chart_monthly_waste_comparison(food_df)
            if fig6 is not None:
                st.plotly_chart(fig6, width="stretch")
            else:
                st.info("No food records available for monthly comparison.")

# Clean navigation link to dedicated Predictions page
with st.container(border=True):
    p_l, p_r = st.columns([3.2, 1.1])
    with p_l:
        st.markdown(
            "**Looking for Surplus Forecasting?** Open the dedicated **Predictions** page "
            "to inspect the 7-day Simple Moving Average estimate and historical leftover projection."
        )
    with p_r:
        try:
            st.page_link("pages/5_Predictions.py", label="📈 Open Predictions →", width="stretch")
        except st.errors.StreamlitPageNotFoundError:
            st.caption("📈 Open Predictions from sidebar")
