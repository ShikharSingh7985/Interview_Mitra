import json
import re
import tempfile
from pathlib import Path
from typing import Any


def dumps_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True)


def loads_json(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def coerce_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        parts = re.split(r"\n|;|\|", value)
        return [part.strip(" -") for part in parts if part.strip(" -")]
    return [str(value)]


def clamp_score(value: Any) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        score = 0.0
    return max(0.0, min(10.0, round(score, 1)))


def extract_json_object(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError:
        return None


def _recognize_audio_data(audio_data: Any) -> str:
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    try:
        return recognizer.recognize_google(audio_data, language="en-IN")
    except sr.UnknownValueError as exc:
        raise RuntimeError("Could not understand the recording. Please try again or type the answer.") from exc
    except sr.RequestError as exc:
        raise RuntimeError("Speech service is unavailable. Please use text input fallback.") from exc


def _recognize_audio_data_in_chunks(
    audio_bytes: bytes,
    sample_rate: int,
    sample_width: int,
    chunk_seconds: int = 45,
) -> str:
    import speech_recognition as sr

    if not audio_bytes:
        raise RuntimeError("No audio data was received. Please record again or type the answer.")

    bytes_per_second = int(sample_rate) * int(sample_width)
    chunk_size = max(bytes_per_second * chunk_seconds, 1)
    recognizer = sr.Recognizer()
    transcripts = []

    for start in range(0, len(audio_bytes), chunk_size):
        chunk = audio_bytes[start : start + chunk_size]
        if not chunk:
            continue
        audio_data = sr.AudioData(chunk, int(sample_rate), int(sample_width))
        try:
            text = recognizer.recognize_google(audio_data, language="en-IN")
        except sr.UnknownValueError:
            continue
        except sr.RequestError as exc:
            raise RuntimeError("Speech service is unavailable. Please use text input fallback.") from exc
        if text.strip():
            transcripts.append(text.strip())

    if not transcripts:
        raise RuntimeError("Could not understand the recording. Please try again or type the answer.")
    return " ".join(transcripts)


def _recognize_audio_file_in_chunks(wav_path: Path, chunk_seconds: int = 45) -> str:
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    transcripts = []

    with sr.AudioFile(str(wav_path)) as source:
        duration = getattr(source, "DURATION", None)
        if duration and duration <= chunk_seconds + 10:
            audio = recognizer.record(source)
            return _recognize_audio_data(audio)

        while True:
            audio = recognizer.record(source, duration=chunk_seconds)
            if not getattr(audio, "frame_data", b""):
                break
            try:
                text = recognizer.recognize_google(audio, language="en-IN")
            except sr.UnknownValueError:
                continue
            except sr.RequestError as exc:
                raise RuntimeError("Speech service is unavailable. Please use text input fallback.") from exc
            if text.strip():
                transcripts.append(text.strip())

    if not transcripts:
        raise RuntimeError("Could not understand the recording. Please try again or type the answer.")
    return " ".join(transcripts)


def _looks_like_pcm_container(audio_bytes: bytes) -> bool:
    return (
        audio_bytes.startswith(b"RIFF")
        or audio_bytes.startswith(b"FORM")
        or audio_bytes.startswith(b"fLaC")
    )


def _suffix_from_audio(audio_bytes: bytes, filename: str, audio_format: str | None) -> str:
    if audio_format:
        return f".{audio_format.lower().lstrip('.')}"
    if audio_bytes.startswith(b"\x1a\x45\xdf\xa3"):
        return ".webm"
    if _looks_like_pcm_container(audio_bytes):
        return Path(filename).suffix.lower() or ".wav"
    return Path(filename).suffix.lower() or ".webm"


def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str = "answer.wav",
    sample_rate: int | None = None,
    sample_width: int | None = None,
    audio_format: str | None = None,
) -> str:
    try:
        import speech_recognition as sr
    except ImportError as exc:
        raise RuntimeError("SpeechRecognition is not installed. Use text input fallback.") from exc

    if sample_rate and sample_width and not _looks_like_pcm_container(audio_bytes):
        try:
            return _recognize_audio_data_in_chunks(audio_bytes, int(sample_rate), int(sample_width))
        except RuntimeError:
            raise
        except Exception:
            # Some browsers return a full encoded file even with metadata. Try the file path next.
            pass

    suffix = _suffix_from_audio(audio_bytes, filename, audio_format)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
        input_path = Path(temp_dir) / f"input{suffix}"
        wav_path = Path(temp_dir) / "input.wav"
        input_path.write_bytes(audio_bytes)

        if suffix in {".wav", ".aiff", ".aif", ".flac"} and _looks_like_pcm_container(audio_bytes):
            wav_path = input_path
        else:
            try:
                from pydub import AudioSegment

                AudioSegment.from_file(input_path).export(wav_path, format="wav")
            except Exception as exc:
                raise RuntimeError(
                    "Could not convert this audio format. Install ffmpeg or type the answer manually."
                ) from exc

        try:
            return _recognize_audio_file_in_chunks(wav_path)
        except ValueError as exc:
            raise RuntimeError(
                "This browser audio format could not be read. Please try recording again or type the answer manually."
            ) from exc
