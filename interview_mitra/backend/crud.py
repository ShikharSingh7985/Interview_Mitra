from datetime import datetime
from statistics import mean

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models
from .utils import dumps_json, loads_json


def get_user(db: Session, user_id: int) -> models.User | None:
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_or_create_user(db: Session, name: str) -> models.User:
    clean_name = name.strip() or "Guest"
    user = db.query(models.User).filter(func.lower(models.User.name) == clean_name.lower()).first()
    if user:
        return user
    user = models.User(name=clean_name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_session(db: Session, user_id: int, topic: str, difficulty: str, mode: str) -> models.InterviewSession:
    session = models.InterviewSession(
        user_id=user_id,
        topic=topic,
        difficulty=difficulty,
        mode=mode,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: Session, session_id: int) -> models.InterviewSession | None:
    return db.query(models.InterviewSession).filter(models.InterviewSession.id == session_id).first()


def get_question(db: Session, question_id: int) -> models.Question | None:
    return db.query(models.Question).filter(models.Question.id == question_id).first()


def get_session_question_count(db: Session, session_id: int) -> int:
    return db.query(models.Question).filter(models.Question.session_id == session_id).count()


def get_session_answer_count(db: Session, session_id: int) -> int:
    return db.query(models.Answer).filter(models.Answer.session_id == session_id).count()


def create_question(
    db: Session,
    session_id: int,
    question_data: dict,
    order_number: int,
) -> models.Question:
    question = models.Question(
        session_id=session_id,
        question_text=question_data["question_text"],
        expected_key_points_json=dumps_json(question_data.get("expected_key_points", [])),
        topic_tag=question_data.get("topic_tag", "General"),
        difficulty=question_data.get("difficulty", "Beginner"),
        order_number=order_number,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def create_answer(
    db: Session,
    session_id: int,
    question_id: int,
    user_answer: str,
    transcript_text: str | None,
    improved_answer: str | None,
) -> models.Answer:
    answer = models.Answer(
        session_id=session_id,
        question_id=question_id,
        user_answer=user_answer,
        transcript_text=transcript_text,
        improved_answer=improved_answer,
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer


def create_evaluation(db: Session, answer_id: int, evaluation_data: dict) -> models.Evaluation:
    evaluation = models.Evaluation(
        answer_id=answer_id,
        overall_score=evaluation_data["overall_score"],
        technical_correctness_score=evaluation_data["technical_correctness_score"],
        english_clarity_score=evaluation_data["english_clarity_score"],
        structure_score=evaluation_data["structure_score"],
        confidence_score=evaluation_data["confidence_score"],
        completeness_score=evaluation_data["completeness_score"],
        what_user_did_well=dumps_json(evaluation_data.get("what_user_did_well", [])),
        mistakes=dumps_json(evaluation_data.get("mistakes", [])),
        missing_points=dumps_json(evaluation_data.get("missing_points", [])),
        grammar_improvements=dumps_json(evaluation_data.get("grammar_improvements", [])),
        improved_interview_answer=evaluation_data.get("improved_interview_answer", ""),
        hinglish_to_professional_english_version=evaluation_data.get("hinglish_to_professional_english_version", ""),
        follow_up_questions_json=dumps_json(evaluation_data.get("follow_up_questions", [])),
        recommended_next_topic=evaluation_data.get("recommended_next_topic", ""),
        raw_json=dumps_json(evaluation_data),
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def complete_session(db: Session, session_id: int, total_score: float, final_report: dict) -> models.InterviewSession:
    session = get_session(db, session_id)
    if session:
        session.completed_at = datetime.utcnow()
        session.total_score = total_score
        session.final_report_json = dumps_json(final_report)
        db.commit()
        db.refresh(session)
    return session


def serialize_question(question: models.Question) -> dict:
    return {
        "id": question.id,
        "question_text": question.question_text,
        "expected_key_points": loads_json(question.expected_key_points_json, []),
        "topic_tag": question.topic_tag,
        "difficulty": question.difficulty,
        "order_number": question.order_number,
    }


def serialize_evaluation(evaluation: models.Evaluation | None) -> dict | None:
    if not evaluation:
        return None
    return {
        "id": evaluation.id,
        "overall_score": evaluation.overall_score,
        "technical_correctness_score": evaluation.technical_correctness_score,
        "english_clarity_score": evaluation.english_clarity_score,
        "structure_score": evaluation.structure_score,
        "confidence_score": evaluation.confidence_score,
        "completeness_score": evaluation.completeness_score,
        "what_user_did_well": loads_json(evaluation.what_user_did_well, []),
        "mistakes": loads_json(evaluation.mistakes, []),
        "missing_points": loads_json(evaluation.missing_points, []),
        "grammar_improvements": loads_json(evaluation.grammar_improvements, []),
        "improved_interview_answer": evaluation.improved_interview_answer,
        "hinglish_to_professional_english_version": evaluation.hinglish_to_professional_english_version,
        "follow_up_questions": loads_json(evaluation.follow_up_questions_json, []),
        "recommended_next_topic": evaluation.recommended_next_topic,
        "created_at": evaluation.created_at.isoformat(),
    }


def serialize_answer(answer: models.Answer) -> dict:
    return {
        "id": answer.id,
        "question": serialize_question(answer.question),
        "user_answer": answer.user_answer,
        "transcript_text": answer.transcript_text,
        "improved_answer": answer.improved_answer,
        "created_at": answer.created_at.isoformat(),
        "evaluation": serialize_evaluation(answer.evaluation),
    }


def serialize_session(session: models.InterviewSession, include_answers: bool = True) -> dict:
    evaluations = [answer.evaluation for answer in session.answers if answer.evaluation]
    avg_score = round(mean([item.overall_score for item in evaluations]), 1) if evaluations else None
    return {
        "id": session.id,
        "user_id": session.user_id,
        "topic": session.topic,
        "difficulty": session.difficulty,
        "mode": session.mode,
        "started_at": session.started_at.isoformat(),
        "completed_at": session.completed_at.isoformat() if session.completed_at else None,
        "total_score": session.total_score if session.total_score is not None else avg_score,
        "final_report": loads_json(session.final_report_json, None),
        "answers": [serialize_answer(answer) for answer in session.answers] if include_answers else [],
    }


def list_user_sessions(db: Session, user_id: int) -> list[dict]:
    sessions = (
        db.query(models.InterviewSession)
        .filter(models.InterviewSession.user_id == user_id)
        .order_by(models.InterviewSession.started_at.desc())
        .all()
    )
    return [serialize_session(session) for session in sessions]


def session_summary(db: Session, session_id: int) -> dict:
    session = get_session(db, session_id)
    if not session:
        return {"answers": []}
    answers = []
    for answer in session.answers:
        evaluation = serialize_evaluation(answer.evaluation) or {}
        answers.append(
            {
                "question": answer.question.question_text,
                "answer": answer.user_answer,
                "topic_tag": answer.question.topic_tag,
                "overall_score": evaluation.get("overall_score", 0),
                "technical_score": evaluation.get("technical_correctness_score", 0),
                "english_score": evaluation.get("english_clarity_score", 0),
            }
        )
    return {
        "topic": session.topic,
        "difficulty": session.difficulty,
        "mode": session.mode,
        "answers": answers,
    }


def analytics_for_user(db: Session, user_id: int) -> dict:
    sessions = list_user_sessions(db, user_id)
    rows = (
        db.query(models.Evaluation, models.InterviewSession.topic, models.Answer.user_answer, models.Question.question_text)
        .join(models.Answer, models.Evaluation.answer_id == models.Answer.id)
        .join(models.InterviewSession, models.Answer.session_id == models.InterviewSession.id)
        .join(models.Question, models.Answer.question_id == models.Question.id)
        .filter(models.InterviewSession.user_id == user_id)
        .order_by(models.Evaluation.created_at.asc())
        .all()
    )

    scores = [row.Evaluation.overall_score for row in rows]
    topic_scores: dict[str, list[float]] = {}
    for row in rows:
        topic_scores.setdefault(row.topic, []).append(row.Evaluation.overall_score)

    topic_averages = {topic: round(mean(values), 1) for topic, values in topic_scores.items()}
    best_topic = max(topic_averages, key=topic_averages.get) if topic_averages else "No data yet"
    weakest_topic = min(topic_averages, key=topic_averages.get) if topic_averages else "No data yet"

    weak_area_scores = {
        "Technical correctness": [row.Evaluation.technical_correctness_score for row in rows],
        "English clarity": [row.Evaluation.english_clarity_score for row in rows],
        "Confidence": [row.Evaluation.confidence_score for row in rows],
        "Structure": [row.Evaluation.structure_score for row in rows],
        "Completeness": [row.Evaluation.completeness_score for row in rows],
    }
    weak_areas = [
        {"area": area, "average_score": round(mean(values), 1)}
        for area, values in weak_area_scores.items()
        if values
    ]
    weak_areas.sort(key=lambda item: item["average_score"])

    return {
        "total_sessions": len(sessions),
        "total_answers": len(rows),
        "average_score": round(mean(scores), 1) if scores else 0,
        "best_topic": best_topic,
        "weakest_topic": weakest_topic,
        "topic_averages": topic_averages,
        "weak_areas": weak_areas,
        "score_history": [
            {
                "attempt": index + 1,
                "topic": row.topic,
                "score": row.Evaluation.overall_score,
            }
            for index, row in enumerate(rows)
        ],
        "recent_answers": [
            {
                "question": row.question_text,
                "answer": row.user_answer,
                "score": row.Evaluation.overall_score,
                "topic": row.topic,
            }
            for row in rows[-5:][::-1]
        ],
        "improvement_suggestions": [
            f"Focus next on {weak_areas[0]['area']}." if weak_areas else "Complete one practice answer to unlock suggestions.",
            f"Revise {weakest_topic} with two spoken answers." if weakest_topic != "No data yet" else "Start with any interview mode.",
        ],
    }

