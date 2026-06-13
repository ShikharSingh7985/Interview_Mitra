import os
import re
from copy import deepcopy
from statistics import mean
from typing import Any

from dotenv import load_dotenv

from . import prompts
from .utils import clamp_score, coerce_list, extract_json_object

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except ImportError:  # The app still runs with local fallbacks before dependencies are installed.
    ChatGoogleGenerativeAI = None


load_dotenv()

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

PUNCTUATION_FEEDBACK_MARKERS = [
    "punctuation",
    "comma",
    "commas",
    "period",
    "periods",
    "full stop",
    "full stops",
    "capitalization",
    "capitalisation",
    "paragraph",
    "run-on",
    "run on",
]

TRANSCRIPT_ARTIFACT_MARKERS = [
    "transcription",
    "speech recognition",
    "speech-to-text",
    "misheard",
    "misrecognized",
    "misrecognised",
    "typo",
    "instead of",
    "incorrect word choice",
    "incorrect word choices",
    "replace '",
    "change '",
    "correct '",
    "rephrase the sentence",
    "grammatically incoherent",
    "right circular",
    "balance sheet",
    "when it was cheese",
    "rack instead of rag",
    "modes instead of nodes",
]

ASR_PHRASE_FIXES = {
    "right circular": "right subtree",
    "right circle": "right subtree",
    "left circular": "left subtree",
    "balance sheet": "balanced tree",
    "when it was cheese": "valid bst",
    "in the country": "in the tree",
    "equation stack": "recursion stack",
    "energy pipe": "rag pipeline",
    "energy pipeline": "rag pipeline",
}

TOKEN_ALIASES = {
    "rag": {"rag", "rack", "retrieval augmented generation"},
    "retrieval": {"retrieval", "retrieve", "retrieves", "retrieved", "search", "fetch", "lookup"},
    "chunking": {"chunking", "chunk", "chunks", "segment", "segments", "split", "splitting"},
    "embeddings": {"embedding", "embeddings", "vector", "vectors", "semantic"},
    "generation": {"generation", "generate", "generated", "generative", "answer", "response"},
    "grounded": {"grounded", "grounding", "context", "evidence", "source", "sources"},
    "node": {"node", "nodes", "mode", "modes"},
    "subtree": {"subtree", "subtrees", "surface"},
    "complexity": {"complexity", "time", "space", "big", "o"},
    "bound": {"bound", "bounds", "minimum", "maximum", "min", "max", "range"},
    "traversal": {"traversal", "traverse", "traversing", "recursive", "recursion"},
}


def _get_llm():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or ChatGoogleGenerativeAI is None:
        return None
    return ChatGoogleGenerativeAI(
        model=MODEL_NAME,
        temperature=0.35,
        google_api_key=api_key,
    )


