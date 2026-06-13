from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sessions = relationship("InterviewSession", back_populates="user")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    topic = Column(String(120), nullable=False)
    difficulty = Column(String(60), nullable=False)
    mode = Column(String(80), nullable=False, default="Practice Interview")
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    total_score = Column(Float, nullable=True)
    final_report_json = Column(Text, nullable=True)

    user = relationship("User", back_populates="sessions")
    questions = relationship(
        "Question",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="Question.order_number",
    )
    answers = relationship(
        "Answer",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="Answer.created_at",
    )


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    expected_key_points_json = Column(Text, nullable=False, default="[]")
    topic_tag = Column(String(120), nullable=False)
    difficulty = Column(String(60), nullable=False)
    order_number = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    session = relationship("InterviewSession", back_populates="questions")
    answers = relationship("Answer", back_populates="question")


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    user_answer = Column(Text, nullable=False)
    transcript_text = Column(Text, nullable=True)
    improved_answer = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    session = relationship("InterviewSession", back_populates="answers")
    question = relationship("Question", back_populates="answers")
    evaluation = relationship(
        "Evaluation",
        back_populates="answer",
        cascade="all, delete-orphan",
        uselist=False,
    )


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True, index=True)
    answer_id = Column(Integer, ForeignKey("answers.id"), nullable=False, unique=True)
    overall_score = Column(Float, nullable=False, default=0)
    technical_correctness_score = Column(Float, nullable=False, default=0)
    english_clarity_score = Column(Float, nullable=False, default=0)
    structure_score = Column(Float, nullable=False, default=0)
    confidence_score = Column(Float, nullable=False, default=0)
    completeness_score = Column(Float, nullable=False, default=0)
    what_user_did_well = Column(Text, nullable=True)
    mistakes = Column(Text, nullable=True)
    missing_points = Column(Text, nullable=True)
    grammar_improvements = Column(Text, nullable=True)
    improved_interview_answer = Column(Text, nullable=True)
    hinglish_to_professional_english_version = Column(Text, nullable=True)
    follow_up_questions_json = Column(Text, nullable=False, default="[]")
    recommended_next_topic = Column(String(160), nullable=True)
    raw_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    answer = relationship("Answer", back_populates="evaluation")

