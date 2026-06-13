from . import gemini_service


def generate_question(topic: str, difficulty: str, context: str | None = None) -> dict:
    return gemini_service.generate_question(topic=topic, difficulty=difficulty, context=context)


def evaluate_answer(question: str, expected_key_points: list[str], answer: str) -> dict:
    return gemini_service.evaluate_answer(
        question=question,
        expected_key_points=expected_key_points,
        answer=answer,
    )


def improve_hinglish(text: str) -> dict:
    return gemini_service.improve_hinglish(text)


def generate_resume_questions(resume_text: str, difficulty: str) -> list[dict]:
    return gemini_service.generate_resume_questions(resume_text, difficulty)


def generate_final_report(session_summary: dict) -> dict:
    return gemini_service.generate_final_report(session_summary)

