"""
pages/4_About.py - About FoodWise & Demo Data Management

Explains the project purpose, architecture, data science methodology,
and provides safe confirmation-gated reset/clear options for sample demo data.
"""

from __future__ import annotations

import streamlit as st

from database import clear_demo_data, get_data_counts, reset_demo_data
from ui_utils import render_food_safety_notice, render_page_header, setup_page

role = setup_page(page_title="About", page_icon="ℹ️", active_nav="About")

render_page_header(
    title="About FoodWise",
    subtitle="Track Smart. Waste Less. Share More. System architecture, objectives, and sample data management.",
    eyebrow="Documentation & Settings",
    role=role,
)

c1, c2 = st.columns(2)
with c1:
    with st.container(border=True):
        st.markdown('<div class="fw-section-title">🎯 Core Objectives</div>', unsafe_allow_html=True)
        st.markdown(
            """
            - **Measure Daily Kitchen Output:** Log prepared, consumed, and wasted quantities per food category and automatically compute leftover food and waste percentage.
            - **Enable Timely Redistribution:** Publish surplus listings with preparation time, pickup deadline, storage conditions, and allergen disclosures.
            - **Prevent Unsafe or Duplicate Claims:** Automatically expire past-deadline listings and block double-claiming atomically in SQLite.
            - **Turn Logs into Insights:** Analyze waste trends, category distributions, and monthly comparisons using Pandas, NumPy, and Plotly.
            - **Provide a Transparent Baseline Forecast:** Estimate next-day surplus using a 7-day Simple Moving Average when sufficient history exists.
            """
        )

with c2:
    with st.container(border=True):
        st.markdown('<div class="fw-section-title">🛠️ Technology Stack</div>', unsafe_allow_html=True)
        st.markdown(
            """
            - **Language:** Python 3
            - **User Interface:** Streamlit + Custom SaaS CSS (`assets/style.css`)
            - **Data Processing:** Pandas & NumPy
            - **Visualizations:** Plotly (`plotly.graph_objects` & `plotly.express`)
            - **Persistent Storage:** SQLite (`data/foodwise.db`)
            - **Date & Time Logic:** Python built-in `datetime` module
            """
        )

render_food_safety_notice()

# Demo Data Management Section with Confirmation
with st.container(border=True):
    st.markdown('<div class="fw-section-title">🗄️ Sample / Demo Data Management</div>', unsafe_allow_html=True)
    counts = get_data_counts()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Real Food Records", counts["food_real"])
    m2.metric("Real Donations", counts["don_real"])
    m3.metric("Sample Food Records", counts["food_demo"])
    m4.metric("Sample Donations", counts["don_demo"])

    st.caption(
        "Resetting or clearing demo data **never deletes your Real operational records** (`is_demo = 0`). "
        "Tick the confirmation checkbox before proceeding."
    )

    col_reset, col_clear = st.columns(2)

    with col_reset:
        with st.container(border=True):
            st.markdown("#### 🔄 Reset Demo Data")
            st.write(
                "Restores the preloaded Sample (Demo) food logs and Available/Expired sample donations "
                "to their initial demonstration state. Real records remain untouched."
            )
            confirm_reset = st.checkbox(
                "Confirm: Reset all Sample (Demo) records.",
                key="confirm_reset_demo",
            )
            if st.button(
                "Reset Sample / Demo Data",
                type="primary",
                disabled=not confirm_reset,
                width="stretch",
            ):
                reset_demo_data()
                st.success("Sample (Demo) dataset reset cleanly. Real records were preserved.")
                st.rerun()

    with col_clear:
        with st.container(border=True):
            st.markdown("#### 🧹 Remove All Demo Data")
            st.write(
                "Deletes all Sample (Demo) records so your workspace shows only Real records "
                "entered by you. You can restore demo data anytime using Reset."
            )
            confirm_clear = st.checkbox(
                "Confirm: Delete all Sample (Demo) records.",
                key="confirm_clear_demo",
            )
            if st.button(
                "Remove Sample / Demo Data",
                type="secondary",
                disabled=not confirm_clear,
                width="stretch",
            ):
                clear_demo_data()
                st.success("All Sample (Demo) records removed. Real records were preserved.")
                st.rerun()
