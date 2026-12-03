"""
pages/1_Food_Tracking.py - Food Waste Tracking Module

Allows Food Providers to log daily preparation, consumption, and waste,
automatically computes leftover food and waste percentage, validates all
quantities, persists to SQLite, and supports filtering, editing, and CSV export.
"""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from database import (
    DATE_FORMAT,
    FOOD_CATEGORIES,
    add_food_record,
    delete_food_record,
    get_food_records,
    update_food_record,
)
from ui_utils import (
    ROLE_PROVIDER,
    render_data_scope_selector,
    render_page_header,
    setup_page,
)

role = setup_page(page_title="Food Tracking", page_icon="📋", active_nav="Food Tracking")

render_page_header(
    title="Food Preparation & Waste Tracking",
    subtitle="Log daily prepared, consumed, and wasted quantities. Leftover food and waste percentage update automatically.",
    eyebrow="Daily Kitchen Operations",
    role=role,
)

if role != ROLE_PROVIDER:
    st.info(
        "You are currently in **NGO / Recipient** view (read-only). "
        "Switch to **Food Provider** in the left sidebar to log, edit, or delete kitchen records."
    )
else:
    with st.container(border=True):
        st.markdown('<div class="fw-section-title">1. Item Details</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([2, 1.2, 1.2])
        with c1:
            food_name = st.text_input(
                "Food Item Name *",
                placeholder="e.g., Steamed Basmati Rice, Whole Wheat Roti",
                help="Enter the dish or ingredient name prepared during this meal batch.",
                key="add_food_name",
            )
        with c2:
            category = st.selectbox(
                "Food Category *",
                options=FOOD_CATEGORIES,
                help="Select the food group for category-level waste analytics.",
                key="add_food_category",
            )
        with c3:
            record_date = st.date_input(
                "Preparation Date *",
                value=date.today(),
                max_value=date.today(),
                help="Date on which this batch was prepared.",
                key="add_food_date",
            )

        st.markdown('<div class="fw-section-title" style="margin-top:0.6rem;">2. Quantities &amp; Calculated Impact</div>', unsafe_allow_html=True)
        q1, q2, q3 = st.columns(3)
        with q1:
            prepared_qty = st.number_input(
                "Quantity Prepared (kg) *",
                min_value=0.0,
                value=25.0,
                step=0.5,
                format="%.2f",
                help="Total cooked or prepared weight in kilograms (must be > 0).",
                key="add_prepared_qty",
            )
        with q2:
            consumed_qty = st.number_input(
                "Quantity Consumed (kg) *",
                min_value=0.0,
                value=20.0,
                step=0.5,
                format="%.2f",
                help="Weight served and consumed (cannot exceed Quantity Prepared).",
                key="add_consumed_qty",
            )
        with q3:
            wasted_qty = st.number_input(
                "Quantity Wasted (kg) *",
                min_value=0.0,
                value=1.5,
                step=0.5,
                format="%.2f",
                help="Unusable/spoiled portion discarded (cannot exceed Calculated Leftover).",
                key="add_wasted_qty",
            )

        leftover_qty = round(prepared_qty - consumed_qty, 2)
        record_waste_pct = (wasted_qty / prepared_qty * 100.0) if prepared_qty > 0 else 0.0

        # Clear calculated preview strip
        m1, m2, m3 = st.columns([1.2, 1.2, 1.4])
        with m1:
            st.metric(
                "Calculated Leftover",
                f"{leftover_qty:.2f} kg",
                delta="Invalid (< 0)" if leftover_qty < 0 else "Prepared − Consumed",
                delta_color="inverse" if leftover_qty < 0 else "off",
            )
        with m2:
            st.metric(
                "Record Waste Percentage",
                f"{record_waste_pct:.1f}%",
                delta="Exceeds leftover" if wasted_qty > max(leftover_qty, 0) else "Wasted / Prepared",
                delta_color="inverse" if wasted_qty > max(leftover_qty, 0) else "off",
            )
        with m3:
            st.write("")
            if st.button("💾 Save Record", type="primary", width="stretch"):
                ok, msg = add_food_record(
                    food_name=food_name,
                    record_date=record_date.strftime(DATE_FORMAT),
                    category=category,
                    prepared_qty=prepared_qty,
                    consumed_qty=consumed_qty,
                    wasted_qty=wasted_qty,
                    is_demo=False,
                )
                if ok:
                    st.success(
                        f"{msg} Leftover: {leftover_qty:.2f} kg · Waste: {record_waste_pct:.1f}%"
                    )
                    st.rerun()
                else:
                    st.error(msg)

# Filters & Records Table Card
with st.container(border=True):
    st.markdown('<div class="fw-section-title">Saved Food Records</div>', unsafe_allow_html=True)
    _, scope_code = render_data_scope_selector(key="tracking_data_scope")

    f1, f2, f3, f4 = st.columns([1.1, 1.1, 1.6, 1.4])
    with f1:
        start_date = st.date_input(
            "From Date",
            value=date.today() - timedelta(days=30),
            key="track_start_date",
        )
    with f2:
        end_date = st.date_input(
            "To Date",
            value=date.today(),
            key="track_end_date",
        )
    with f3:
        selected_categories = st.multiselect(
            "Category Filter",
            options=FOOD_CATEGORIES,
            default=FOOD_CATEGORIES,
            key="track_categories",
        )
    with f4:
        search_query = st.text_input(
            "Search Food Item",
            placeholder="Search by item name...",
            key="track_search",
        )

    if start_date > end_date:
        st.error("'From Date' cannot be later than 'To Date'.")
        records_df = get_food_records(data_scope="real").iloc[0:0]
    else:
        records_df = get_food_records(
            start_date=start_date.strftime(DATE_FORMAT),
            end_date=end_date.strftime(DATE_FORMAT),
            categories=selected_categories if selected_categories else None,
            data_scope=scope_code,
            search_query=search_query,
        )

    if not selected_categories:
        st.info("Select at least one category to view records.")
    elif records_df.empty:
        st.info("No food records match your current filters.")
    else:
        records_df = records_df.copy()
        records_df["waste_pct"] = (
            (records_df["wasted_quantity"] / records_df["prepared_quantity"]) * 100.0
        ).where(records_df["prepared_quantity"] > 0, 0.0).round(1)

        display_df = records_df[
            [
                "id",
                "date",
                "food_name",
                "category",
                "prepared_quantity",
                "consumed_quantity",
                "leftover_quantity",
                "wasted_quantity",
                "waste_pct",
                "record_type",
            ]
        ].rename(
            columns={
                "id": "ID",
                "date": "Date",
                "food_name": "Food Item",
                "category": "Category",
                "prepared_quantity": "Prepared (kg)",
                "consumed_quantity": "Consumed (kg)",
                "leftover_quantity": "Leftover (kg)",
                "wasted_quantity": "Wasted (kg)",
                "waste_pct": "Waste (%)",
                "record_type": "Data Type",
            }
        )

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True,
            column_config={
                "ID": st.column_config.NumberColumn(width="small"),
                "Prepared (kg)": st.column_config.NumberColumn(format="%.2f kg"),
                "Consumed (kg)": st.column_config.NumberColumn(format="%.2f kg"),
                "Leftover (kg)": st.column_config.NumberColumn(format="%.2f kg"),
                "Wasted (kg)": st.column_config.NumberColumn(format="%.2f kg"),
                "Waste (%)": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

        # Summary metrics & CSV export
        total_prep = float(records_df["prepared_quantity"].sum())
        total_waste = float(records_df["wasted_quantity"].sum())
        agg_waste_pct = (total_waste / total_prep * 100.0) if total_prep > 0 else 0.0

        s1, s2, s3, s4, s5, s6 = st.columns([0.9, 1, 1, 1, 1, 1.3])
        s1.metric("Rows", len(display_df))
        s2.metric("Prepared", f"{total_prep:.1f} kg")
        s3.metric("Leftover", f"{records_df['leftover_quantity'].sum():.1f} kg")
        s4.metric("Wasted", f"{total_waste:.1f} kg")
        s5.metric("Waste %", f"{agg_waste_pct:.1f}%")
        with s6:
            st.write("")
            st.download_button(
                label="⬇️ Export CSV",
                data=display_df.to_csv(index=False).encode("utf-8"),
                file_name=f"foodwise_food_records_{date.today().strftime(DATE_FORMAT)}.csv",
                mime="text/csv",
                width="stretch",
            )

        # Edit / Delete expander for Food Providers
        if role == ROLE_PROVIDER:
            with st.expander("✏️ Edit or Delete an Existing Record"):
                record_options = {
                    f"#{row['id']} — {row['date']} | {row['food_name']} ({row['record_type']})": int(row["id"])
                    for _, row in records_df.iterrows()
                }
                selected_label = st.selectbox(
                    "Select Record",
                    options=list(record_options.keys()),
                    key="edit_select_record",
                )
                selected_id = record_options[selected_label]
                selected_row = records_df[records_df["id"] == selected_id].iloc[0]

                ec1, ec2, ec3 = st.columns([2, 1.2, 1.2])
                with ec1:
                    edit_name = st.text_input(
                        "Food Item Name",
                        value=str(selected_row["food_name"]),
                        key=f"edit_name_{selected_id}",
                    )
                with ec2:
                    edit_date = st.date_input(
                        "Date",
                        value=date.fromisoformat(str(selected_row["date"])),
                        key=f"edit_date_{selected_id}",
                    )
                with ec3:
                    cat_idx = (
                        FOOD_CATEGORIES.index(selected_row["category"])
                        if selected_row["category"] in FOOD_CATEGORIES
                        else 0
                    )
                    edit_cat = st.selectbox(
                        "Category",
                        options=FOOD_CATEGORIES,
                        index=cat_idx,
                        key=f"edit_cat_{selected_id}",
                    )

                eq1, eq2, eq3, eq4 = st.columns(4)
                with eq1:
                    edit_prep = st.number_input(
                        "Prepared (kg)",
                        min_value=0.0,
                        value=float(selected_row["prepared_quantity"]),
                        step=0.5,
                        format="%.2f",
                        key=f"edit_prep_{selected_id}",
                    )
                with eq2:
                    edit_cons = st.number_input(
                        "Consumed (kg)",
                        min_value=0.0,
                        value=float(selected_row["consumed_quantity"]),
                        step=0.5,
                        format="%.2f",
                        key=f"edit_cons_{selected_id}",
                    )
                with eq3:
                    edit_leftover = round(edit_prep - edit_cons, 2)
                    st.metric("New Leftover", f"{edit_leftover:.2f} kg")
                with eq4:
                    edit_waste = st.number_input(
                        "Wasted (kg)",
                        min_value=0.0,
                        value=float(selected_row["wasted_quantity"]),
                        step=0.5,
                        format="%.2f",
                        key=f"edit_waste_{selected_id}",
                    )

                b1, b2 = st.columns([1, 1])
                with b1:
                    if st.button("Update Record", type="primary", width="stretch"):
                        ok, msg = update_food_record(
                            record_id=selected_id,
                            food_name=edit_name,
                            record_date=edit_date.strftime(DATE_FORMAT),
                            category=edit_cat,
                            prepared_qty=edit_prep,
                            consumed_qty=edit_cons,
                            wasted_qty=edit_waste,
                        )
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                with b2:
                    if st.button("Delete Record", type="secondary", width="stretch"):
                        if delete_food_record(selected_id):
                            st.success(f"Record #{selected_id} deleted.")
                            st.rerun()
                        else:
                            st.error("Failed to delete record.")
