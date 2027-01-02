import streamlit as st
from pathlib import Path
from threading import Lock
from datetime import datetime

from main import fetch, derive

st.set_page_config(
    page_title="Investment Dashboard",
    layout="wide"
)

st.title("Investment Dashboard")

ROOT = Path(__file__).resolve().parent
DB = ROOT / "database" / "money_flow.db"


@st.cache_resource
def get_update_lock():
    return Lock()


update_lock = get_update_lock()

st.subheader("Data Management")

if DB.exists():
    st.success("SQLite database is available.")
else:
    st.warning("SQLite database not found.")

if "last_update" not in st.session_state:
    st.session_state.last_update = None

if st.button("🔄 Update Data", type="primary"):

    if not update_lock.acquire(blocking=False):
        st.warning("Another update is already running.")

    else:
        try:
            with st.status(
                "Updating economic indicators...",
                expanded=True
            ) as status:

                st.write("Step 1: Fetching FRED data...")
                fetch()

                st.write("Step 2: Calculating indicators...")
                derive()

                st.session_state.last_update = (
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )

                status.update(
                    label="Update completed successfully.",
                    state="complete",
                    expanded=False
                )

            st.success("Data update completed.")

        except Exception as e:
            st.error(f"Update failed: {e}")

        finally:
            update_lock.release()

if st.session_state.last_update:
    st.info(
        f"Last update: {st.session_state.last_update}"
    )

st.divider()

st.caption("Investment Dashboard | FRED Economic Data")
