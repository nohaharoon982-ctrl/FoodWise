"""
ui_utils.py - Shared UI Helpers, Sidebar Navigation, Role Selector, and SaaS Components
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import html

import streamlit as st

from database import get_data_counts, init_db

STYLE_PATH = Path(__file__).resolve().parent / "assets" / "style.css"

ROLE_PROVIDER = "Food Provider"
ROLE_RECIPIENT = "NGO / Recipient"

SCOPE_OPTIONS = {
    "Combined (Real + Sample)": "all",
    "Real Records Only": "real",
    "Sample (Demo) Only": "demo",
}

NAV_ITEMS = [
    ("Dashboard", "app.py", "🏠"),
    ("Food Tracking", "pages/1_Food_Tracking.py", "📋"),
    ("Food Donations", "pages/2_Food_Donations.py", "🤝"),
    ("Analytics", "pages/3_Analytics.py", "📊"),
    ("Predictions", "pages/5_Predictions.py", "📈"),
    ("About", "pages/4_About.py", "ℹ️"),
]


def load_css() -> None:
    """Inject custom CSS from assets/style.css into the Streamlit page."""
    if STYLE_PATH.exists():
        css = STYLE_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def init_session_state() -> None:
    """Ensure shared session state keys exist across all multi-page views."""
    if "user_role" not in st.session_state:
        st.session_state["user_role"] = ROLE_PROVIDER
    if "provider_name" not in st.session_state:
        st.session_state["provider_name"] = "North Campus Hostel Mess"
    if "recipient_name" not in st.session_state:
        st.session_state["recipient_name"] = "HopeBridge Community NGO"


def setup_page(page_title: str, page_icon: str = "🌿", active_nav: str = "") -> str:
    """
    Initialize page config, database, CSS, and custom SaaS sidebar navigation.
    Returns the currently selected user role ('Food Provider' or 'NGO / Recipient').
    """
    st.set_page_config(
        page_title=f"{page_title} | FoodWise",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_db()
    init_session_state()
    load_css()
    return render_sidebar(active_nav=active_nav or page_title)


def render_sidebar(active_nav: str = "Dashboard") -> str:
    """Render clean SaaS left sidebar with brand logo, highlighted nav, role switcher, and live DB counts."""
    with st.sidebar:
        # Brand Logo & Name
        st.markdown(
            """
            <div class="fw-sidebar-brand">
                <div class="fw-brand-mark">🌿</div>
                <div>
                    <div class="fw-sidebar-title">FoodWise</div>
                    <div class="fw-sidebar-sub">Track Smart. Waste Less. Share More.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation Menu with Active Highlight
        st.markdown('<div class="fw-nav-section-label">Navigation</div>', unsafe_allow_html=True)
        for label, target_page, icon in NAV_ITEMS:
            if label.lower() == active_nav.lower():
                st.markdown(
                    f'<div class="fw-nav-active"><span>{icon}</span><span>{html.escape(label)}</span></div>',
                    unsafe_allow_html=True,
                )
            else:
                try:
                    st.page_link(target_page, label=f"{icon}  {label}", width="stretch")
                except st.errors.StreamlitPageNotFoundError:
                    st.caption(f"{icon} {label}")

        st.divider()

        # Role Switcher
        st.markdown('<div class="fw-nav-section-label">Active Workspace Role</div>', unsafe_allow_html=True)
        role_index = 0 if st.session_state["user_role"] == ROLE_PROVIDER else 1
        selected_role = st.radio(
            "Active Role",
            options=[ROLE_PROVIDER, ROLE_RECIPIENT],
            index=role_index,
            label_visibility="collapsed",
            help="Switch between Food Provider and NGO / Recipient views.",
        )
        st.session_state["user_role"] = selected_role

        if selected_role == ROLE_PROVIDER:
            st.session_state["provider_name"] = st.text_input(
                "Provider Organization",
                value=st.session_state["provider_name"],
                key="sidebar_provider_name",
            )
        else:
            st.session_state["recipient_name"] = st.text_input(
                "NGO / Recipient Name",
                value=st.session_state["recipient_name"],
                key="sidebar_recipient_name",
            )

        st.divider()

        # Compact Database Status
        counts = get_data_counts()
        st.markdown('<div class="fw-nav-section-label">Database Summary</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.metric("Real Logs", counts["food_real"])
        c2.metric("Real Donations", counts["don_real"])
        c3, c4 = st.columns(2)
        c3.metric("Demo Logs", counts["food_demo"])
        c4.metric("Demo Donations", counts["don_demo"])

    return selected_role


def render_page_header(
    title: str,
    subtitle: str,
    eyebrow: str = "FoodWise Platform",
    role: str | None = None,
) -> None:
    """Render a minimal, polished SaaS top header with current date and active role pill."""
    current_date_str = datetime.now().strftime("%A, %d %b %Y")
    active_role = role or st.session_state.get("user_role", ROLE_PROVIDER)
    org_name = (
        st.session_state.get("provider_name", "")
        if active_role == ROLE_PROVIDER
        else st.session_state.get("recipient_name", "")
    )
    role_text = f"{active_role} · {org_name}" if org_name else active_role

    st.markdown(
        f"""
        <div class="fw-page-header">
            <div class="fw-page-header-left">
                <div class="fw-eyebrow">🌿 {html.escape(eyebrow)}</div>
                <h1 class="fw-page-title">{html.escape(title)}</h1>
                <p class="fw-page-subtitle">{html.escape(subtitle)}</p>
            </div>
            <div class="fw-header-meta">
                <span class="fw-meta-pill">📅 {html.escape(current_date_str)}</span>
                <span class="fw-role-pill">👤 {html.escape(role_text)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_data_scope_selector(
    key: str,
    default_when_real_exists: str = "Combined (Real + Sample)",
    show_notice: bool = True,
) -> tuple[str, str]:
    """
    Render a clean selector for Real vs Sample (Demo) vs Combined records.
    Returns (label, scope_code) where scope_code is 'real', 'demo', or 'all'.
    """
    counts = get_data_counts()
    has_real = (counts["food_real"] + counts["don_real"]) > 0
    options = list(SCOPE_OPTIONS.keys())

    default_label = default_when_real_exists if has_real else "Combined (Real + Sample)"
    default_idx = options.index(default_label) if default_label in options else 0

    label = st.radio(
        "Dataset Scope",
        options=options,
        index=default_idx,
        horizontal=True,
        key=key,
        help="Choose Real records only, Sample (Demo) records only, or both clearly labeled.",
    )
    scope = SCOPE_OPTIONS[label]

    if show_notice and scope in ("all", "demo"):
        st.markdown(
            """
            <div class="fw-demo-notice">
                <strong>Sample Data Active:</strong> Preloaded <strong>Sample (Demo)</strong> records are clearly labeled
                and separated from Real entries. Demo figures do not represent actual impact or real claims.
            </div>
            """,
            unsafe_allow_html=True,
        )
    return label, scope


def render_food_safety_notice() -> None:
    """Display the food safety responsibility disclaimer."""
    st.markdown(
        """
        <div class="fw-safety-notice">
            <strong>⚠️ Food Safety &amp; Allergen Responsibility:</strong>
            FoodWise is a tracking and coordination platform and <strong>does not inspect or guarantee food safety</strong>.
            Food providers are solely responsible for safe preparation, temperature control, hygienic storage,
            and accurate allergen disclosure. Recipients should inspect items upon pickup before accepting.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    variant: str = "",
    icon: str = "📊",
) -> str:
    """Return HTML markup for a refined SaaS KPI card."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    safe_sub = html.escape(subtext)
    cls = f"fw-kpi-card {variant}".strip()
    return f"""
    <div class="{cls}">
        <div class="fw-kpi-top">
            <span class="fw-kpi-label">{safe_label}</span>
            <span class="fw-kpi-icon">{icon}</span>
        </div>
        <div class="fw-kpi-value">{safe_value}</div>
        <div class="fw-kpi-sub">{safe_sub}</div>
    </div>
    """


def status_badge_html(status: str) -> str:
    """Return styled HTML badge for donation status."""
    mapping = {
        "Available": "fw-badge-available",
        "Claimed": "fw-badge-claimed",
        "Completed": "fw-badge-completed",
        "Expired": "fw-badge-expired",
    }
    cls = mapping.get(status, "fw-badge-available")
    return f'<span class="fw-badge {cls}">{html.escape(status)}</span>'


def source_badge_html(is_demo: int | bool) -> str:
    """Return styled HTML badge distinguishing Sample (Demo) vs Real records."""
    if is_demo:
        return '<span class="fw-badge fw-badge-demo">Sample (Demo)</span>'
    return '<span class="fw-badge fw-badge-real">Real</span>'
