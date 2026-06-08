from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import anthropic
import pdfplumber
import io
import json
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Resume Analyzer API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            text = ""
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        return text.strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to extract PDF text: {str(e)}")


def analyze_with_claude(resume_text: str, job_description: str) -> dict:
    prompt = f"""You are an expert resume analyzer and career coach. Analyze the resume against the job description below.

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}

Respond ONLY with valid JSON (no markdown, no explanation, no backticks). The JSON must follow this exact schema:
{{
  "score": <integer 0-100>,
  "level": <"Excellent"|"Good"|"Fair"|"Poor">,
  "summary": <string, 1-2 sentences about overall match>,
  "matched_skills": [<list of skills/keywords found in both resume and JD, max 12>],
  "missing_skills": [<list of required skills from JD missing in resume, max 10>],
  "partial_skills": [<list of skills mentioned but not strongly evidenced, max 6>],
  "improvements": [<list of 5 specific, actionable improvement suggestions as strings>],
  "ats_categories": [
    {{"name": "Keyword Match", "score": <0-100>}},
    {{"name": "Format & Structure", "score": <0-100>}},
    {{"name": "Experience Relevance", "score": <0-100>}},
    {{"name": "Skills Alignment", "score": <0-100>}}
  ],
  "top_keywords": [<list of 15 important keywords from JD, each as object: {{"word": <string>, "found": <boolean>}}>]
}}"""

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = message.content[0].text
    clean_text = raw_text.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(clean_text)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse AI response: {str(e)}")


@app.get("/")
async def root():
    return {"message": "Resume Analyzer API is running!", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/analyze")
async def analyze_resume(
    job_description: str = Form(...),
    resume_text: str = Form(default=""),
    file: UploadFile = File(default=None),
):
    extracted_text = resume_text.strip()

    if file and file.filename:
        file_bytes = await file.read()
        filename_lower = file.filename.lower()

        if filename_lower.endswith(".pdf"):
            extracted_text = extract_text_from_pdf(file_bytes)
        elif filename_lower.endswith(".txt"):
            extracted_text = file_bytes.decode("utf-8", errors="ignore").strip()
        elif filename_lower.endswith((".doc", ".docx")):
            try:
                extracted_text = file_bytes.decode("utf-8", errors="ignore").strip()
            except Exception:
                extracted_text = resume_text.strip()

    if not extracted_text:
        raise HTTPException(
            status_code=400,
            detail="Please provide resume content either as text or upload a file.",
        )

    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required.")

    result = analyze_with_claude(extracted_text, job_description)
    return JSONResponse(content=result)
