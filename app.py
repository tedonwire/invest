import streamlit as st

st.set_page_config(
    page_title="Investment Dashboard",
    layout="wide"
)

st.title("Investment Dashboard")

st.success("Streamlit application started successfully.")

if st.button("Test Button"):
    st.success("Button clicked successfully.")
    
DB = Path(__file__).resolve().parent / "database" / "money_flow.db"

@st.cache_resource
def get_update_lock():
    return Lock()

update_lock = get_update_lock()

st.subheader("Data Management")

if st.button("🔄 Update", type="primary"):

    if not update_lock.acquire(blocking=False):
        st.warning("Another update is already running.")

    else:
        try:
            with st.spinner("Updating economic indicators..."):
                fetch()
                derive()

            st.success("Data update completed successfully.")

        except Exception as e:
            st.error(f"Update failed: {e}")

        finally:
            update_lock.release()

st.divider()

if DB.exists():
    st.success("SQLite database is available.")
else:
    st.warning("SQLite database not found.")
