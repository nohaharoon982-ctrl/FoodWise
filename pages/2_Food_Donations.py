"""
pages/2_Food_Donations.py - Surplus Food Donation & Redistribution Module

Food Providers can publish safe surplus listings and manage them in a clean
card grid; NGOs / Recipients can browse available cards, filter, claim, and
track claimed donations. Expired or already-claimed donations cannot be claimed.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import html
import re

import pandas as pd
import streamlit as st

from database import (
    DONATION_STATUSES,
    FOOD_CATEGORIES,
    STORAGE_CONDITIONS,
    add_donation,
    claim_donation,
    get_donations,
    mark_donation_completed,
)
from ui_utils import (
    ROLE_PROVIDER,
    render_data_scope_selector,
    render_food_safety_notice,
    render_page_header,
    setup_page,
    source_badge_html,
    status_badge_html,
)

role = setup_page(page_title="Food Donations", page_icon="🤝", active_nav="Food Donations")

render_page_header(
    title="Surplus Food Donations",
    subtitle="Publish verified surplus batches or browse and claim available food before pickup deadlines.",
    eyebrow="Redistribution Network",
    role=role,
)

render_food_safety_notice()


def _render_donation_card_html(row, show_recipient: bool = False) -> str:
    """Build clean HTML card body for a donation listing."""
    safe_food = html.escape(str(row["food_name"]))
    safe_cat = html.escape(str(row["category"]))
    safe_provider = html.escape(str(row["provider_name"]))
    safe_loc = html.escape(str(row["pickup_location"]))
    safe_prep = html.escape(str(row["preparation_datetime"]))
    safe_dl = html.escape(str(row["pickup_deadline"]))
    safe_storage = html.escape(str(row["storage_condition"]))
    safe_allergens = html.escape(str(row["allergen_information"]))
    recipient_line = ""
    if show_recipient and pd.notna(row.get("recipient_name")) and str(row.get("recipient_name")).strip():
        safe_rec = html.escape(str(row["recipient_name"]))
        recipient_line = f'<div class="fw-meta-item"><strong>Claimed By:</strong> {safe_rec}</div>'

    

    return f"""
    <div class="fw-donation-header">
        <div>
            <div class="fw-donation-title">{safe_food}</div>
            <div style="font-size:0.82rem; color:#64748B; margin-top:2px;">
                <strong>{row['quantity']:.1f} kg</strong> · {safe_cat} · {safe_provider}
            </div>
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
            {status_badge_html(row['status'])}
            {source_badge_html(row['is_demo'])}
        </div>
    </div>
    <div class="fw-donation-meta-grid">
        <div class="fw-meta-item"><strong>📍 Location:</strong> {safe_loc}</div>
        <div class="fw-meta-item"><strong>🕒 Prepared:</strong> {safe_prep}</div>
        <div class="fw-meta-item"><strong>⏰ Deadline:</strong> <span style="color:#B45309; font-weight:600;">{safe_dl}</span></div>
        <div class="fw-meta-item"><strong>❄️ Storage:</strong> {safe_storage}</div>
        <div class="fw-meta-item"><strong>⚠️ Allergens:</strong> {safe_allergens}</div>
        {recipient_line}
    </div>
    
    """


# ---------------------------------------------------------------------------
# ROLE A: FOOD PROVIDER
# ---------------------------------------------------------------------------
if role == ROLE_PROVIDER:
    tab_publish, tab_manage = st.tabs(
        ["➕ Publish Surplus Donation", "📦 Published Donations & Export"]
    )

    with tab_publish:
        with st.container(border=True):
            now = datetime.now()
            default_deadline = now + timedelta(hours=4)

            st.markdown('<div class="fw-section-title">1. Food &amp; Quantity Details</div>', unsafe_allow_html=True)
            c1, c2, c3 = st.columns([2, 1, 1.2])
            with c1:
                food_name = st.text_input(
                    "Food Name *",
                    placeholder="e.g., Surplus Vegetable Pulao",
                    help="Descriptive name of the surplus food batch.",
                    key="don_food_name",
                )
            with c2:
                quantity = st.number_input(
                    "Available Quantity (kg) *",
                    min_value=0.1,
                    value=5.0,
                    step=0.5,
                    format="%.2f",
                    key="don_qty",
                )
            with c3:
                category = st.selectbox(
                    "Food Category *",
                    options=FOOD_CATEGORIES,
                    key="don_cat",
                )

            st.markdown('<div class="fw-section-title" style="margin-top:0.55rem;">2. Pickup Logistics &amp; Timing</div>', unsafe_allow_html=True)
            p1, p2 = st.columns(2)
            with p1:
                provider_name = st.text_input(
                    "Provider Organization *",
                    value=st.session_state.get("provider_name", "North Campus Hostel Mess"),
                    key="don_provider",
                )
            with p2:
                pickup_location = st.text_input(
                    "Pickup Location *",
                    placeholder="e.g., Block B Dining Hall, Gate 2",
                    key="don_location",
                )

            ci1, ci2 = st.columns(2)
            

            d1, d2, d3, d4 = st.columns(4)
            with d1:
                prep_date = st.date_input("Preparation Date *", value=now.date(), key="don_prep_date")
            with d2:
                prep_time = st.time_input(
                    "Preparation Time *",
                    value=now.time().replace(second=0, microsecond=0),
                    key="don_prep_time",
                )
            with d3:
                deadline_date = st.date_input(
                    "Pickup Deadline Date *",
                    value=default_deadline.date(),
                    key="don_dl_date",
                )
            with d4:
                deadline_time = st.time_input(
                    "Pickup Deadline Time *",
                    value=default_deadline.time().replace(second=0, microsecond=0),
                    key="don_dl_time",
                )

            st.markdown('<div class="fw-section-title" style="margin-top:0.55rem;">3. Storage, Allergens &amp; Safety Check</div>', unsafe_allow_html=True)
            s1, s2 = st.columns(2)
            with s1:
                storage_condition = st.selectbox(
                    "Storage Condition *",
                    options=STORAGE_CONDITIONS,
                    key="don_storage",
                )
            with s2:
                allergen_info = st.text_input(
                    "Allergen Information *",
                    placeholder="e.g., Contains Dairy, Gluten, Peanuts (or 'None declared')",
                    key="don_allergen",
                )

            safety_checked = st.checkbox(
                "I confirm that I have checked this food and verify it is fresh, hygienically stored, "
                "accurately labeled for allergens, and suitable for donation.",
                value=False,
                key="don_safety_chk",
            )

            if st.button("Publish Donation Listing", type="primary"):
                prep_dt = datetime.combine(prep_date, prep_time)
                dl_dt = datetime.combine(deadline_date, deadline_time)
                ok, msg = add_donation(
                    food_name=food_name,
                    quantity=quantity,
                    category=category,
                    provider_name=provider_name,
                    pickup_location=pickup_location,
                    preparation_dt=prep_dt,
                    pickup_deadline=dl_dt,
                    storage_condition=storage_condition,
                    allergen_information=allergen_info,
                    safety_confirmed=safety_checked,
                   
                    is_demo=False,
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with tab_manage:
        with st.container(border=True):
            _, scope_code = render_data_scope_selector(key="prov_don_scope")
            fc1, fc2, fc3, fc4 = st.columns([1.4, 1.4, 1.2, 1.2])
            with fc1:
                status_sel = st.multiselect(
                    "Status",
                    options=DONATION_STATUSES,
                    default=DONATION_STATUSES,
                    key="prov_don_status",
                )
            with fc2:
                cat_sel = st.multiselect(
                    "Category",
                    options=FOOD_CATEGORIES,
                    default=FOOD_CATEGORIES,
                    key="prov_don_cat",
                )
            with fc3:
                food_q = st.text_input("Search Food", placeholder="Food name...", key="prov_food_q")
            with fc4:
                loc_q = st.text_input("Search Location", placeholder="Location...", key="prov_loc_q")

        don_df = get_donations(
            status_filter=status_sel if status_sel else None,
            categories=cat_sel if cat_sel else None,
            food_query=food_q,
            location_query=loc_q,
            data_scope=scope_code,
        )

        if not status_sel or not cat_sel:
            st.info("Select at least one status and category to display donations.")
        elif don_df.empty:
            st.info("No donation records match the selected filters.")
        else:
            export_df = don_df[
                [
                    "id",
                    "food_name",
                    "quantity",
                    "category",
                    "provider_name",
                    "pickup_location",
                    "preparation_datetime",
                    "pickup_deadline",
                    "storage_condition",
                    "allergen_information",
                   
                    "status",
                    "recipient_name",
                    "record_type",
                ]
            ].rename(
                columns={
                    "id": "ID",
                    "food_name": "Food Name",
                    "quantity": "Quantity (kg)",
                    "category": "Category",
                    "provider_name": "Provider",
                    "pickup_location": "Pickup Location",
                    "preparation_datetime": "Prepared At",
                    "pickup_deadline": "Pickup Deadline",
                    "storage_condition": "Storage",
                    "allergen_information": "Allergens",
                   
                    "status": "Status",
                    "recipient_name": "Claimed By",
                    "record_type": "Data Type",
                }
            )

            top_bar_l, top_bar_r = st.columns([3, 1.2])
            top_bar_l.markdown(f"**Showing {len(don_df)} donation listing(s)**")
            with top_bar_r:
                st.download_button(
                    label="⬇️ Export Donations CSV",
                    data=export_df.to_csv(index=False).encode("utf-8"),
                    file_name=f"foodwise_donations_{datetime.now().strftime('%Y-%m-%d')}.csv",
                    mime="text/csv",
                    width="stretch",
                )

            # Card-based 2-column grid for donations
            cols = st.columns(2)
            for idx, (_, row) in enumerate(don_df.iterrows()):
                don_id = int(row["id"])
                with cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(
                            _render_donation_card_html(row, show_recipient=True),
                            unsafe_allow_html=True,
                        )
                        if row["status"] == "Claimed":
                            if st.button(
                                "✅ Mark Pickup Completed",
                                key=f"prov_complete_{don_id}",
                                width="stretch",
                            ):
                                ok, msg = mark_donation_completed(don_id)
                                if ok:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)

            with st.expander("📋 View Donations in Table Format"):
                st.dataframe(export_df, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# ROLE B: NGO / RECIPIENT
# ---------------------------------------------------------------------------
else:
    tab_browse, tab_claimed = st.tabs(
        ["🥗 Available Donations", "📦 Claimed Donations & Status"]
    )

    with tab_browse:
        with st.container(border=True):
            _, scope_code = render_data_scope_selector(key="ngo_browse_scope")

            active_ngo = st.text_input(
                "Claiming as NGO / Recipient *",
                value=st.session_state.get("recipient_name", "HopeBridge Community NGO"),
                key="ngo_claim_name_input",
            )
            st.session_state["recipient_name"] = active_ngo

            fc1, fc2, fc3 = st.columns([1.3, 1.3, 1.6])
            with fc1:
                food_search = st.text_input(
                    "Search Food Name",
                    placeholder="e.g., Biryani, Roti, Rice...",
                    key="ngo_food_search",
                )
            with fc2:
                loc_search = st.text_input(
                    "Filter by Pickup Location",
                    placeholder="e.g., Hostel, Block B, Gate 2...",
                    key="ngo_loc_search",
                )
            with fc3:
                cat_filter = st.multiselect(
                    "Filter by Category",
                    options=FOOD_CATEGORIES,
                    default=FOOD_CATEGORIES,
                    key="ngo_cat_filter",
                )

        avail_df = get_donations(
            status_filter=["Available"],
            categories=cat_filter if cat_filter else None,
            food_query=food_search,
            location_query=loc_search,
            data_scope=scope_code,
        )

        if not cat_filter:
            st.info("Select at least one category to browse available donations.")
        elif avail_df.empty:
            st.info("No available (non-expired) donations match your search filters right now.")
        else:
            st.markdown(f"**{len(avail_df)} Available Donation(s) Ready for Pickup**")
            cols = st.columns(2)
            for idx, (_, row) in enumerate(avail_df.iterrows()):
                don_id = int(row["id"])
                with cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(
                            _render_donation_card_html(row, show_recipient=False),
                            unsafe_allow_html=True,
                        )
                        if st.button(
                            "Claim Donation",
                            key=f"claim_btn_{don_id}",
                            type="primary",
                            width="stretch",
                        ):
                            ok, msg = claim_donation(don_id, active_ngo)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

        # Separate non-claimable Expired listings section
        expired_df = get_donations(
            status_filter=["Expired"],
            categories=cat_filter if cat_filter else None,
            food_query=food_search,
            location_query=loc_search,
            data_scope=scope_code,
        )
        if not expired_df.empty:
            with st.expander(f"⏰ Expired Listings ({len(expired_df)}) — Not Claimable"):
                st.caption(
                    "Donations past their pickup deadline are automatically marked Expired and cannot be claimed."
                )
                for _, erow in expired_df.iterrows():
                    e_id = int(erow["id"])
                    c_info, c_btn = st.columns([3.2, 1.2])
                    with c_info:
                        st.markdown(
                            _render_donation_card_html(erow, show_recipient=False),
                            unsafe_allow_html=True,
                        )
                    with c_btn:
                        st.write("")
                        st.button(
                            "Expired (Blocked)",
                            key=f"expired_disabled_{e_id}",
                            disabled=True,
                            width="stretch",
                        )

    with tab_claimed:
        with st.container(border=True):
            _, claimed_scope = render_data_scope_selector(key="ngo_claimed_scope")
            filter_by_me = st.checkbox(
                f"Show only donations claimed by '{st.session_state.get('recipient_name', '')}'",
                value=False,
                key="ngo_only_mine",
            )

        claimed_df = get_donations(
            status_filter=["Claimed", "Completed"],
            data_scope=claimed_scope,
        )

        if filter_by_me and not claimed_df.empty:
            target = st.session_state.get("recipient_name", "").strip().lower()
            claimed_df = claimed_df[
                claimed_df["recipient_name"].fillna("").str.strip().str.lower() == target
            ]

        if claimed_df.empty:
            st.info(
                "No claimed donations found yet. Claim an available listing in the 'Available Donations' tab."
            )
        else:
            export_claimed = claimed_df[
                [
                    "id",
                    "food_name",
                    "quantity",
                    "category",
                    "provider_name",
                    "pickup_location",
                    "pickup_deadline",
                    
                    "status",
                    "recipient_name",
                    "claimed_at",
                    "record_type",
                ]
            ]
            top_l, top_r = st.columns([3, 1.2])
            top_l.markdown(f"**{len(claimed_df)} Claimed / Completed Donation(s)**")
            with top_r:
                st.download_button(
                    label="⬇️ Export Claimed CSV",
                    data=export_claimed.to_csv(index=False).encode("utf-8"),
                    file_name=f"foodwise_claimed_donations_{datetime.now().strftime('%Y-%m-%d')}.csv",
                    mime="text/csv",
                    width="stretch",
                )

            cols = st.columns(2)
            for idx, (_, crow) in enumerate(claimed_df.iterrows()):
                c_id = int(crow["id"])
                with cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(
                            _render_donation_card_html(crow, show_recipient=True),
                            unsafe_allow_html=True,
                        )
                        if crow["status"] == "Claimed":
                            if st.button(
                                "✅ Mark Picked Up (Completed)",
                                key=f"ngo_complete_{c_id}",
                                type="primary",
                                width="stretch",
                            ):
                                ok, msg = mark_donation_completed(c_id)
                                if ok:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        else:
                            st.success("Pickup Completed")