def _invoke_json(prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
    llm = _get_llm()
    result = deepcopy(fallback)
    if llm is None:
        result["source"] = "local_fallback"
        return result

    try:
        response = llm.invoke(prompt)
        content = getattr(response, "content", str(response))
        parsed = extract_json_object(content)
        if parsed:
            parsed["source"] = "gemini"
            return parsed
        result["llm_error"] = "Gemini did not return valid JSON."
    except Exception as exc:
        result["llm_error"] = str(exc)
    result["source"] = "local_fallback"
    return result


def _topic_points(topic: str) -> list[str]:
    mapping = {
        "DSA Interview": ["approach", "time complexity", "space complexity", "edge cases"],
        "Machine Learning Interview": ["intuition", "training process", "metrics", "limitations"],
        "AI Engineering Interview": ["system design", "model choice", "latency", "monitoring"],
        "GenAI / RAG Interview": ["retrieval", "chunking", "embeddings", "grounded generation"],
        "Web Development Interview": ["architecture", "API design", "database", "security"],
        "HR Interview": ["situation", "action", "result", "learning"],
        "Resume-Based Interview": ["project context", "your role", "technical decisions", "impact"],
    }
    return mapping.get(topic, ["concept", "example", "trade-off", "conclusion"])


def _fallback_question(topic: str, difficulty: str, context: str | None = None) -> dict[str, Any]:
    if context:
        question = f"Based on your previous answer, can you explain one deeper trade-off related to {topic}?"
    else:
        question_map = {
            "DSA Interview": "Explain how you would solve a two-sum style problem and analyze its complexity.",
            "Machine Learning Interview": "Explain bias and variance with a practical example.",
            "AI Engineering Interview": "How would you design a reliable API around an LLM feature?",
            "GenAI / RAG Interview": "Explain how a RAG pipeline works from document upload to final answer.",
            "Web Development Interview": "Explain how a frontend, backend, and database work together in a web app.",
            "HR Interview": "Tell me about a challenging project and how you handled it.",
            "Resume-Based Interview": "Pick one project from your resume and explain the problem, your role, and the impact.",
        }
        question = question_map.get(topic, f"Explain an important concept from {topic}.")
    return {
        "question_text": question,
        "expected_key_points": _topic_points(topic),
        "topic_tag": topic,
        "difficulty": difficulty,
    }


def normalize_question(data: dict[str, Any], topic: str, difficulty: str) -> dict[str, Any]:
    fallback = _fallback_question(topic, difficulty)
    return {
        "question_text": str(data.get("question_text") or fallback["question_text"]),
        "expected_key_points": coerce_list(data.get("expected_key_points") or fallback["expected_key_points"]),
        "topic_tag": str(data.get("topic_tag") or topic),
        "difficulty": str(data.get("difficulty") or difficulty),
    }


def generate_question(topic: str, difficulty: str, context: str | None = None) -> dict[str, Any]:
    fallback = _fallback_question(topic, difficulty, context)
    prompt = prompts.question_generation_prompt(topic, difficulty, context)
    return normalize_question(_invoke_json(prompt, fallback), topic, difficulty)


def _normalize_for_matching(text: str) -> str:
    normalized = text.lower()
    for wrong, right in ASR_PHRASE_FIXES.items():
        normalized = normalized.replace(wrong, right)
    return normalized


def _stem_token(token: str) -> str:
    token = token.lower().strip(".,:;!?()[]{}\"'")
    if token.endswith("'s"):
        token = token[:-2]
    for suffix in ["ing", "edly", "edly", "ed", "es", "s"]:
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def _content_tokens(text: str) -> list[str]:
    stop_words = {
        "about",
        "after",
        "also",
        "answer",
        "based",
        "before",
        "being",
        "between",
        "could",
        "describe",
        "does",
        "each",
        "explain",
        "from",
        "have",
        "interview",
        "into",
        "only",
        "question",
        "should",
        "that",
        "their",
        "then",
        "there",
        "this",
        "what",
        "when",
        "where",
        "which",
        "with",
        "would",
        "your",
    }
    normalized = _normalize_for_matching(text)
    tokens = re.findall(r"[a-z0-9+#]+", normalized)
    return [_stem_token(token) for token in tokens if len(token) > 2 and token not in stop_words]


def _token_variants(token: str) -> set[str]:
    stemmed = _stem_token(token)
    variants = {stemmed}
    for canonical, aliases in TOKEN_ALIASES.items():
        alias_tokens = {_stem_token(alias) for alias in aliases if " " not in alias}
        if stemmed == canonical or stemmed in alias_tokens:
            variants.update(alias_tokens)
            variants.add(canonical)
    return variants


def _point_is_covered(point: str, answer_tokens: set[str], normalized_answer: str) -> bool:
    if point.lower() in normalized_answer:
        return True
    point_tokens = _content_tokens(point)
    if not point_tokens:
        return False
    matches = 0
    for token in point_tokens:
        if _token_variants(token) & answer_tokens:
            matches += 1
    needed_matches = 1 if len(point_tokens) <= 2 else 2
    return matches >= needed_matches


def _covered_points(answer: str, expected_key_points: list[str]) -> tuple[list[str], list[str]]:
    normalized_answer = _normalize_for_matching(answer)
    answer_tokens = set()
    for token in _content_tokens(answer):
        answer_tokens.update(_token_variants(token))
    covered = []
    missing = []
    for point in expected_key_points:
        if _point_is_covered(point, answer_tokens, normalized_answer):
            covered.append(point)
        else:
            missing.append(point)
    return covered, missing


def _coverage_score(answer: str, expected_key_points: list[str]) -> float:
    if not expected_key_points:
        return 6.5 if len(answer.split()) >= 20 else 5.0
    covered, _missing = _covered_points(answer, expected_key_points)
    coverage_ratio = len(covered) / max(len(expected_key_points), 1)
    length_bonus = 0.8 if len(answer.split()) >= 35 else 0
    return 4.5 + (coverage_ratio * 4.5) + length_bonus


def _fallback_evaluation(question: str, expected_key_points: list[str], answer: str) -> dict[str, Any]:
    word_count = len(answer.split())
    technical = clamp_score(_coverage_score(answer, expected_key_points))
    covered, missing = _covered_points(answer, expected_key_points)
    coverage_ratio = len(covered) / max(len(expected_key_points), 1) if expected_key_points else 0.6
    completeness = clamp_score(4.5 + min(word_count / 35, 2.5) + (coverage_ratio * 2.5))
    structure = clamp_score(
        6
        + (1 if any(x in answer.lower() for x in ["first", "then", "because", "for example", "finally"]) else 0)
        + (0.7 if word_count >= 35 else 0)
    )
    english = clamp_score(6.5 + min(word_count / 60, 1.5))
    confidence = clamp_score(6.2 + (1.0 if word_count >= 35 else 0) + (0.5 if coverage_ratio >= 0.6 else 0))
    overall = clamp_score(mean([technical, completeness, structure, english, confidence]))
    improved = (
        "A strong interview answer would briefly define the concept, explain the core steps, "
        "mention trade-offs or complexity, and close with a practical example."
    )
    mistakes = []
    if word_count < 20:
        mistakes.append("The answer is quite short; add one example or one implementation detail.")
    if technical < 7:
        mistakes.append("Make the missing technical points more explicit.")
    if not mistakes:
        mistakes.append("No major issue detected in the spoken answer; make the explanation slightly more structured.")
    return {
        "overall_score": overall,
        "technical_correctness_score": technical,
        "english_clarity_score": english,
        "structure_score": structure,
        "confidence_score": confidence,
        "completeness_score": completeness,
        "what_user_did_well": ["You attempted the answer and touched the main topic."],
        "mistakes": mistakes,
        "missing_points": missing[:3],
        "grammar_improvements": ["Use clear spoken connectors such as first, then, because, and finally when explaining steps."],
        "improved_interview_answer": improved,
        "hinglish_to_professional_english_version": improved,
        "follow_up_questions": [f"Can you give a practical example related to this question: {question}"],
        "recommended_next_topic": expected_key_points[0] if expected_key_points else "core fundamentals",
    }


def _is_transcript_artifact_feedback(item: str) -> bool:
    text = item.lower()
    markers = PUNCTUATION_FEEDBACK_MARKERS + TRANSCRIPT_ARTIFACT_MARKERS
    return any(marker in text for marker in markers)


def _filter_feedback(items: Any) -> list[str]:
    return [item for item in coerce_list(items) if not _is_transcript_artifact_feedback(item)]


def normalize_evaluation(data: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    merged = {**fallback, **{key: value for key, value in data.items() if value not in (None, "")}}
    original_feedback = []
    for field in ["what_user_did_well", "mistakes", "missing_points", "grammar_improvements"]:
        original_feedback.extend(coerce_list(data.get(field)))
    had_transcript_artifact_feedback = any(_is_transcript_artifact_feedback(item) for item in original_feedback)

    score_fields = [
        "overall_score",
        "technical_correctness_score",
        "english_clarity_score",
        "structure_score",
        "confidence_score",
        "completeness_score",
    ]
    for field in score_fields:
        merged[field] = clamp_score(merged.get(field))

    if had_transcript_artifact_feedback:
        for field in [
            "technical_correctness_score",
            "english_clarity_score",
            "structure_score",
            "confidence_score",
            "completeness_score",
        ]:
            merged[field] = max(merged[field], clamp_score(fallback.get(field)))

    for field in ["what_user_did_well", "missing_points", "follow_up_questions"]:
        merged[field] = coerce_list(merged.get(field))
    merged["mistakes"] = _filter_feedback(merged.get("mistakes"))
    merged["grammar_improvements"] = _filter_feedback(merged.get("grammar_improvements"))

    if not merged["grammar_improvements"]:
        merged["grammar_improvements"] = [
            "No major spoken grammar issue detected. Focus on clear phrasing and technical precision."
        ]
    if not merged["mistakes"]:
        merged["mistakes"] = ["No major issue detected after ignoring speech-to-text punctuation artifacts."]

    merged["overall_score"] = clamp_score(
        mean(
            [
                merged["technical_correctness_score"],
                merged["english_clarity_score"],
                merged["structure_score"],
                merged["confidence_score"],
                merged["completeness_score"],
            ]
        )
    )
    for field in [
        "improved_interview_answer",
        "hinglish_to_professional_english_version",
        "recommended_next_topic",
    ]:
        merged[field] = str(merged.get(field) or "")
    return merged


def evaluate_answer(question: str, expected_key_points: list[str], answer: str) -> dict[str, Any]:
    fallback = _fallback_evaluation(question, expected_key_points, answer)
    prompt = prompts.answer_evaluation_prompt(question, expected_key_points, answer)
    return normalize_evaluation(_invoke_json(prompt, fallback), fallback)


def improve_hinglish(text: str) -> dict[str, Any]:
    fallback = {
        "corrected_professional_english": (
            "In professional terms, I would explain the concept step by step, using clear technical vocabulary "
            "and a concise example."
        ),
        "short_version": "I can explain the concept clearly with its purpose, process, and example.",
        "detailed_interview_version": (
            "A detailed interview answer should start with a definition, explain how it works, mention why it is useful, "
            "and end with an example from a project or real system."
        ),
        "common_grammar_mistakes": ["Avoid mixing verb tenses in the same sentence.", "Use articles such as a, an, and the carefully."],
        "pronunciation_tips": ["Slow down on key technical words and pause after each important idea."],
    }
    prompt = prompts.hinglish_improvement_prompt(text)
    data = _invoke_json(prompt, fallback)
    return {
        "corrected_professional_english": str(data.get("corrected_professional_english") or fallback["corrected_professional_english"]),
        "short_version": str(data.get("short_version") or fallback["short_version"]),
        "detailed_interview_version": str(data.get("detailed_interview_version") or fallback["detailed_interview_version"]),
        "common_grammar_mistakes": coerce_list(data.get("common_grammar_mistakes") or fallback["common_grammar_mistakes"]),
        "pronunciation_tips": coerce_list(data.get("pronunciation_tips") or fallback["pronunciation_tips"]),
    }


def generate_resume_questions(resume_text: str, difficulty: str) -> list[dict[str, Any]]:
    fallback_questions = []
    skills = ["Python", "FastAPI", "Streamlit", "LangChain", "RAG", "Machine Learning", "SQL", "React"]
    found = [skill for skill in skills if skill.lower() in resume_text.lower()] or ["your main project"]
    for index, skill in enumerate(found[:5], start=1):
        fallback_questions.append(
            {
                "question_text": f"Your resume mentions {skill}. Explain one project where you used it and the impact you created.",
                "expected_key_points": ["project context", "your contribution", "technical decision", "result"],
                "topic_tag": skill,
                "difficulty": difficulty,
            }
        )
    while len(fallback_questions) < 5:
        fallback_questions.append(
            {
                "question_text": "Explain the most technically challenging project from your resume.",
                "expected_key_points": ["problem", "approach", "tools", "learning"],
                "topic_tag": "Resume project",
                "difficulty": difficulty,
            }
        )
    prompt = prompts.resume_questions_prompt(resume_text, difficulty)
    data = _invoke_json(prompt, {"questions": fallback_questions})
    questions = data.get("questions", fallback_questions)
    return [normalize_question(question, "Resume-Based Interview", difficulty) for question in questions[:5]]


def generate_final_report(session_summary: dict[str, Any]) -> dict[str, Any]:
    scores = [
        item.get("overall_score", 0)
        for item in session_summary.get("answers", [])
        if isinstance(item.get("overall_score", 0), (int, float))
    ]
    avg_score = clamp_score(mean(scores)) if scores else 0
    fallback = {
        "total_score": avg_score,
        "strengths": ["You completed the mock interview flow."],
        "weaknesses": ["Keep improving answer depth, structure, and English clarity."],
        "topic_wise_performance": ["Review the topics where your score was below 7."],
        "communication_feedback": "Use a simple structure: definition, explanation, example, and conclusion.",
        "technical_feedback": "Revise missing key points and practice explaining trade-offs.",
        "suggested_7_day_improvement_plan": [
            "Day 1: Review weak technical topics.",
            "Day 2: Practice short English explanations.",
            "Day 3: Record answers and check clarity.",
            "Day 4: Practice project-based questions.",
            "Day 5: Revise complexity, metrics, and trade-offs.",
            "Day 6: Take another mock interview.",
            "Day 7: Polish final answers and confidence.",
        ],
    }
    prompt = prompts.final_report_prompt(session_summary)
    data = _invoke_json(prompt, fallback)
    return {
        "total_score": clamp_score(data.get("total_score", fallback["total_score"])),
        "strengths": coerce_list(data.get("strengths") or fallback["strengths"]),
        "weaknesses": coerce_list(data.get("weaknesses") or fallback["weaknesses"]),
        "topic_wise_performance": coerce_list(data.get("topic_wise_performance") or fallback["topic_wise_performance"]),
        "communication_feedback": str(data.get("communication_feedback") or fallback["communication_feedback"]),
        "technical_feedback": str(data.get("technical_feedback") or fallback["technical_feedback"]),
        "suggested_7_day_improvement_plan": coerce_list(
            data.get("suggested_7_day_improvement_plan") or fallback["suggested_7_day_improvement_plan"]
        ),
    }
