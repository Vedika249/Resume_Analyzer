from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import pdfplumber
import io, re, string
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
import numpy as np

# Download required NLTK data on startup
nltk.download("punkt", quiet=True)
nltk.download("stopwords", quiet=True)
nltk.download("wordnet", quiet=True)
nltk.download("punkt_tab", quiet=True)

app = FastAPI(title="Resume Analyzer API (Free - No API Key)", version="2.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

lemmatizer = WordNetLemmatizer()

# ── Comprehensive skill & keyword bank ──────────────────────────────────────
TECH_SKILLS = [
    # Languages
    "python","java","javascript","typescript","c++","c#","golang","rust","kotlin","swift",
    "php","ruby","scala","r","matlab","perl","bash","shell","powershell","sql","html","css",
    # Frontend
    "react","angular","vue","nextjs","redux","webpack","sass","tailwind","bootstrap","jquery",
    # Backend
    "nodejs","express","django","flask","fastapi","spring","laravel","rails","graphql","rest","api",
    # Databases
    "mysql","postgresql","mongodb","redis","elasticsearch","sqlite","oracle","cassandra","dynamodb",
    # Cloud & DevOps
    "aws","azure","gcp","docker","kubernetes","terraform","ansible","jenkins","gitlab","github",
    "cicd","linux","nginx","apache","microservices","serverless",
    # Data & ML
    "machine learning","deep learning","tensorflow","pytorch","keras","pandas","numpy","scikit-learn",
    "nlp","computer vision","data science","spark","hadoop","tableau","powerbi",
    # Generative AI & LLMs
    "langchain","llamaindex","huggingface","transformers","rag","retrieval augmented generation",
    "llm","large language models","llama","gpt","openai","groq","prompt engineering",
    "vector database","faiss","pinecone","chroma","embeddings","semantic search",
    "fine-tuning","ner","named entity recognition","bertopic","ragas",
    # Soft skills
    "communication","teamwork","leadership","problem solving","agile","scrum","project management",
    "analytical","critical thinking","collaboration","time management",
    # Other tech
    "git","jira","confluence","figma","photoshop","unit testing","tdd","oop","mvc","microservices",
    "streamlit","vercel","postman"
]

IMPROVEMENT_TEMPLATES = [
    "Add quantifiable achievements (e.g. 'Improved performance by 40%') rather than vague descriptions.",
    "Include a dedicated 'Skills' section listing all technical tools and languages clearly.",
    "Tailor your resume summary/objective to mirror the job description's language.",
    "Add relevant certifications or online courses to bridge skill gaps identified.",
    "Use strong action verbs (built, designed, led, optimized) to start each bullet point.",
    "Ensure your resume contains all major keywords from the job description for ATS parsing.",
    "Add links to GitHub, portfolio, or LinkedIn to showcase real project experience.",
    "Highlight collaborative projects and cross-team contributions to show teamwork.",
    "Specify the scale and impact of your work (team size, user base, data volume).",
    "Structure your experience in reverse-chronological order with consistent formatting.",
]


# ── Text utilities ───────────────────────────────────────────────────────────
def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def tokenize_and_lemmatize(text: str) -> list[str]:
    stop_words = set(stopwords.words("english"))
    tokens = word_tokenize(clean_text(text))
    return [lemmatizer.lemmatize(t) for t in tokens if t not in stop_words and len(t) > 2]

def extract_skills(text: str) -> set[str]:
    text_lower = text.lower()
    found = set()
    for skill in TECH_SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)
    return found

def extract_keywords_tfidf(text: str, top_n: int = 15) -> list[str]:
    sentences = [s.strip() for s in re.split(r"[.\n]", text) if len(s.strip()) > 20]
    if not sentences:
        sentences = [text]
    try:
        vec = TfidfVectorizer(max_features=top_n * 2, stop_words="english", ngram_range=(1, 2))
        vec.fit_transform(sentences)
        feature_names = vec.get_feature_names_out()
        tfidf_scores = np.asarray(vec.transform(sentences).mean(axis=0)).flatten()
        top_indices = tfidf_scores.argsort()[::-1][:top_n]
        return [feature_names[i] for i in top_indices]
    except Exception:
        tokens = tokenize_and_lemmatize(text)
        return list(dict.fromkeys(tokens))[:top_n]

def compute_tfidf_score(resume: str, jd: str) -> float:
    try:
        vec = TfidfVectorizer(stop_words="english")
        tfidf = vec.fit_transform([clean_text(resume), clean_text(jd)])
        score = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]
        return round(float(score) * 100, 2)
    except Exception:
        return 0.0

def keyword_overlap_score(resume: str, jd: str) -> float:
    r_tokens = set(tokenize_and_lemmatize(resume))
    j_tokens = set(tokenize_and_lemmatize(jd))
    if not j_tokens:
        return 0.0
    overlap = r_tokens & j_tokens
    return round(len(overlap) / len(j_tokens) * 100, 2)

