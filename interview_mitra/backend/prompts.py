def question_generation_prompt(topic: str, difficulty: str, context: str | None = None) -> str:
    context_block = f"\nContext to adapt the question:\n{context}\n" if context else ""
    return f"""
You are Interview Mitra, a technical interview coach for Indian students.
Generate one interview question for this mode:
Topic: {topic}
Difficulty: {difficulty}
{context_block}

Return only valid JSON with this exact shape:
{{
  "question_text": "clear interview question",
  "expected_key_points": ["point 1", "point 2", "point 3"],
  "topic_tag": "short topic tag",
  "difficulty": "{difficulty}"
}}
"""


def answer_evaluation_prompt(question: str, expected_key_points: list[str], answer: str) -> str:
    return f"""
You are an expert interviewer and English communication coach.
Evaluate the answer fairly for a student who may answer in English, Hindi, or Hinglish.
The answer may be an automatic speech-to-text transcript of a spoken answer.

Important evaluation rules:
- Evaluate the intended spoken answer, not written punctuation.
- Do not reduce marks for missing commas, full stops, capitalization, or paragraph breaks.
- Do not list "add punctuation", "missing commas", "missing periods", or "run-on sentence because of punctuation" as grammar mistakes.
- Be forgiving of obvious speech-recognition mistakes for technical terms when the intended meaning is clear.
  Examples: "rack" may mean "RAG", "modes" may mean "nodes", "balance sheet" may mean "balanced tree", "right circular" may mean "right subtree".
- Grammar feedback should focus only on genuine spoken-English issues: wrong tense, wrong word order, subject-verb agreement, unclear phrasing, repeated fillers, or incorrect technical word usage.
- Technical correctness should be based on semantic coverage of the idea, not exact keyword matching.
- If the transcript is badly misrecognized, mention that the user should edit the transcript before submitting, but do not punish punctuation.
- A strong answer that correctly explains the concept should receive a high technical score even if the transcript has no punctuation.

Question:
{question}

Expected key points:
{expected_key_points}

User answer:
{answer}

Return only valid JSON with this exact shape:
{{
  "overall_score": 0,
  "technical_correctness_score": 0,
  "english_clarity_score": 0,
  "structure_score": 0,
  "confidence_score": 0,
  "completeness_score": 0,
  "what_user_did_well": ["specific positive point"],
  "mistakes": ["specific mistake"],
  "missing_points": ["missing concept"],
  "grammar_improvements": ["grammar correction"],
  "improved_interview_answer": "professional interview answer in English",
  "hinglish_to_professional_english_version": "natural professional English version of the answer",
  "follow_up_questions": ["one follow-up question", "another follow-up question"],
  "recommended_next_topic": "next topic to study"
}}
"""


def hinglish_improvement_prompt(text: str) -> str:
    return f"""
Convert this rough Hindi/Hinglish technical explanation into confident interview English.

Input:
{text}

Return only valid JSON with this exact shape:
{{
  "corrected_professional_english": "polished answer",
  "short_version": "short interview answer",
  "detailed_interview_version": "detailed interview answer",
  "common_grammar_mistakes": ["mistake and correction"],
  "pronunciation_tips": ["simple pronunciation tip"]
}}
"""


def resume_questions_prompt(resume_text: str, difficulty: str) -> str:
    return f"""
You are an interviewer. Read this resume text and generate five interview questions.
Focus on projects, skills, internships, technologies, and achievements.
Difficulty: {difficulty}

Resume text:
{resume_text[:6000]}

Return only valid JSON with this exact shape:
{{
  "questions": [
    {{
      "question_text": "question",
      "expected_key_points": ["point 1", "point 2"],
      "topic_tag": "resume skill",
      "difficulty": "{difficulty}"
    }}
  ]
}}
"""


def final_report_prompt(session_summary: dict) -> str:
    return f"""
Create a final mock interview report from this session summary.

Session summary:
{session_summary}

Return only valid JSON with this exact shape:
{{
  "total_score": 0,
  "strengths": ["strength"],
  "weaknesses": ["weakness"],
  "topic_wise_performance": ["topic feedback"],
  "communication_feedback": "communication feedback",
  "technical_feedback": "technical feedback",
  "suggested_7_day_improvement_plan": ["Day 1 plan", "Day 2 plan", "Day 3 plan", "Day 4 plan", "Day 5 plan", "Day 6 plan", "Day 7 plan"]
}}
"""
