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
    render_question,
    reset_answer,
    setup_page,
    show_api_error,
)


setup_page("Practice Interview")
user_id = ensure_user()
if not user_id:
    st.stop()

left, right = st.columns(2)
topic = left.selectbox("Interview mode", TOPICS, key="practice_topic")
difficulty = right.selectbox("Difficulty", DIFFICULTIES, index=1, key="practice_difficulty")

if st.button("Generate question", type="primary"):
    result = api.generate_question(topic, difficulty)
    if not show_api_error(result):
        st.session_state["practice_question"] = result
        st.session_state.pop("practice_result", None)
        reset_answer("practice")

question = st.session_state.get("practice_question")
if question:
    render_question(question)
    answer = answer_input("practice")
    if st.button("Submit answer", type="primary"):
        if not answer.strip():
            st.warning("Please record, transcribe, or type an answer first.")
        else:
            result = api.evaluate_answer(
                {
                    "user_id": user_id,
                    "topic": topic,
                    "difficulty": difficulty,
                    "question": question["question_text"],
                    "expected_key_points": question.get("expected_key_points", []),
                    "topic_tag": question.get("topic_tag", topic),
                    "answer_text": answer,
                    "transcript_text": answer,
                    "mode": "Practice Interview",
                }
            )
            if not show_api_error(result):
                st.session_state["practice_result"] = result

if st.session_state.get("practice_result"):
    render_evaluation(st.session_state["practice_result"]["evaluation"])
