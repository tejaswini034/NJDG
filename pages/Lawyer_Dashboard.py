import streamlit as st
import pandas as pd
from utils import load_notes, save_notes, load_reminders, save_reminders
from preprocessing import load_data, clean_cases, clean_hearings, merge_data

# ----------------------------
# Streamlit Config
# ----------------------------
st.set_page_config(
    page_title="Advocate Dashboard",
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
merged = merge_data(cases, hearings)

# Normalize column names
cases.columns = cases.columns.str.strip().str.lower()
hearings.columns = hearings.columns.str.strip().str.lower()
merged.columns = merged.columns.str.strip().str.lower()

# ----------------------------
# Notes & Reminders Storage
# ----------------------------
notes = load_notes()          # dict {cnr_number: note_text}
reminders = load_reminders()  # dict {cnr_number: reminder_date}

# ----------------------------
# Lawyer Portfolio (with password)
# ----------------------------
lawyer_name = st.text_input("Enter Lawyer Name:")
password = st.text_input("Enter Password:", type="password")

# Expected password format: first 4 letters of lawyer name (uppercased) + "01"
if lawyer_name:
    expected_password = lawyer_name[:4].upper() + "01"
else:
    expected_password = None

if not lawyer_name:
    st.warning("⚠ Please enter your name to view your portfolio.")
elif not password:
    st.warning("⚠ Please enter the password.")
elif password != expected_password:
    st.error("❌ Incorrect password. Access denied.")
else:
    # Filter cases where lawyer appears as petitioner or respondent advocate
    portfolio = merged[
        merged['petitioneradvocate'].str.contains(lawyer_name, case=False, na=False) |
        merged['respondentadvocate'].str.contains(lawyer_name, case=False, na=False)
    ]

    if portfolio.empty:
        st.warning(f"No cases found for lawyer: {lawyer_name}")
    else:
        st.subheader("📂 Your Case Portfolio")
        st.dataframe(portfolio[['cnr_number','case_number','case_type','current_status','date_filed','decision_date','nexthearingdate']])

        # ----------------------------
        # Case Search by CNR Number
        # ----------------------------
        cnr = st.text_input("Search Case by CNR Number:")
        if cnr:
            if "cnr_number" not in portfolio.columns:
                st.error("❌ 'cnr_number' column not found in dataset.")
            else:
                df = portfolio[portfolio["cnr_number"] == cnr]
                if not df.empty:
                    st.write(df)

                    # ----------------------------
                    # Personal Notes
                    # ----------------------------
                    st.subheader("📝 Personal Notes")
                    text = st.text_area("Add Notes:", notes.get(cnr, ""))

                    if st.button("Save Notes"):
                        notes[cnr] = text
                        save_notes(notes)
                        st.success("✅ Notes saved successfully!")

                    # ----------------------------
                    # Reminders
                    # ----------------------------
                    st.subheader("⏰ Set Reminder")
                    reminder_date = st.date_input("Reminder Date:", pd.to_datetime(reminders.get(cnr, pd.to_datetime("today"))))
                    if st.button("Save Reminder"):
                        reminders[cnr] = str(reminder_date)
                        save_reminders(reminders)
                        st.success(f"✅ Reminder set for {reminder_date}")
                else:
                    st.warning(f"No case found for CNR Number: {cnr}")

        # ----------------------------
        # Upcoming Reminders Overview
        # ----------------------------
        st.subheader("📅 Upcoming Reminders")
        if reminders:
            reminder_df = pd.DataFrame(list(reminders.items()), columns=["CNR Number", "Reminder Date"])
            st.dataframe(reminder_df)
        else:
            st.info("No reminders set yet.")
