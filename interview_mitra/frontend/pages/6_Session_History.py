from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend import api_client as api
from frontend.ui_helpers import ensure_user, render_evaluation, setup_page, show_api_error


setup_page("Session History")
user_id = ensure_user()
if not user_id:
    st.stop()

result = api.get_sessions(user_id)
if show_api_error(result):
    st.stop()

sessions = result.get("sessions", [])
if not sessions:
    st.info("No saved sessions yet.")
    st.stop()

summary_rows = [
    {
        "ID": session["id"],
        "Mode": session["mode"],
        "Topic": session["topic"],
        "Difficulty": session["difficulty"],
        "Score": session.get("total_score"),
        "Started": session["started_at"][:19].replace("T", " "),
    }
    for session in sessions
]
st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

for session in sessions:
    title = f"Session {session['id']} - {session['mode']} - {session['topic']}"
    with st.expander(title):
        st.write(f"Difficulty: {session['difficulty']}")
        if session.get("final_report"):
            st.write(f"Final score: {session['final_report'].get('total_score', session.get('total_score'))}/10")
        for index, answer in enumerate(session.get("answers", []), start=1):
            st.markdown(f"**Answer {index}**")
            st.write(answer["question"]["question_text"])
            st.text_area(
                "User answer",
                value=answer.get("user_answer", ""),
                height=120,
                disabled=True,
                key=f"history_answer_{session['id']}_{answer['id']}",
            )
            if answer.get("evaluation"):
                render_evaluation(answer["evaluation"])
