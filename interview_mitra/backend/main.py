from statistics import mean

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import crud, interview_service, models, resume_service, schemas
from .database import engine, get_db
from .utils import loads_json, transcribe_audio_bytes


models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Interview Mitra API",
    description="AI voice coach backend for technical interview practice.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/")
def api_home():
    return {
        "app": "Interview Mitra API",
        "status": "running",
        "docs": "http://127.0.0.1:8000/docs",
        "health": "http://127.0.0.1:8000/health",
        "frontend": "Run Streamlit separately at http://127.0.0.1:8501",
    }


@app.post("/users", response_model=schemas.UserRead)
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    return crud.get_or_create_user(db, payload.name)


@app.get("/users/{user_id}/sessions")
def get_user_sessions(user_id: int, db: Session = Depends(get_db)):
    if not crud.get_user(db, user_id):
        raise HTTPException(status_code=404, detail="User not found.")
    return {"sessions": crud.list_user_sessions(db, user_id)}


@app.post("/generate-question", response_model=schemas.QuestionResponse)
def generate_question(payload: schemas.GenerateQuestionRequest):
    return interview_service.generate_question(
        topic=payload.topic,
        difficulty=payload.difficulty,
        context=payload.context,
    )


@app.post("/evaluate-answer")
def evaluate_answer(payload: schemas.EvaluateAnswerRequest, db: Session = Depends(get_db)):
    if not crud.get_user(db, payload.user_id):
        raise HTTPException(status_code=404, detail="User not found.")
    if not payload.answer_text.strip():
        raise HTTPException(status_code=400, detail="Answer text is required.")

    session = crud.get_session(db, payload.session_id) if payload.session_id else None
    if session is None:
        session = crud.create_session(
            db,
            user_id=payload.user_id,
            topic=payload.topic,
            difficulty=payload.difficulty,
            mode=payload.mode,
        )

    question = crud.get_question(db, payload.question_id) if payload.question_id else None
    if question is None:
        order_number = crud.get_session_question_count(db, session.id) + 1
        question = crud.create_question(
            db,
            session_id=session.id,
            question_data={
                "question_text": payload.question,
                "expected_key_points": payload.expected_key_points,
                "topic_tag": payload.topic_tag or payload.topic,
                "difficulty": payload.difficulty,
            },
            order_number=order_number,
        )

    expected_points = loads_json(question.expected_key_points_json, payload.expected_key_points)
    evaluation_data = interview_service.evaluate_answer(
        question=question.question_text,
        expected_key_points=expected_points,
        answer=payload.answer_text,
    )
    answer = crud.create_answer(
        db,
        session_id=session.id,
        question_id=question.id,
        user_answer=payload.answer_text,
        transcript_text=payload.transcript_text,
        improved_answer=evaluation_data.get("improved_interview_answer"),
    )
    evaluation = crud.create_evaluation(db, answer_id=answer.id, evaluation_data=evaluation_data)

    return {
        "session_id": session.id,
        "question_id": question.id,
        "answer_id": answer.id,
        "evaluation": crud.serialize_evaluation(evaluation),
    }


@app.post("/mock-interview/start")
def start_mock_interview(payload: schemas.MockStartRequest, db: Session = Depends(get_db)):
    if not crud.get_user(db, payload.user_id):
        raise HTTPException(status_code=404, detail="User not found.")
    session = crud.create_session(
        db,
        user_id=payload.user_id,
        topic=payload.topic,
        difficulty=payload.difficulty,
        mode="Mock Interview",
    )
    question_data = interview_service.generate_question(payload.topic, payload.difficulty)
    question = crud.create_question(db, session.id, question_data, order_number=1)
    return {
        "session_id": session.id,
        "question_number": 1,
        "question": crud.serialize_question(question),
    }


@app.post("/mock-interview/answer")
def answer_mock_interview(payload: schemas.MockAnswerRequest, db: Session = Depends(get_db)):
    session = crud.get_session(db, payload.session_id)
    question = crud.get_question(db, payload.question_id)
    if not session or session.user_id != payload.user_id:
        raise HTTPException(status_code=404, detail="Mock session not found.")
    if not question or question.session_id != session.id:
        raise HTTPException(status_code=404, detail="Question not found for this session.")
    if not payload.answer_text.strip():
        raise HTTPException(status_code=400, detail="Answer text is required.")

    expected_points = loads_json(question.expected_key_points_json, [])
    evaluation_data = interview_service.evaluate_answer(
        question=question.question_text,
        expected_key_points=expected_points,
        answer=payload.answer_text,
    )
    answer = crud.create_answer(
        db,
        session.id,
        question.id,
        payload.answer_text,
        payload.transcript_text,
        evaluation_data.get("improved_interview_answer"),
    )
    evaluation = crud.create_evaluation(db, answer.id, evaluation_data)
    answered_count = crud.get_session_answer_count(db, session.id)

    if answered_count >= 5:
        summary = crud.session_summary(db, session.id)
        final_report = interview_service.generate_final_report(summary)
        total_score = final_report.get("total_score") or mean(
            [item["overall_score"] for item in summary.get("answers", [])]
        )
        crud.complete_session(db, session.id, total_score, final_report)
        return {
            "is_complete": True,
            "evaluation": crud.serialize_evaluation(evaluation),
            "final_report": final_report,
            "next_question": None,
        }

    follow_ups = evaluation_data.get("follow_up_questions") or []
    context = (
        f"Previous question: {question.question_text}\n"
        f"User answer: {payload.answer_text}\n"
        f"Suggested follow-up: {follow_ups[0] if follow_ups else ''}"
    )
    next_question_data = interview_service.generate_question(session.topic, session.difficulty, context=context)
    next_question = crud.create_question(
        db,
        session.id,
        next_question_data,
        order_number=crud.get_session_question_count(db, session.id) + 1,
    )
    return {
        "is_complete": False,
        "evaluation": crud.serialize_evaluation(evaluation),
        "final_report": None,
        "next_question": crud.serialize_question(next_question),
    }


@app.post("/resume/upload")
async def upload_resume(
    file: UploadFile = File(...),
    difficulty: str = Form("Intermediate"),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF resume.")
    resume_bytes = await file.read()
    try:
        resume_text = resume_service.extract_text_from_pdf(resume_bytes)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    questions = interview_service.generate_resume_questions(resume_text, difficulty)
    return {
        "resume_text": resume_text,
        "questions": questions,
    }


@app.post("/hinglish/improve")
def improve_hinglish(payload: schemas.HinglishImproveRequest):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Text is required.")
    return interview_service.improve_hinglish(payload.text)


@app.post("/transcribe-audio")
async def transcribe_audio(
    file: UploadFile = File(...),
    sample_rate: int | None = Form(None),
    sample_width: int | None = Form(None),
    audio_format: str | None = Form(None),
):
    audio_bytes = await file.read()
    try:
        transcript = transcribe_audio_bytes(
            audio_bytes,
            file.filename,
            sample_rate=sample_rate,
            sample_width=sample_width,
            audio_format=audio_format,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"transcript": transcript}


@app.get("/analytics/{user_id}", response_model=schemas.AnalyticsResponse)
def analytics(user_id: int, db: Session = Depends(get_db)):
    if not crud.get_user(db, user_id):
        raise HTTPException(status_code=404, detail="User not found.")
    return crud.analytics_for_user(db, user_id)
