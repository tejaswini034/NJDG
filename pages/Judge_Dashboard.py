import streamlit as st
import pandas as pd
import plotly.express as px
from preprocessing import load_data, clean_cases, clean_hearings

# ----------------------------
# Streamlit Config
# ----------------------------
st.set_page_config(
    page_title="Judge Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",  # SHOW SIDEBAR
)

st.markdown("""
<style>
/* Left sidebar (dark) */
[data-testid="stSidebar"] {
    background-color: #1B2A41 !important;
}

[data-testid="stSidebar"] * {
    color: #F5E6C8 !important;
}

[data-testid="stSidebar"] .stButton > button {
    color: #F5E6C8 !important;
}

/* Right / main page (light) */
.stApp {
    background-color: #F8FAFC !important;
}

.stApp .block-container {
    color: #0F172A !important;
}

/* Ensure inputs and widgets on main area have dark text */
.stApp input, .stApp textarea, .stApp .stTextInput, .stApp .stTextArea {
    color: #0F172A !important;
}
</style>
""", unsafe_allow_html=True)

# ----------------------------
# Streamlit Config
# ----------------------------
st.set_page_config(
    page_title="Login - Nyayadrishti",
    layout="centered",
    initial_sidebar_state="expanded",
)

from helpers.sidebar import render_sidebar
render_sidebar()

# ----------------------------
# Load & Preprocess Data
# ----------------------------
cases, hearings = load_data()
cases = clean_cases(cases)
hearings = clean_hearings(hearings)

# Normalize column names (strip + lowercase)
cases.columns = cases.columns.str.strip().str.lower()
hearings.columns = hearings.columns.str.strip().str.lower()

# ----------------------------
# Safe Merge Key Detection
# ----------------------------
case_keys = ['combined_case_number', 'cnr_number', 'case_number']
hearing_keys = ['combinedcasenumber', 'cnr_number', 'case_number']

left_key = next((k for k in case_keys if k in cases.columns), None)
right_key = next((k for k in hearing_keys if k in hearings.columns), None)

if not left_key or not right_key:
    st.error("❌ Could not find valid merge key.")
    st.write("Cases columns:", cases.columns.tolist())
    st.write("Hearings columns:", hearings.columns.tolist())
    st.stop()

# Merge safely
merged = pd.merge(
    cases,
    hearings,
    left_on=left_key,
    right_on=right_key,
    how='left',
    suffixes=('_case', '_hear')
)

# Judge column fallback
merged['judge'] = merged.get('beforehonourablejudges', merged.get('njdg_judge_name', 'unknown'))

# ----------------------------
# Login Area
# ----------------------------
st.subheader("🔐 Judge Login")

judge_name = st.text_input("Enter Judge Name:")
password = st.text_input("Enter Password:", type="password")

expected_password = judge_name[:4].upper() + "01" if judge_name else None

if not judge_name:
    st.warning("⚠ Enter judge name to continue.")
    st.stop()

if not password:
    st.warning("⚠ Enter password.")
    st.stop()

if password != expected_password:
    st.error("❌ Incorrect password. Access denied.")
    st.stop()

# ----------------------------
# Successful Login → Load judge data
# ----------------------------
judge_cases = merged[merged['judge'].str.upper() == judge_name.upper()]

if judge_cases.empty:
    st.warning(f"No cases found for Judge: {judge_name}")
    st.stop()

st.success(f"✅ Logged in as *{judge_name}*")


# ----------------------------
# Sidebar Navigation
# ----------------------------
st.sidebar.title("📂 Navigation")
page = st.sidebar.radio(
    "Go to:",
    ["Case Management", "Alerts", "Hearing Overview", "Dashboards / Charts"]
)

# ----------------------------
# PAGE 1 — CASE MANAGEMENT
# ----------------------------
if page == "Case Management":
    st.header("📋 Case Management")

    status_filter = st.multiselect(
        "Filter by case status:",
        judge_cases['current_status'].dropna().unique(),
        default=judge_cases['current_status'].dropna().unique()
    )
    filtered_cases = judge_cases[judge_cases['current_status'].isin(status_filter)]

    st.dataframe(filtered_cases[
        ['case_number', 'current_status', 'date_filed', 'decision_date',
         'nature_of_disposal', 'disposaltime_adj']
    ])


# ----------------------------
# PAGE 2 — ALERTS
# ----------------------------
elif page == "Alerts":
    st.header("⚠ Alerts")

    today = pd.to_datetime("today").normalize()
    judge_cases['age_days'] = (today - pd.to_datetime(judge_cases['date_filed'], errors='coerce')).dt.days

    st.subheader("📌 Aging Cases (>365 days)")
    aging = judge_cases[judge_cases['age_days'] > 365]
    if not aging.empty:
        st.dataframe(aging[['case_number', 'current_status', 'date_filed', 'age_days', 'disposaltime_adj']])
    else:
        st.info("No aging cases found")

    st.subheader("📌 Pending Cases")
    pending = judge_cases[judge_cases['current_status'].str.lower() != 'disposed']
    if not pending.empty:
        st.dataframe(pending[['case_number', 'current_status', 'date_filed', 'disposaltime_adj']])
    else:
        st.info("No pending cases found")


# ----------------------------
# PAGE 3 — HEARING OVERVIEW
# ----------------------------
elif page == "Hearing Overview":
    st.header("🎤 Hearing Overview")

    today = pd.to_datetime("today").normalize()

    if 'nexthearingdate' in judge_cases.columns:
        judge_cases['nexthearingdate'] = pd.to_datetime(judge_cases['nexthearingdate'], errors='coerce')
        today_hearings = judge_cases[judge_cases['nexthearingdate'] == today]
        upcoming_hearings = judge_cases[judge_cases['nexthearingdate'] > today]
    else:
        today_hearings, upcoming_hearings = pd.DataFrame(), pd.DataFrame()

    rescheduled = judge_cases[judge_cases['previoushearing'].notnull()] if 'previoushearing' in judge_cases.columns else pd.DataFrame()

    st.subheader("📅 Today's Hearings")
    if not today_hearings.empty:
        st.dataframe(today_hearings[['case_number', 'nexthearingdate', 'appearancedate', 'purposeofhearing', 'judge']])
    else:
        st.info("No hearings today")

    st.subheader("📅 Upcoming Hearings")
    if not upcoming_hearings.empty:
        st.dataframe(upcoming_hearings[['case_number', 'nexthearingdate', 'appearancedate', 'purposeofhearing', 'judge']])
    else:
        st.info("No upcoming hearings")

    st.subheader("📅 Rescheduled Hearings")
    if not rescheduled.empty:
        st.dataframe(rescheduled[['case_number', 'nexthearingdate', 'previoushearing', 'purposeofhearing']])
    else:
        st.info("No rescheduled hearings")

# ----------------------------
# PAGE 4 — DASHBOARDS / CHARTS
# ----------------------------
elif page == "Dashboards / Charts":
    st.header("📊 Dashboards & Charts")

    # Trend chart
    if 'disposal_year' in judge_cases.columns:
        disposal_trend = judge_cases.groupby('disposal_year').size().reset_index(name='count')
        fig = px.line(disposal_trend, x='disposal_year', y='count', title="Case Disposal Trend")
        st.plotly_chart(fig, use_container_width=True)

    # Status Distribution
    fig_status = px.bar(
        judge_cases.groupby('current_status').size().reset_index(name='count'),
        x='current_status',
        y='count',
        title="Case Status Distribution"
    )
    st.plotly_chart(fig_status, use_container_width=True)


