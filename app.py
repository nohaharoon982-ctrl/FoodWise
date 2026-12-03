"""
app.py - FoodWise Main Dashboard

FoodWise – Smart Food Waste & Redistribution System
Tagline: "Track Smart. Waste Less. Share More."
"""

from __future__ import annotations

import html

import streamlit as st

from analytics import (
    chart_daily_waste_trend,
    chart_prepared_consumed_wasted,
    chart_waste_by_category,
    compute_kpis,
)
from database import get_data_counts, get_donations, get_food_records
from ui_utils import (
    ROLE_PROVIDER,
    render_data_scope_selector,
    render_food_safety_notice,
    render_kpi_card,
    render_page_header,
    setup_page,
    source_badge_html,
    status_badge_html,
)

role = setup_page(page_title="Dashboard", page_icon="🌿", active_nav="Dashboard")

# Welcome Header with description, current date, and current user role
welcome_title = (
    f"Welcome to FoodWise, {st.session_state.get('provider_name', 'Partner')}"
    if role == ROLE_PROVIDER
    else f"Welcome to FoodWise, {st.session_state.get('recipient_name', 'Partner NGO')}"
)
render_page_header(
    title=welcome_title,
    subtitle="Track Smart. Waste Less. Share More. Monitor daily kitchen output, reduce avoidable waste, and redistribute surplus food safely.",
    eyebrow="FoodWise Overview",
    role=role,
)

# Dataset Scope Control
counts = get_data_counts()
default_scope_label = (
    "Real Records Only"
    if (counts["food_real"] > 0 or counts["don_real"] > 0)
    else "Combined (Real + Sample)"
)
scope_label, scope_code = render_data_scope_selector(
    key="home_data_scope", default_when_real_exists=default_scope_label
)

food_df = get_food_records(data_scope=scope_code)
donations_df = get_donations(data_scope=scope_code)
kpis = compute_kpis(food_df, donations_df)

# Four Core KPI Statistic Cards (strictly from SQLite database)
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        render_kpi_card(
            "Total Food Prepared",
            f"{kpis['total_prepared']:.1f} kg",
            f"Across {kpis['food_record_count']} tracked record(s)",
            icon="🍲",
        ),
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        render_kpi_card(
            "Total Food Donated",
            f"{kpis['total_donated_kg']:.1f} kg",
            f"{kpis['successful_donations']} claimed/completed · {kpis['available_surplus_kg']:.1f} kg open",
            variant="info",
            icon="🤝",
        ),
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        render_kpi_card(
            "Total Food Wasted",
            f"{kpis['total_wasted']:.1f} kg",
            f"From {kpis['total_leftover']:.1f} kg total leftover",
            variant="warn",
            icon="📉",
        ),
        unsafe_allow_html=True,
    )
with k4:
    waste_pct_str = f"{kpis['waste_percentage']:.1f}%" if kpis["total_prepared"] > 0 else "N/A"
    st.markdown(
        render_kpi_card(
            "Food Waste Percentage",
            waste_pct_str,
            "Wasted / Prepared × 100",
            variant="danger" if kpis["waste_percentage"] >= 15 else "warn",
            icon="⚖️",
        ),
        unsafe_allow_html=True,
    )

st.write("")

# Grid Row 1: Food Waste Trend + Food Category Distribution
c_trend, c_cat = st.columns([1.3, 1])
with c_trend:
    with st.container(border=True):
        fig_trend = chart_daily_waste_trend(food_df)
        if fig_trend is not None:
            st.plotly_chart(fig_trend, width="stretch")
        else:
            st.info("No food records in the selected scope to display the Food Waste Trend.")

with c_cat:
    with st.container(border=True):
        fig_cat = chart_waste_by_category(food_df)
        if fig_cat is not None:
            fig_cat.update_layout(title="Food Category Waste Distribution")
            st.plotly_chart(fig_cat, width="stretch")
        else:
            st.info("No waste data available for Category Distribution.")

# Grid Row 2: Prepared vs Consumed vs Wasted
with st.container(border=True):
    fig_pcw = chart_prepared_consumed_wasted(food_df)
    if fig_pcw is not None:
        fig_pcw.update_layout(title="Prepared vs. Consumed vs. Wasted by Category")
        st.plotly_chart(fig_pcw, width="stretch")
    else:
        st.info("Log food preparation records to view Prepared vs. Consumed vs. Wasted comparisons.")

# Grid Row 3: Recent Food Records + Recent Donations
left_col, right_col = st.columns([1.15, 1])

with left_col:
    with st.container(border=True):
        hdr_l, hdr_r = st.columns([3, 1.2])
        hdr_l.markdown('<div class="fw-section-title">Recent Food Records</div>', unsafe_allow_html=True)
        with hdr_r:
            st.page_link("pages/1_Food_Tracking.py", label="Open Tracking →", width="stretch")

        if food_df.empty:
            st.info("No food records match the selected scope. Add records in Food Tracking.")
        else:
            preview_food = food_df[
                [
                    "date",
                    "food_name",
                    "category",
                    "prepared_quantity",
                    "consumed_quantity",
                    "leftover_quantity",
                    "wasted_quantity",
                    "record_type",
                ]
            ].head(6).rename(
                columns={
                    "date": "Date",
                    "food_name": "Food Item",
                    "category": "Category",
                    "prepared_quantity": "Prepared (kg)",
                    "consumed_quantity": "Consumed (kg)",
                    "leftover_quantity": "Leftover (kg)",
                    "wasted_quantity": "Wasted (kg)",
                    "record_type": "Type",
                }
            )
            st.dataframe(
                preview_food,
                width="stretch",
                hide_index=True,
                column_config={
                    "Prepared (kg)": st.column_config.NumberColumn(format="%.1f"),
                    "Consumed (kg)": st.column_config.NumberColumn(format="%.1f"),
                    "Leftover (kg)": st.column_config.NumberColumn(format="%.1f"),
                    "Wasted (kg)": st.column_config.NumberColumn(format="%.1f"),
                },
            )

with right_col:
    with st.container(border=True):
        hdr_l, hdr_r = st.columns([3, 1.3])
        hdr_l.markdown('<div class="fw-section-title">Recent Donations</div>', unsafe_allow_html=True)
        with hdr_r:
            st.page_link("pages/2_Food_Donations.py", label="View All →", width="stretch")

        if donations_df.empty:
            st.info("No donations found in the selected scope.")
        else:
            for _, row in donations_df.head(4).iterrows():
                safe_food = html.escape(str(row["food_name"]))
                safe_cat = html.escape(str(row["category"]))
                safe_loc = html.escape(str(row["pickup_location"]))
                safe_dl = html.escape(str(row["pickup_deadline"]))
                st.markdown(
                    f"""
                    <div style="padding: 0.72rem 0.85rem; border: 1px solid #E2EAE5; border-radius: 10px; margin-bottom: 0.55rem; background:#FAFCFB;">
                        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
                            <strong style="font-size:0.93rem; color:#0F172A;">{safe_food} · {row['quantity']:.1f} kg</strong>
                            <div>{status_badge_html(row['status'])} {source_badge_html(row['is_demo'])}</div>
                        </div>
                        <div style="font-size:0.8rem; color:#475569; margin-top:0.28rem;">
                            {safe_cat} · 📍 {safe_loc} · ⏰ {safe_dl}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

render_food_safety_notice()
