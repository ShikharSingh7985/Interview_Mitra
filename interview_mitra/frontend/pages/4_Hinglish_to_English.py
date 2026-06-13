from pathlib import Path
import sys

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend import api_client as api
from frontend.ui_helpers import render_list, setup_page, show_api_error


setup_page("Hinglish to Interview English")

text = st.text_area(
    "Rough Hindi, Hinglish, or English explanation",
    height=180,
    placeholder="Example: Gradient descent mein hum loss ko kam karne ke liye weights update karte hain.",
)

if st.button("Improve answer", type="primary"):
    if not text.strip():
        st.warning("Please enter an explanation first.")
    else:
        result = api.improve_hinglish(text)
        if not show_api_error(result):
            st.session_state["hinglish_result"] = result

result = st.session_state.get("hinglish_result")
if result:
    st.subheader("Corrected professional English")
    st.write(result.get("corrected_professional_english", ""))
    st.subheader("Short version")
    st.write(result.get("short_version", ""))
    st.subheader("Detailed interview version")
    st.write(result.get("detailed_interview_version", ""))
    render_list("Common grammar mistakes", result.get("common_grammar_mistakes", []))
    render_list("Pronunciation tips", result.get("pronunciation_tips", []))
