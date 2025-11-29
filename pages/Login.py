#login page goes in the pages
import streamlit as st
from preprocessing import load_data, clean_cases, clean_hearings, merge_data
import pandas as pd
import base64
from pathlib import Path

# ----------------------------
# Streamlit Config
# ----------------------------
st.set_page_config(
    page_title="Login - Nyayadrishti",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
[data-testid="stSidebar"] {
    background-color: #F8FAFC !important;
}

[data-testid="stSidebar"] * {
    color: black !important;
}

/* Login specific styles */
.login-container {
    background: white;
    border-radius: 12px;
    padding: 10px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    max-width: 500px;
    margin: auto;
}

.login-title {
    text-align: center;
    color: #0F172A;
    font-size: 32px;
    font-weight: bold;
    margin-bottom: 10px;
}

.login-subtitle {
    text-align: center;
    color: #64748B;
    font-size: 16px;
    margin-bottom: 30px;
}

[data-testid="stContainer"] {
    padding-top: 50px;
}
</style>
""", unsafe_allow_html=True)

# ----------------------------
# Initialize Session State
# ----------------------------
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_role = None
    st.session_state.user_name = None

# ----------------------------
# Load Data (cached for performance)
# ----------------------------
@st.cache_resource
def load_all_data():
    cases, hearings = load_data()
    cases = clean_cases(cases)
    hearings = clean_hearings(hearings)
    merged = merge_data(cases, hearings)
    
    # Normalize column names
    cases.columns = cases.columns.str.strip().str.lower()
    hearings.columns = hearings.columns.str.strip().str.lower()
    merged.columns = merged.columns.str.strip().str.lower()
    
    return cases, hearings, merged

cases, hearings, merged = load_all_data()

# ----------------------------
# Load Logo
# ----------------------------
base_dir = Path(__file__).parent.parent
logo_path = base_dir / "logo.png"

logo_b64 = ""
if logo_path.exists():
    with open(logo_path, "rb") as f:
        logo_bytes = f.read()
    logo_b64 = base64.b64encode(logo_bytes).decode()

# ----------------------------
# Login Page
# ----------------------------
from helpers.sidebar import render_sidebar
render_sidebar()

if logo_b64:
    st.markdown(f"""
    <div class="login-container">
        <div style="display: flex; justify-content: center; align-items: center; gap: 15px; margin-bottom: 10px;">
            <img src="data:image/png;base64,{logo_b64}" style="width: 60px; height: auto;">
            <div class="login-title" style="margin-bottom: 0;">Nyayadrishti</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class="login-container">
        <div class="login-title">Nyayadrishti</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)

# Role Selection
role = st.radio(
    ["Judge", "Advocate (Lawyer)"],
    horizontal=True,
    key="role_selection"
)

st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

# Login Form
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    name = st.text_input("Enter your name:")
    password = st.text_input("Enter your password:", type="password")
    
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    
    if st.button("Login", use_container_width=True, type="primary"):
        # Validate inputs
        if not name:
            st.error("❌ Please enter your name.")
        elif not password:
            st.error("❌ Please enter your password.")
        else:
            # Expected password format: first 4 letters (uppercase) + "01"
            expected_password = name[:4].upper() + "01"
            
            if password != expected_password:
                st.error("❌ Incorrect password. Access denied.")
            else:
                # For Judge role
                if role == "Judge":
                    # Check if judge exists in data
                    judge_cases = merged[merged['beforehonourablejudges'].str.contains(name, case=False, na=False)] if 'beforehonourablejudges' in merged.columns else pd.DataFrame()
                    
                    if judge_cases.empty:
                        judge_cases = merged[merged['judge'].str.upper() == name.upper()] if 'judge' in merged.columns else pd.DataFrame()
                    
                    if judge_cases.empty:
                        st.error(f"❌ No cases found for Judge: {name}")
                    else:
                        st.session_state.authenticated = True
                        st.session_state.user_role = "Judge"
                        st.session_state.user_name = name
                        st.success(f"✅ Logged in as Judge: {name}")
                        st.switch_page("pages/Judge_Dashboard.py")
                
                # For Advocate role
                elif role == "Advocate (Lawyer)":
                    # Check if advocate exists in data
                    advocate_cases = merged[
                        merged['petitioneradvocate'].str.contains(name, case=False, na=False) |
                        merged['respondentadvocate'].str.contains(name, case=False, na=False)
                    ]
                    
                    if advocate_cases.empty:
                        st.error(f"❌ No cases found for Advocate: {name}")
                    else:
                        st.session_state.authenticated = True
                        st.session_state.user_role = "Advocate"
                        st.session_state.user_name = name
                        st.success(f"✅ Logged in as Advocate: {name}")
                        st.switch_page("pages/Lawyer_Dashboard.py")

# ----------------------------
# Footer Info
# ----------------------------
st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)
st.markdown("""
<div style='text-align:center; color:#94A3B8; font-size:12px;'>
    <p> Default password format: First 4 letters of name (uppercase) + "01"</p>
    <p style='margin-top: 20px;'>• Law & Justice • Nyayadrishti •</p>
</div>
""", unsafe_allow_html=True)