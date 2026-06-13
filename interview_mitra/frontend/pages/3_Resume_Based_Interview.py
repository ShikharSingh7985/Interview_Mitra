from pathlib import Path
import sys

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend import api_client as api
from frontend.ui_helpers import (
    DIFFICULTIES,
    answer_input,
    ensure_user,
    render_evaluation,
    render_question,
    reset_answer,
    setup_page,
    show_api_error,
)


setup_page("Resume-Based Interview")
user_id = ensure_user()
if not user_id:
    st.stop()

difficulty = st.selectbox("Difficulty", DIFFICULTIES, index=1)
uploaded_file = st.file_uploader("Upload resume PDF", type=["pdf"])

if st.button("Generate resume questions", type="primary", disabled=uploaded_file is None):
    result = api.upload_resume(uploaded_file, difficulty)
    if not show_api_error(result):
        st.session_state["resume_text"] = result["resume_text"]
        st.session_state["resume_questions"] = result["questions"]
        st.session_state.pop("resume_result", None)
        reset_answer("resume")

if st.session_state.get("resume_text"):
    with st.expander("Extracted resume text"):
        st.text(st.session_state["resume_text"][:5000])

questions = st.session_state.get("resume_questions", [])
if questions:
    selected_index = st.selectbox(
        "Choose a resume question",
        range(len(questions)),
        format_func=lambda index: questions[index]["question_text"],
    )
    question = questions[selected_index]
    render_question(question)
    answer = answer_input("resume")
    if st.button("Submit resume answer", type="primary"):
        if not answer.strip():
            st.warning("Please record, transcribe, or type an answer first.")
        else:
            result = api.evaluate_answer(
                {
                    "user_id": user_id,
                    "topic": "Resume-Based Interview",
                    "difficulty": difficulty,
                    "question": question["question_text"],
                    "expected_key_points": question.get("expected_key_points", []),
                    "topic_tag": question.get("topic_tag", "Resume"),
                    "answer_text": answer,
                    "transcript_text": answer,
                    "mode": "Resume-Based Interview",
                }
            )
            if not show_api_error(result):
                st.session_state["resume_result"] = result

if st.session_state.get("resume_result"):
    render_evaluation(st.session_state["resume_result"]["evaluation"])
