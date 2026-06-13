from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend import api_client as api
from frontend.ui_helpers import ensure_user, setup_page, show_api_error


setup_page("Interview Mitra")

st.caption("AI Voice Coach for Technical Interviews")
user_id = ensure_user()

if user_id:
    analytics = api.get_analytics(user_id)
    if not show_api_error(analytics):
        cols = st.columns(4)
        cols[0].metric("Total sessions", analytics["total_sessions"])
        cols[1].metric("Average score", f"{analytics['average_score']}/10")
        cols[2].metric("Best topic", analytics["best_topic"])
        cols[3].metric("Weakest topic", analytics["weakest_topic"])

        st.subheader("Weak areas")
        weak_areas = analytics.get("weak_areas", [])
        if weak_areas:
            for item in weak_areas:
                st.write(f"{item['area']}: {item['average_score']}/10")
                st.progress(min(item["average_score"] / 10, 1.0))
        else:
            st.info("Complete one interview answer to see weak areas.")

        st.subheader("Recent sessions")
        sessions_result = api.get_sessions(user_id)
        if not show_api_error(sessions_result):
            rows = [
                {
                    "Session ID": session["id"],
                    "Mode": session["mode"],
                    "Topic": session["topic"],
                    "Difficulty": session["difficulty"],
                    "Score": session.get("total_score"),
                    "Started": session["started_at"][:19].replace("T", " "),
                }
                for session in sessions_result.get("sessions", [])[:8]
            ]
            if rows:
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.info("No sessions yet.")
else:
    st.subheader("Welcome")
    st.write("Create your profile from the sidebar, then open a practice page from the navigation.")
