from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class UserRead(BaseModel):
    id: int
    name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenerateQuestionRequest(BaseModel):
    topic: str
    difficulty: str
    context: str | None = None


class QuestionResponse(BaseModel):
    question_text: str
    expected_key_points: list[str]
    topic_tag: str
    difficulty: str


class EvaluateAnswerRequest(BaseModel):
    user_id: int
    topic: str
    difficulty: str
    question: str
    expected_key_points: list[str] = []
    topic_tag: str | None = None
    answer_text: str
    transcript_text: str | None = None
    session_id: int | None = None
    question_id: int | None = None
    mode: str = "Practice Interview"


class MockStartRequest(BaseModel):
    user_id: int
    topic: str
    difficulty: str


class MockAnswerRequest(BaseModel):
    user_id: int
    session_id: int
    question_id: int
    answer_text: str
    transcript_text: str | None = None


class HinglishImproveRequest(BaseModel):
    text: str


class AnalyticsResponse(BaseModel):
    total_sessions: int
    total_answers: int
    average_score: float
    best_topic: str
    weakest_topic: str
    topic_averages: dict[str, float]
    weak_areas: list[dict[str, Any]]
    score_history: list[dict[str, Any]]
    recent_answers: list[dict[str, Any]]
    improvement_suggestions: list[str]

