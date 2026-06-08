import React, { useState, useRef, useCallback } from "react";
import axios from "axios";
import "./App.css";

const LOADING_TEXTS = [
  "Extracting skills from resume...",
  "Parsing job requirements...",
  "Computing semantic similarity...",
  "Identifying skill gaps...",
  "Generating improvement tips...",
  "Calculating ATS score...",
];

function getScoreColor(score) {
  if (score >= 75) return "#16A34A";
  if (score >= 50) return "#D97706";
  return "#DC2626";
}

function ScoreRing({ score }) {
  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  const dash = (score / 100) * circumference;
  const color = getScoreColor(score);
  return (
    <div className="score-ring">
      <svg width="100" height="100" viewBox="0 0 100 100">
        <circle cx="50" cy="50" r={radius} fill="none" stroke="rgba(255,255,255,0.15)" strokeWidth="8" />
        <circle
          cx="50" cy="50" r={radius} fill="none"
          stroke={color} strokeWidth="8"
          strokeDasharray={`${dash.toFixed(1)} ${circumference.toFixed(1)}`}
          strokeLinecap="round"
        />
      </svg>
      <div className="score-num">
        {score}
        <div className="score-pct">/ 100</div>
      </div>
    </div>
  );
}

function ATSBar({ name, score }) {
  const color = getScoreColor(score);
  return (
    <div className="ats-bar">
      <div className="ats-bar-label"><span>{name}</span><span>{score}%</span></div>
      <div className="ats-bar-track">
        <div className="ats-bar-fill" style={{ width: `${score}%`, background: color }} />
      </div>
    </div>
  );
}

function Results({ data, onReset }) {
  const levelColors = { Excellent: "#16A34A", Good: "#0F3460", Fair: "#D97706", Poor: "#DC2626" };
  const lc = levelColors[data.level] || "#666";

  return (
    <div className="results">
      <div className="score-card">
        <ScoreRing score={data.score} />
        <div className="score-info">
          <div className="score-level" style={{ background: `${lc}22`, color: lc }}>
            {data.level} Match
          </div>
          <h2>Match Analysis</h2>
          <p>{data.summary}</p>
        </div>
      </div>

      <div className="sections-grid">
        <div className="section-card">
          <div className="section-title">✅ Matched Skills</div>
          <div className="skill-tags">
            {data.matched_skills?.length > 0
              ? data.matched_skills.map((s, i) => (
                  <span key={i} className="skill-tag match">✓ {s}</span>
                ))
              : <span className="empty-msg">No direct matches found</span>}
          </div>
          {data.partial_skills?.length > 0 && (
            <div style={{ marginTop: 10, paddingTop: 10, borderTop: "1px solid rgba(26,26,46,0.1)" }}>
              <div className="skill-tags">
                {data.partial_skills.map((s, i) => (
                  <span key={i} className="skill-tag partial">~ {s}</span>
                ))}
              </div>
            </div>
          )}
        </div>
        <div className="section-card">
          <div className="section-title">❌ Missing Skills</div>
          <div className="skill-tags">
            {data.missing_skills?.length > 0
              ? data.missing_skills.map((s, i) => (
                  <span key={i} className="skill-tag missing">✗ {s}</span>
                ))
              : <span className="empty-msg" style={{ color: "#16A34A" }}>No critical gaps found!</span>}
          </div>
        </div>
      </div>

      <div className="sections-grid">
        <div className="section-card">
          <div className="section-title">📊 ATS Score Breakdown</div>
          {data.ats_categories?.map((cat, i) => (
            <ATSBar key={i} name={cat.name} score={cat.score} />
          ))}
        </div>
        <div className="section-card">
          <div className="section-title">🔑 JD Keywords</div>
          <div className="keyword-legend">
            <span>Highlighted</span> = found in resume
          </div>
          <div className="keyword-density">
            {data.top_keywords?.map((kw, i) => (
              <span key={i} className={`kw-pill ${kw.found ? "found" : ""}`}>{kw.word}</span>
            ))}
          </div>
        </div>
      </div>

      <div className="section-full">
        <div className="section-title">💡 Improvement Suggestions</div>
        <ul className="improve-list">
          {data.improvements?.map((tip, i) => (
            <li key={i} className="improve-item">
              <span className="improve-num">{i + 1}</span>
              <span>{tip}</span>
            </li>
          ))}
        </ul>
      </div>

      <button className="reset-btn" onClick={onReset}>← Analyze Another Resume</button>
    </div>
  );
}

