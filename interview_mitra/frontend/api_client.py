import os
from typing import Any

import requests
from dotenv import load_dotenv


load_dotenv()

API_BASE_URL = os.getenv("INTERVIEW_MITRA_API_URL", "http://127.0.0.1:8000").rstrip("/")


def _api_url(path: str) -> str:
    return f"{API_BASE_URL}{path}"


def request_json(method: str, path: str, **kwargs) -> dict[str, Any] | None:
    try:
        response = requests.request(method, _api_url(path), timeout=360, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Could not connect to the FastAPI backend. Start it with: uvicorn backend.main:app --reload"}
    except requests.exceptions.Timeout:
        return {"error": "The backend request timed out. Please try again."}
    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        return {"error": str(detail)}
    except requests.exceptions.RequestException as exc:
        return {"error": str(exc)}


def create_user(name: str) -> dict[str, Any] | None:
    return request_json("POST", "/users", json={"name": name})


def get_sessions(user_id: int) -> dict[str, Any] | None:
    return request_json("GET", f"/users/{user_id}/sessions")


def get_analytics(user_id: int) -> dict[str, Any] | None:
    return request_json("GET", f"/analytics/{user_id}")


def generate_question(topic: str, difficulty: str, context: str | None = None) -> dict[str, Any] | None:
    return request_json(
        "POST",
        "/generate-question",
        json={"topic": topic, "difficulty": difficulty, "context": context},
    )


def evaluate_answer(payload: dict[str, Any]) -> dict[str, Any] | None:
    return request_json("POST", "/evaluate-answer", json=payload)


def start_mock(payload: dict[str, Any]) -> dict[str, Any] | None:
    return request_json("POST", "/mock-interview/start", json=payload)


def answer_mock(payload: dict[str, Any]) -> dict[str, Any] | None:
    return request_json("POST", "/mock-interview/answer", json=payload)


def upload_resume(uploaded_file, difficulty: str) -> dict[str, Any] | None:
    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
    data = {"difficulty": difficulty}
    return request_json("POST", "/resume/upload", files=files, data=data)


def improve_hinglish(text: str) -> dict[str, Any] | None:
    return request_json("POST", "/hinglish/improve", json={"text": text})


def transcribe_audio(
    audio_bytes: bytes,
    filename: str = "answer.wav",
    sample_rate: int | None = None,
    sample_width: int | None = None,
    audio_format: str | None = None,
) -> dict[str, Any] | None:
    data: dict[str, str] = {}
    if sample_rate:
        data["sample_rate"] = str(sample_rate)
    if sample_width:
        data["sample_width"] = str(sample_width)
    if audio_format:
        data["audio_format"] = audio_format
    mime_type = "audio/wav" if (audio_format or "").lower() == "wav" else "application/octet-stream"
    files = {"file": (filename, audio_bytes, mime_type)}
    return request_json("POST", "/transcribe-audio", files=files, data=data)
