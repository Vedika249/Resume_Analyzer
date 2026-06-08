# Resume Analyzer

AI-powered resume match scoring and skill gap analysis using React + FastAPI + Claude AI.

## Project Structure

```
resume-analyzer/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Environment variables template
└── frontend/
    ├── public/
    │   └── index.html
    ├── src/
    │   ├── App.js           # Main React component
    │   ├── App.css          # Styles
    │   └── index.js         # Entry point
    └── package.json
```

## Prerequisites

- Python 3.9+
- Node.js 18+
- An Anthropic API key → https://console.anthropic.com

---

## Setup & Run

### Step 1 — Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up your API key
cp .env.example .env
# Open .env and replace: ANTHROPIC_API_KEY=your_actual_key_here

# Start the backend server
uvicorn main:app --reload --port 8000
```

Backend runs at: http://localhost:8000

### Step 2 — Frontend

Open a **new terminal**:

```bash
cd frontend

# Install dependencies
npm install

# Start the frontend
npm start
```

Frontend runs at: http://localhost:3000

---

## Usage

1. Open http://localhost:3000 in your browser
2. Upload a resume (PDF/TXT) or paste resume text
3. Paste the job description
4. Click **Analyze Match**
5. View your match score, skill gaps, ATS breakdown, and improvement tips

## API Endpoints

| Method | Endpoint  | Description             |
|--------|-----------|-------------------------|
| GET    | /         | Health check            |
| GET    | /health   | Health status           |
| POST   | /analyze  | Analyze resume vs JD    |

## Features

- PDF text extraction with pdfplumber
- AI-powered analysis via Claude (claude-opus-4-5)
- Match score 0–100
- Matched / missing / partial skills
- ATS score breakdown (4 categories)
- JD keyword detection
- 5 actionable improvement suggestions

## Troubleshooting

**CORS errors** → Make sure both servers are running (port 8000 and 3000)

**PDF not extracting** → Try pasting text directly as fallback

**API key error** → Check your `.env` file has the correct key and no extra spaces

**Port in use** → Change backend port: `uvicorn main:app --reload --port 8001`
and update `package.json` proxy to `"http://localhost:8001"`
