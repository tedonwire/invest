import streamlit as st

st.set_page_config(
    page_title="Investment Dashboard",
    layout="wide"
)

st.title("Investment Dashboard")

st.success("Streamlit application started successfully.")

if st.button("Test Button"):
    st.success("Button clicked successfully.")
