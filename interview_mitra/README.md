# Interview Mitra - AI Voice Coach for Technical Interviews

Interview Mitra is a beginner-friendly GenAI project for Indian students who understand technical concepts but want to explain them more confidently in professional English. It supports English, Hindi, and Hinglish answers, with microphone-first answer capture and editable transcription before evaluation.

## Features

- User dashboard with sessions, average score, and weak areas
- Practice modes for DSA, ML, AI Engineering, GenAI/RAG, Web Development, HR, and resume-based interviews
- Gemini-powered question generation with expected key points
- Microphone recording in Streamlit with text fallback
- AI answer evaluation with structured scores and improved interview answers
- Hinglish to professional interview English page
- Five-question mock interview flow with final report
- Resume PDF parsing and resume-based question generation
- SQLite progress tracking with SQLAlchemy
- Analytics with score history, weak topics, recent answers, and suggestions

## Tech Stack

- Frontend: Streamlit
- Backend: FastAPI
- LLM: Google Gemini through `langchain-google-genai`
- Orchestration: LangChain
- Database: SQLite with SQLAlchemy
- Environment: `python-dotenv`
- PDF parsing: PyMuPDF
- Speech-to-text: `streamlit-mic-recorder`, `SpeechRecognition`, and `pydub`

## Folder Structure

```text
interview_mitra/
  backend/
    main.py
    database.py
    models.py
    schemas.py
    crud.py
    gemini_service.py
    interview_service.py
    resume_service.py
    prompts.py
    utils.py
  frontend/
    streamlit_app.py
    pages/
      1_Practice_Interview.py
      2_Mock_Interview.py
      3_Resume_Based_Interview.py
      4_Hinglish_to_English.py
      5_Analytics.py
      6_Session_History.py
  data/
    interview_mitra.db
  requirements.txt
  .env.example
  README.md
  run_instructions.txt
```

## Setup on Windows

From `C:\Users\s4shi\Desktop\Interview_Mitra`:

```powershell
python -m venv invenv
.\invenv\Scripts\activate
cd interview_mitra
python -m pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and add your Google Gemini API key:

```env
GOOGLE_API_KEY=your_google_gemini_api_key_here
```

## Run the Backend

In one PowerShell window:

```powershell
cd C:\Users\s4shi\Desktop\Interview_Mitra\interview_mitra
..\invenv\Scripts\activate
uvicorn backend.main:app --reload
```

The API will run at:

```text
http://127.0.0.1:8000
```

API docs:

```text
http://127.0.0.1:8000/docs
```

## Run the Frontend

In a second PowerShell window:

```powershell
cd C:\Users\s4shi\Desktop\Interview_Mitra\interview_mitra
..\invenv\Scripts\activate
streamlit run frontend/streamlit_app.py
```

## Microphone Notes

The app records audio in Streamlit and sends it to the backend for transcription. If transcription fails because of browser permissions, audio format conversion, or internet access, the same answer box can be used as text fallback.

For some audio formats, `pydub` may need ffmpeg installed and available on PATH.

## Screenshots

Add screenshots here after running the app:

- Home dashboard
- Practice interview page
- Mock interview report
- Analytics page

## Future Improvements

- Add login and authentication
- Add downloadable PDF reports
- Add TTS playback for model answers
- Add more Indian campus interview templates
- Add local/offline speech recognition
- Add export to CSV for progress tracking