def skill_match_score(matched: set, missing: set) -> float:
    total = len(matched) + len(missing)
    if total == 0:
        return 50.0
    return round(len(matched) / total * 100, 2)


# ── PDF extraction ───────────────────────────────────────────────────────────
def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            return "\n".join(p.extract_text() or "" for p in pdf.pages).strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF extraction failed: {e}")


# ── Core analysis ─────────────────────────────────────────────────────────────
def analyze(resume_text: str, job_description: str) -> dict:
    resume_skills  = extract_skills(resume_text)
    jd_skills      = extract_skills(job_description)

    matched_skills = sorted(resume_skills & jd_skills)
    missing_skills = sorted(jd_skills - resume_skills)
    partial_skills = sorted(
        s for s in (resume_skills - jd_skills)
        if any(s in k or k in s for k in jd_skills)
    )[:6]

    tfidf_sim   = compute_tfidf_score(resume_text, job_description)
    kw_overlap  = keyword_overlap_score(resume_text, job_description)
    skill_sim   = skill_match_score(set(matched_skills), set(missing_skills))

    # Blended score
    raw_score = (tfidf_sim * 0.35) + (kw_overlap * 0.35) + (skill_sim * 0.30)
    score = max(5, min(98, int(round(raw_score))))

    if score >= 75: level = "Excellent"
    elif score >= 55: level = "Good"
    elif score >= 35: level = "Fair"
    else: level = "Poor"

    # ATS sub-scores
    format_score = min(95, 50 + (10 if "experience" in resume_text.lower() else 0)
                              + (10 if "education" in resume_text.lower() else 0)
                              + (10 if "skills" in resume_text.lower() else 0)
                              + (10 if len(resume_text) > 500 else 0)
                              + (5  if "@" in resume_text else 0))

    ats_categories = [
        {"name": "Keyword Match",        "score": min(100, int(kw_overlap * 1.2))},
        {"name": "Format & Structure",   "score": format_score},
        {"name": "Experience Relevance", "score": min(100, int(tfidf_sim * 1.3))},
        {"name": "Skills Alignment",     "score": int(skill_sim)},
    ]

    # Top JD keywords
    jd_keywords  = extract_keywords_tfidf(job_description, top_n=15)
    resume_lower = resume_text.lower()
    top_keywords = [{"word": kw, "found": kw.lower() in resume_lower} for kw in jd_keywords]

    # Summary
    pct_skills_matched = int(skill_sim)
    if level == "Excellent":
        summary = f"Strong match! Your resume aligns well with {pct_skills_matched}% of the required skills."
    elif level == "Good":
        summary = f"Good alignment with {pct_skills_matched}% skill coverage. A few targeted additions will strengthen it."
    elif level == "Fair":
        summary = f"Moderate match. You cover {pct_skills_matched}% of the required skills — focus on the missing ones."
    else:
        summary = f"Low match ({pct_skills_matched}% skills found). Consider tailoring your resume significantly to this role."

    # Pick the most relevant improvements
    improvements = []
    if missing_skills:
        improvements.append(f"Add these missing skills to your resume: {', '.join(missing_skills[:5])}.")
    improvements += [IMPROVEMENT_TEMPLATES[i] for i in range(min(4, len(IMPROVEMENT_TEMPLATES)))]
    improvements = improvements[:5]

    return {
        "score":          score,
        "level":          level,
        "summary":        summary,
        "matched_skills": matched_skills[:12],
        "missing_skills": missing_skills[:10],
        "partial_skills": partial_skills,
        "improvements":   improvements,
        "ats_categories": ats_categories,
        "top_keywords":   top_keywords,
    }


# ── Routes ────────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"message": "Resume Analyzer API (Free — No API Key Required)", "version": "2.1.0"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/analyze")
async def analyze_resume(
    job_description: str  = Form(...),
    resume_text:     str  = Form(default=""),
    file: UploadFile      = File(default=None),
):
    extracted = resume_text.strip()

    if file and file.filename:
        data = await file.read()
        name = file.filename.lower()
        if name.endswith(".pdf"):
            extracted = extract_text_from_pdf(data)
        elif name.endswith(".txt"):
            extracted = data.decode("utf-8", errors="ignore").strip()
        elif name.endswith((".doc", ".docx")):
            try:
                import docx
                doc = docx.Document(io.BytesIO(data))
                extracted = "\n".join(p.text for p in doc.paragraphs)
            except Exception:
                extracted = data.decode("utf-8", errors="ignore").strip()

    if not extracted:
        raise HTTPException(status_code=400, detail="Please provide resume content (text or file).")
    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required.")

    result = analyze(extracted, job_description)
    return JSONResponse(content=result)