export default function App() {
  const [file, setFile] = useState(null);
  const [resumeText, setResumeText] = useState("");
  const [jobDesc, setJobDesc] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingTextIndex, setLoadingTextIndex] = useState(0);
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");
  const [dragover, setDragover] = useState(false);
  const fileInputRef = useRef(null);
  const loadingIntervalRef = useRef(null);

  const handleFile = useCallback((f) => {
    setFile(f);
    if (f.type === "text/plain" || f.name.endsWith(".txt")) {
      const reader = new FileReader();
      reader.onload = (e) => setResumeText(e.target.result);
      reader.readAsText(f);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDragover(false);
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  }, [handleFile]);

  const startLoading = () => {
    setLoadingTextIndex(0);
    let i = 0;
    loadingIntervalRef.current = setInterval(() => {
      i = (i + 1) % LOADING_TEXTS.length;
      setLoadingTextIndex(i);
    }, 1800);
  };

  const stopLoading = () => {
    clearInterval(loadingIntervalRef.current);
  };

  const handleAnalyze = async () => {
    if (!resumeText.trim() && !file) {
      setError("Please upload a resume or paste resume text.");
      return;
    }
    if (!jobDesc.trim()) {
      setError("Please enter a job description.");
      return;
    }
    setError("");
    setLoading(true);
    startLoading();

    try {
      const formData = new FormData();
      formData.append("job_description", jobDesc);
      formData.append("resume_text", resumeText);
      if (file) formData.append("file", file);

      const res = await axios.post("/analyze", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResults(res.data);
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || "Analysis failed. Please try again.";
      setError(msg);
    } finally {
      stopLoading();
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResults(null);
    setFile(null);
    setResumeText("");
    setJobDesc("");
    setError("");
  };

  return (
    <div className="app">
      <div className="header">
        <div>
          <h1>Resume Analyzer</h1>
          <p>AI-powered match scoring &amp; skill gap analysis</p>
        </div>
        <span className="badge">AI Powered</span>
      </div>

      {!results && (
        <>
          <div className="input-grid">
            <div className="card">
              <div className="card-label">📄 Resume (PDF or Text)</div>
              <div
                className={`drop-zone ${dragover ? "dragover" : ""}`}
                onDragOver={(e) => { e.preventDefault(); setDragover(true); }}
                onDragLeave={() => setDragover(false)}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.txt,.doc,.docx"
                  style={{ display: "none" }}
                  onChange={(e) => { if (e.target.files[0]) handleFile(e.target.files[0]); }}
                />
                <div className="drop-icon">⬆️</div>
                <div className="drop-text">
                  <strong>Click to upload</strong> or drag &amp; drop<br />
                  PDF, TXT, DOC supported
                </div>
              </div>
              {file && (
                <div className="file-selected">
                  <span>✅</span>
                  <div>
                    <div className="file-name">{file.name}</div>
                    <div className="file-size">{(file.size / 1024).toFixed(1)} KB</div>
                  </div>
                </div>
              )}
              <div style={{ marginTop: 12 }}>
                <div className="card-label" style={{ fontSize: 11, marginBottom: 6 }}>Or paste resume text</div>
                <textarea
                  value={resumeText}
                  onChange={(e) => setResumeText(e.target.value)}
                  placeholder="Paste resume content here..."
                  rows={5}
                />
              </div>
            </div>

            <div className="card">
              <div className="card-label">💼 Job Description</div>
              <textarea
                value={jobDesc}
                onChange={(e) => setJobDesc(e.target.value)}
                placeholder={"Paste the job description here...\n\nInclude: required skills, responsibilities, qualifications, tech stack..."}
                rows={14}
              />
            </div>
          </div>

          {error && <div className="error-box">⚠️ {error}</div>}

          <button className="analyze-btn" onClick={handleAnalyze} disabled={loading}>
            {loading ? "⏳ Analyzing..." : "⚡ Analyze Match"}
          </button>
        </>
      )}

      {loading && (
        <div className="loading-wrap">
          <div className="loading-bar"><div className="loading-bar-inner" /></div>
          <div className="loading-text">{LOADING_TEXTS[loadingTextIndex]}</div>
        </div>
      )}

      {results && <Results data={results} onReset={handleReset} />}
    </div>
  );
}
