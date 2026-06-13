from typing import Any

import streamlit as st

from frontend import api_client as api


TOPICS = [
    "DSA Interview",
    "Machine Learning Interview",
    "AI Engineering Interview",
    "GenAI / RAG Interview",
    "Web Development Interview",
    "HR Interview",
    "Resume-Based Interview",
]

DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]


def setup_page(title: str) -> None:
    st.set_page_config(page_title=f"{title} | Interview Mitra", layout="wide")
    st.title(title)


def show_api_error(result: dict[str, Any] | None) -> bool:
    if not result:
        st.error("No response from backend.")
        return True
    if result.get("error"):
        st.error(result["error"])
        return True
    return False


def ensure_user() -> int | None:
    st.sidebar.header("Profile")
    default_name = st.session_state.get("user_name", "")
    name = st.sidebar.text_input("Name", value=default_name, key="profile_name_input")
    if st.sidebar.button("Save profile", key="save_profile_button"):
        result = api.create_user(name)
        if not show_api_error(result):
            st.session_state["user_id"] = result["id"]
            st.session_state["user_name"] = result["name"]
            st.sidebar.success(f"Active: {result['name']}")

    if st.session_state.get("user_id"):
        st.sidebar.success(f"Active: {st.session_state.get('user_name', 'User')}")
        return int(st.session_state["user_id"])

    st.info("Enter your name in the sidebar to start.")
    return None


def render_question(question: dict[str, Any]) -> None:
    st.subheader("Question")
    st.write(question["question_text"])
    cols = st.columns(2)
    cols[0].caption(f"Topic: {question.get('topic_tag', 'General')}")
    cols[1].caption(f"Difficulty: {question.get('difficulty', 'Beginner')}")
    with st.expander("Expected key points"):
        for point in question.get("expected_key_points", []):
            st.markdown(f"- {point}")


def answer_input(key_prefix: str, label: str = "Transcribed or typed answer") -> str:
    answer_key = f"{key_prefix}_answer_text"
    st.subheader("Voice answer")
    try:
        from streamlit_mic_recorder import mic_recorder

        audio = mic_recorder(
            start_prompt="Start recording",
            stop_prompt="Stop recording",
            just_once=False,
            use_container_width=True,
            format="wav",
            key=f"{key_prefix}_mic",
        )
    except Exception as exc:
        audio = None
        st.warning(f"Microphone recorder is unavailable: {exc}")

    if isinstance(audio, dict) and audio.get("bytes"):
        audio_bytes = audio["bytes"]
        st.audio(audio_bytes, format="audio/wav")
        if st.button("Transcribe recording", key=f"{key_prefix}_transcribe"):
            audio_format = str(audio.get("format") or "wav")
            result = api.transcribe_audio(
                audio_bytes,
                filename=f"answer.{audio_format}",
                sample_rate=audio.get("sample_rate"),
                sample_width=audio.get("sample_width"),
                audio_format=audio_format,
            )
            if not show_api_error(result):
                st.session_state[answer_key] = result.get("transcript", "")
                st.rerun()

    return st.text_area(
        label,
        key=answer_key,
        height=180,
        placeholder="Your answer appears here after transcription, or you can type it directly.",
    )


def reset_answer(key_prefix: str) -> None:
    st.session_state.pop(f"{key_prefix}_answer_text", None)


def render_score_cards(evaluation: dict[str, Any]) -> None:
    score_items = [
        ("Overall", evaluation.get("overall_score", 0)),
        ("Technical", evaluation.get("technical_correctness_score", 0)),
        ("English", evaluation.get("english_clarity_score", 0)),
        ("Structure", evaluation.get("structure_score", 0)),
        ("Confidence", evaluation.get("confidence_score", 0)),
        ("Completeness", evaluation.get("completeness_score", 0)),
    ]
    cols = st.columns(3)
    for index, (label, score) in enumerate(score_items):
        with cols[index % 3]:
            st.metric(label, f"{score}/10")
            st.progress(min(float(score) / 10, 1.0))


def render_list(title: str, items: list[str]) -> None:
    if not items:
        return
    st.markdown(f"**{title}**")
    for item in items:
        st.markdown(f"- {item}")


def render_evaluation(evaluation: dict[str, Any]) -> None:
    st.subheader("Evaluation")
    render_score_cards(evaluation)
    left, right = st.columns(2)
    with left:
        render_list("What went well", evaluation.get("what_user_did_well", []))
        render_list("Missing points", evaluation.get("missing_points", []))
        render_list("Follow-up questions", evaluation.get("follow_up_questions", []))
    with right:
        render_list("Mistakes", evaluation.get("mistakes", []))
        render_list("Grammar improvements", evaluation.get("grammar_improvements", []))
        if evaluation.get("recommended_next_topic"):
            st.markdown(f"**Recommended next topic:** {evaluation['recommended_next_topic']}")

    st.markdown("**Improved interview answer**")
    st.write(evaluation.get("improved_interview_answer", ""))
    st.markdown("**Professional English version**")
    st.write(evaluation.get("hinglish_to_professional_english_version", ""))


def render_final_report(report: dict[str, Any]) -> None:
    st.subheader("Final report")
    st.metric("Total score", f"{report.get('total_score', 0)}/10")
    render_list("Strengths", report.get("strengths", []))
    render_list("Weaknesses", report.get("weaknesses", []))
    render_list("Topic-wise performance", report.get("topic_wise_performance", []))
    st.markdown("**Communication feedback**")
    st.write(report.get("communication_feedback", ""))
    st.markdown("**Technical feedback**")
    st.write(report.get("technical_feedback", ""))
    render_list("7-day improvement plan", report.get("suggested_7_day_improvement_plan", []))
