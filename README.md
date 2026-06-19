---
title: Resume JD Matcher
emoji: 🎯
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: AI resume vs job-description matcher (Next.js + FastAPI)
---

# 🎯 Resume ↔ JD Matcher

An AI-native, full-stack web app: paste a **resume** + a **job description** and get a
**match score**, **matched / missing skills**, **semantic similarity** (embeddings),
**improvement suggestions**, a generated **cover letter**, and **likely interview
questions** — with a saved **history** (database + CRUD). Upload PDF/DOCX or paste text.

- **Frontend:** Next.js 15 · TypeScript · TailwindCSS (static export)
- **Backend:** FastAPI · SQLite (CRUD) · LLM + embeddings
- **AI:** Gemini/OpenAI for analysis, generation & embeddings, with a **fully offline
  fallback** so it works with **zero API keys**.
- **Deploy:** single Docker container → one-click Hugging Face Space.

### ✨ Features
| Feature | What it demonstrates |
|---|---|
| Resume ↔ JD match score + matched/missing skills | LLM structured output, skill taxonomy |
| **Semantic similarity** (cosine of embeddings) | **Embeddings / vector search** |
| **Cover-letter generator** | **Document automation** / LLM generation |
| **Interview-question generator** | Prompted structured generation |
| **Saved history** (list / view / delete) | **Database + full CRUD**, dashboards |
| PDF / DOCX upload → text | File parsing, multipart REST |
| Offline fallback everywhere | Robust engineering, graceful degradation |

> Maps directly to the role: **full-stack AI · LLM APIs · embeddings/RAG · databases &
> CRUD · document automation · resume/JD matching · structured outputs.**

---

## 🚀 Run locally (split dev, hot reload)
Needs Node 18+ and Python 3.10+.

```bash
# Terminal 1 — backend
cd backend
python -m venv .venv && . .venv/Scripts/activate     # Windows
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm install
cp .env.local.example .env.local        # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                              # http://localhost:3000
```

Works immediately with **no API key** (offline matcher). For smarter analysis,
put `GEMINI_API_KEY` (or `OPENAI_API_KEY`) in `backend/.env`.

## 🐳 Run as one container (like production)
```bash
docker build -t resume-jd-matcher .
docker run -p 7860:7860 resume-jd-matcher   # http://localhost:7860
```

## ☁️ Deploy to Hugging Face
Create a **Docker** Space, push this repo. The `Dockerfile` + the front-matter
above are all it needs (serves on port 7860). Add `GEMINI_API_KEY` as a Space
secret for LLM-powered analysis (optional).

---

## 🔌 API
| Method | Endpoint | Body | Purpose |
|--------|----------|------|---------|
| POST   | `/api/match` | `{resume_text, jd_text}` | Score + matched/missing skills + suggestions (saved to DB) |
| POST   | `/api/semantic-score` | `{resume_text, jd_text}` | Embedding cosine similarity (0–100) |
| POST   | `/api/cover-letter` | `{resume_text, jd_text}` | Generate a tailored cover letter |
| POST   | `/api/interview-questions` | `{resume_text, jd_text}` | Technical + behavioral Qs + prep tips |
| POST   | `/api/extract` | multipart `file` | PDF/DOCX/TXT → text |
| GET    | `/api/history` | — | List saved analyses |
| GET    | `/api/history/{id}` | — | Get one saved analysis |
| DELETE | `/api/history/{id}` | — | Delete a saved analysis |
| GET    | `/api/health` | — | Status + active AI provider |
| GET    | `/docs` | — | Swagger UI |

## 🧠 How it works
- **LLM mode** (key present): models return strict JSON analyses, generated cover
  letters / interview questions, and real **embeddings** for cosine similarity.
- **Offline mode** (no key): skill-taxonomy coverage + lexical (Jaccard) similarity,
  templated cover letter & questions — so every feature still works with **zero secrets**.
- **Persistence:** every analysis is saved via a small CRUD layer
  ([`backend/app/db.py`](backend/app/db.py)). SQLite by default — swap `DB_PATH`/the
  driver for **PostgreSQL/Supabase** in production (same CRUD shape).

## 🛣️ Next steps (talking points)
- Swap SQLite → **Supabase/Postgres** (+ **pgvector** to store & search embeddings).
- Per-user **auth** so each visitor keeps their own resume library.
- Stream cover-letter generation token-by-token (SSE).
