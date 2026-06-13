from pathlib import Path
import sys

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend import api_client as api
from frontend.ui_helpers import (
    DIFFICULTIES,
    TOPICS,
    answer_input,
    ensure_user,
    render_evaluation,
    render_final_report,
    render_question,
    setup_page,
    show_api_error,
)


setup_page("Mock Interview")
user_id = ensure_user()
if not user_id:
    st.stop()

left, right = st.columns(2)
topic = left.selectbox("Interview mode", TOPICS, index=3, key="mock_topic")
difficulty = right.selectbox("Difficulty", DIFFICULTIES, index=1, key="mock_difficulty")

if st.button("Start new mock interview", type="primary"):
    result = api.start_mock({"user_id": user_id, "topic": topic, "difficulty": difficulty})
    if not show_api_error(result):
        st.session_state["mock_session_id"] = result["session_id"]
        st.session_state["mock_question"] = result["question"]
        st.session_state["mock_question_number"] = 1
        st.session_state.pop("mock_final_report", None)
        st.session_state.pop("mock_last_evaluation", None)
        st.rerun()

if st.session_state.get("mock_last_evaluation"):
    render_evaluation(st.session_state["mock_last_evaluation"])

if st.session_state.get("mock_final_report"):
    render_final_report(st.session_state["mock_final_report"])
    st.stop()

question = st.session_state.get("mock_question")
session_id = st.session_state.get("mock_session_id")

if question and session_id:
    st.subheader(f"Question {st.session_state.get('mock_question_number', 1)} of 5")
    render_question(question)
    answer_key = f"mock_{question['id']}"
    answer = answer_input(answer_key)
    if st.button("Submit and continue", type="primary"):
        if not answer.strip():
            st.warning("Please record, transcribe, or type an answer first.")
        else:
            result = api.answer_mock(
                {
                    "user_id": user_id,
                    "session_id": session_id,
                    "question_id": question["id"],
                    "answer_text": answer,
                    "transcript_text": answer,
                }
            )
            if not show_api_error(result):
                st.session_state["mock_last_evaluation"] = result["evaluation"]
                if result["is_complete"]:
                    st.session_state["mock_final_report"] = result["final_report"]
                    st.session_state.pop("mock_question", None)
                else:
                    st.session_state["mock_question"] = result["next_question"]
                    st.session_state["mock_question_number"] = st.session_state.get("mock_question_number", 1) + 1
                st.rerun()
else:
    st.info("Start a mock interview to begin the five-question flow.")
