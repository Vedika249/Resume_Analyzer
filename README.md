# Resume Analyzer — 100% Free, No API Key

AI-powered resume match scoring and skill gap analysis using **React + FastAPI + scikit-learn + spaCy + NLTK**.
No paid API key required. Runs entirely on your machine.

## Tech Stack

| Layer     | Technology                              |
|-----------|-----------------------------------------|
| Frontend  | React 18, Axios                         |
| Backend   | FastAPI, Uvicorn                        |
| NLP / ML  | scikit-learn (TF-IDF), NLTK, pdfplumber |
| PDF Parse | pdfplumber                              |

## Project Structure

```
resume-analyzer/
├── backend/
│   ├── main.py              # FastAPI app with NLP logic
│   └── requirements.txt     # Python dependencies (all free)
└── frontend/
    ├── public/index.html
    ├── src/
    │   ├── App.js
    │   ├── App.css
    │   └── index.js
    └── package.json
```

---

## Setup & Run

### Prerequisites
- Python 3.9+
- Node.js 18+

---

### Step 1 — Backend

```bash
cd resume-analyzer/backend

# Create virtual environment
python -m venv venv

# Activate
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install all free libraries
pip install -r requirements.txt

# Start server
uvicorn main:app --reload --port 8000
```

The first run downloads small NLTK data files (~5 MB) automatically.
Backend runs at: http://localhost:8000

---

### Step 2 — Frontend

Open a **new terminal**:

```bash
cd resume-analyzer/frontend

npm install
npm start
```

Frontend runs at: http://localhost:3000

---

## Usage

1. Open http://localhost:3000
2. Upload a resume (PDF / TXT / DOCX) or paste text
3. Paste the job description
4. Click **Analyze Match**
5. Get your score, skill gaps, ATS breakdown, and improvement tips — instantly

---

## How It Works (No API Key!)

| Feature              | Method                                               |
|----------------------|------------------------------------------------------|
| Match Score          | TF-IDF cosine similarity + keyword overlap + skill match (blended) |
| Skill Extraction     | Regex over a 60+ skill keyword bank                  |
| Missing Skills       | Set difference: JD skills − Resume skills            |
| ATS Breakdown        | Rule-based scoring on structure + keyword density    |
| JD Keywords          | TF-IDF top-15 keywords from job description          |
| Improvement Tips     | Dynamic tips based on detected gaps                  |
| PDF Extraction       | pdfplumber (100% local)                              |

---

## API Endpoints

| Method | Endpoint  | Description          |
|--------|-----------|----------------------|
| GET    | /         | Info                 |
| GET    | /health   | Health check         |
| POST   | /analyze  | Analyze resume vs JD |

---

## Troubleshooting

**ModuleNotFoundError** → Make sure your virtualenv is activated and `pip install -r requirements.txt` ran

**Port 8000 in use** → `uvicorn main:app --reload --port 8001`  
Then update `frontend/package.json` → `"proxy": "http://localhost:8001"`

**CORS errors** → Confirm both servers are running simultaneously

**PDF shows 0 skills** → Paste text directly; some scanned PDFs have no extractable text
