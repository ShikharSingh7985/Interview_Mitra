from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend import api_client as api
from frontend.ui_helpers import ensure_user, setup_page, show_api_error


setup_page("Analytics")
user_id = ensure_user()
if not user_id:
    st.stop()

analytics = api.get_analytics(user_id)
if show_api_error(analytics):
    st.stop()

cols = st.columns(4)
cols[0].metric("Total sessions", analytics["total_sessions"])
cols[1].metric("Total answers", analytics["total_answers"])
cols[2].metric("Average score", f"{analytics['average_score']}/10")
cols[3].metric("Weakest topic", analytics["weakest_topic"])

st.subheader("Score history")
history = analytics.get("score_history", [])
if history:
    history_df = pd.DataFrame(history)
    st.line_chart(history_df, x="attempt", y="score")
    st.dataframe(history_df, use_container_width=True, hide_index=True)
else:
    st.info("No score history yet.")

st.subheader("Topic performance")
topic_averages = analytics.get("topic_averages", {})
if topic_averages:
    topic_df = pd.DataFrame(
        [{"topic": topic, "average_score": score} for topic, score in topic_averages.items()]
    )
    st.bar_chart(topic_df, x="topic", y="average_score")
else:
    st.info("No topic data yet.")

st.subheader("Weak areas")
for item in analytics.get("weak_areas", []):
    st.write(f"{item['area']}: {item['average_score']}/10")
    st.progress(min(item["average_score"] / 10, 1.0))

st.subheader("Recent answers")
recent = analytics.get("recent_answers", [])
if recent:
    st.dataframe(pd.DataFrame(recent), use_container_width=True, hide_index=True)

st.subheader("Improvement suggestions")
for suggestion in analytics.get("improvement_suggestions", []):
    st.markdown(f"- {suggestion}")
