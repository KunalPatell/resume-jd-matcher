"""
Core matching engine.

- With an LLM key (Gemini/OpenAI): asks the model for a structured analysis.
- Without a key (offline): skill-taxonomy coverage + lexical similarity.

Either way you get: score, verdict, matched/missing skills, suggestions, summary.
"""
from __future__ import annotations

import json
import logging
import re

import httpx

from . import config

log = logging.getLogger("matcher")
_TIMEOUT = httpx.Timeout(40.0)

# Canonical skill -> aliases. Extend freely.
SKILLS: dict[str, list[str]] = {
    "Python": ["python"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "React": ["react", "react.js", "reactjs"],
    "Next.js": ["next.js", "nextjs", "next js"],
    "Node.js": ["node.js", "nodejs", "node js"],
    "HTML/CSS": ["html", "css", "tailwind", "tailwindcss"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "REST APIs": ["rest api", "rest apis", "restful", "api integration"],
    "SQL": ["sql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Supabase": ["supabase"],
    "Firebase": ["firebase"],
    "Vector DB": ["vector database", "vector db", "pgvector", "pinecone", "chroma", "faiss", "weaviate"],
    "Embeddings": ["embedding", "embeddings"],
    "RAG": ["rag", "retrieval augmented", "retrieval-augmented"],
    "LLM APIs": ["llm", "openai", "gpt", "claude", "gemini", "anthropic", "chatgpt"],
    "LangChain": ["langchain", "langgraph"],
    "AI Agents": ["ai agent", "ai agents", "agentic", "agents"],
    "Prompt Engineering": ["prompt engineering", "prompting", "structured output"],
    "n8n": ["n8n"],
    "Automation": ["automation", "workflow", "zapier", "make.com", "activepieces"],
    "NLP": ["nlp", "natural language"],
    "Machine Learning": ["machine learning", "ml ", "scikit", "sklearn"],
    "Deep Learning": ["deep learning", "tensorflow", "pytorch", "keras", "cnn"],
    "Computer Vision": ["computer vision", "opencv", "yolo"],
    "Git": ["git", "github", "gitlab"],
    "Docker": ["docker", "container"],
    "Cloud": ["aws", "gcp", "azure", "cloud", "vercel", "render", "hugging face"],
    "Streamlit": ["streamlit"],
    "Pandas": ["pandas", "numpy"],
}

_WORD = re.compile(r"[a-zA-Z0-9.+#]+")


def _skills_in(text: str) -> set[str]:
    low = " " + text.lower() + " "
    found = set()
    for canon, aliases in SKILLS.items():
        for a in aliases:
            if a in low:
                found.add(canon)
                break
    return found


def _tokens(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if len(w) > 2}


def _lexical_similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def offline_match(resume: str, jd: str) -> dict:
    jd_skills = _skills_in(jd)
    resume_skills = _skills_in(resume)

    matched = sorted(jd_skills & resume_skills)
    missing = sorted(jd_skills - resume_skills)

    coverage = (len(matched) / len(jd_skills)) if jd_skills else _lexical_similarity(resume, jd)
    lexical = _lexical_similarity(resume, jd)
    score = round(100 * (0.7 * coverage + 0.3 * lexical))
    score = max(0, min(100, score))

    if score >= 80:
        verdict = "Strong match"
    elif score >= 60:
        verdict = "Good match - a few gaps to close"
    elif score >= 40:
        verdict = "Partial match - several gaps"
    else:
        verdict = "Weak match - significant gaps"

    suggestions: list[str] = []
    if missing:
        top = ", ".join(missing[:6])
        suggestions.append(f"Add evidence of these JD skills to your resume: {top}.")
        for m in missing[:4]:
            suggestions.append(f"Show a project or bullet that proves '{m}'.")
    else:
        suggestions.append("Great skill coverage - tailor your summary to mirror the JD's exact wording.")
    suggestions.append("Mirror key phrases from the job description in your summary and bullets (ATS-friendly).")
    suggestions.append("Quantify impact where possible (%, time saved, users, accuracy).")

    summary = (
        f"You match {len(matched)} of {len(jd_skills)} detected JD skills "
        f"({score}% overall). Focus on the missing skills and quantify your wins."
        if jd_skills
        else f"Overall textual similarity is {score}%. Add more JD-specific keywords and skills."
    )

    return {
        "score": score,
        "verdict": verdict,
        "matched_skills": matched,
        "missing_skills": missing,
        "suggestions": suggestions[:6],
        "summary": summary,
        "provider": "offline",
    }


# ----------------------------- LLM path -----------------------------

_SYSTEM = (
    "You are an expert technical recruiter and ATS system. Compare a candidate's RESUME "
    "against a JOB DESCRIPTION and return a strict JSON object with EXACTLY these keys:\n"
    '{"score": <int 0-100>, "verdict": <short string>, '
    '"matched_skills": [<strings>], "missing_skills": [<strings>], '
    '"suggestions": [<3-6 concrete, actionable strings>], "summary": <2-3 sentence string>}\n'
    "score = how well the resume fits the JD. Be honest and specific. "
    "Return ONLY the JSON, no markdown, no prose."
)


def _build_prompt(resume: str, jd: str) -> str:
    return f"RESUME:\n{resume[:12000]}\n\nJOB DESCRIPTION:\n{jd[:12000]}"


def _parse_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


async def _gemini(resume: str, jd: str) -> dict:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": _SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": _build_prompt(resume, jd)}]}],
        "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json"},
    }
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    return _parse_json(data["candidates"][0]["content"]["parts"][0]["text"])


async def _openai(resume: str, jd: str) -> dict:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
            json={
                "model": config.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": _build_prompt(resume, jd)},
                ],
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
            },
        )
        r.raise_for_status()
        data = r.json()
    return _parse_json(data["choices"][0]["message"]["content"])


def _normalize(d: dict) -> dict:
    def as_list(v):
        if isinstance(v, list):
            return [str(x) for x in v if str(x).strip()]
        return []

    score = int(d.get("score", 0))
    return {
        "score": max(0, min(100, score)),
        "verdict": str(d.get("verdict", "")) or "Analyzed",
        "matched_skills": as_list(d.get("matched_skills")),
        "missing_skills": as_list(d.get("missing_skills")),
        "suggestions": as_list(d.get("suggestions")) or ["Tailor your resume to the JD's wording."],
        "summary": str(d.get("summary", "")),
    }


async def analyze(resume: str, jd: str) -> dict:
    provider = config.active_provider()
    try:
        if provider == "gemini":
            parsed = await _gemini(resume, jd)
        elif provider == "openai":
            parsed = await _openai(resume, jd)
        else:
            parsed = None
        if parsed:
            out = _normalize(parsed)
            out["provider"] = provider
            return out
    except Exception as exc:  # noqa: BLE001
        log.warning("LLM analyze failed (%s), using offline: %s", provider, exc)

    return offline_match(resume, jd)


# ------------------------- Cover letter (document automation) -------------------------

_COVER_SYSTEM = (
    "You are an expert career writer. Write a concise, professional cover letter "
    "(180-230 words) for the candidate applying to the job. Pull specific, relevant "
    "experience and skills from the RESUME that match the JOB DESCRIPTION. Confident, "
    "warm, first person. No placeholders like [Company]; if a detail is unknown, omit it. "
    "Return ONLY the letter text."
)


async def _gemini_text(prompt: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": _COVER_SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 600},
    }
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


async def _openai_text(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
            json={
                "model": config.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": _COVER_SYSTEM},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.6,
                "max_tokens": 600,
            },
        )
        r.raise_for_status()
        data = r.json()
    return data["choices"][0]["message"]["content"].strip()


def _offline_cover_letter(resume: str, jd: str) -> str:
    matched = sorted(_skills_in(jd) & _skills_in(resume))
    strengths = ", ".join(matched[:6]) if matched else "relevant technical skills"
    return (
        "Dear Hiring Team,\n\n"
        "I'm excited to apply for this role. My background lines up closely with what "
        f"you're looking for — particularly {strengths}. I enjoy building practical, "
        "end-to-end solutions and shipping working products quickly, and I'm comfortable "
        "owning a problem from idea to deployment.\n\n"
        "In my recent work I've integrated AI/LLM APIs into real applications, built and "
        "consumed REST APIs, and turned requirements into working prototypes. I pick up new "
        "tools fast, document my work clearly, and ask the right questions when I'm blocked.\n\n"
        "I'd welcome the chance to bring that ownership mindset to your team and contribute "
        "from day one. Thank you for your time and consideration.\n\n"
        "Best regards,\nKunal Patel\n\n"
        "(Generated offline — add an API key for a fully tailored letter.)"
    )


async def cover_letter(resume: str, jd: str) -> dict:
    provider = config.active_provider()
    prompt = f"RESUME:\n{resume[:12000]}\n\nJOB DESCRIPTION:\n{jd[:12000]}"
    try:
        if provider == "gemini":
            return {"cover_letter": await _gemini_text(prompt), "provider": provider}
        if provider == "openai":
            return {"cover_letter": await _openai_text(prompt), "provider": provider}
    except Exception as exc:  # noqa: BLE001
        log.warning("Cover-letter LLM failed (%s), using offline: %s", provider, exc)

    return {"cover_letter": _offline_cover_letter(resume, jd), "provider": "offline"}


# ------------------------- Embeddings / semantic match (vector search) -------------------------

import math


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


async def _embed_openai(texts: list[str]) -> list[list[float]]:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
            json={"model": config.OPENAI_EMBED_MODEL, "input": texts},
        )
        r.raise_for_status()
        data = r.json()
    return [d["embedding"] for d in data["data"]]


async def _embed_gemini(text: str) -> list[float]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.GEMINI_EMBED_MODEL}:embedContent?key={config.GEMINI_API_KEY}"
    )
    payload = {"model": f"models/{config.GEMINI_EMBED_MODEL}", "content": {"parts": [{"text": text}]}}
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    return data["embedding"]["values"]


async def semantic_score(resume: str, jd: str) -> dict:
    """Cosine similarity of resume/JD embeddings -> 0-100. Falls back to lexical overlap."""
    provider = config.active_provider()
    try:
        if provider == "openai":
            embs = await _embed_openai([resume[:8000], jd[:8000]])
            sim = _cosine(embs[0], embs[1])
            return {"semantic_score": round(max(0, min(100, sim * 100))), "method": "openai-embeddings"}
        if provider == "gemini":
            er = await _embed_gemini(resume[:8000])
            ej = await _embed_gemini(jd[:8000])
            sim = _cosine(er, ej)
            return {"semantic_score": round(max(0, min(100, sim * 100))), "method": "gemini-embeddings"}
    except Exception as exc:  # noqa: BLE001
        log.warning("Embedding similarity failed (%s), using lexical: %s", provider, exc)

    return {"semantic_score": round(_lexical_similarity(resume, jd) * 100), "method": "lexical-fallback"}


# ------------------------- Interview question generator -------------------------

_INTERVIEW_SYSTEM = (
    "You are a senior engineering interviewer. From the RESUME and JOB DESCRIPTION, produce "
    "likely interview questions tailored to this candidate and role. Return STRICT JSON: "
    '{"technical": [<5-7 strings>], "behavioral": [<3-4 strings>], '
    '"prep_tips": [<3-4 short, specific prep tips>]}. '
    "Technical questions should probe the JD's required tech and the candidate's projects. "
    "Return ONLY the JSON."
)


async def interview_questions(resume: str, jd: str) -> dict:
    provider = config.active_provider()
    prompt = f"RESUME:\n{resume[:10000]}\n\nJOB DESCRIPTION:\n{jd[:10000]}"
    try:
        if provider in ("gemini", "openai"):
            raw = await _ask_json(provider, prompt)
            if raw:
                return {
                    "technical": [str(x) for x in raw.get("technical", [])][:8],
                    "behavioral": [str(x) for x in raw.get("behavioral", [])][:5],
                    "prep_tips": [str(x) for x in raw.get("prep_tips", [])][:5],
                    "provider": provider,
                }
    except Exception as exc:  # noqa: BLE001
        log.warning("Interview gen failed (%s), using offline: %s", provider, exc)

    return _offline_interview(resume, jd)


async def _ask_json(provider: str, prompt: str) -> dict | None:
    if provider == "gemini":
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": _INTERVIEW_SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.4, "response_mime_type": "application/json"},
        }
        async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
            r = await c.post(url, json=payload)
            r.raise_for_status()
            data = r.json()
        return _parse_json(data["candidates"][0]["content"]["parts"][0]["text"])
    # openai
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
            json={
                "model": config.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": _INTERVIEW_SYSTEM},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.4,
                "response_format": {"type": "json_object"},
            },
        )
        r.raise_for_status()
        data = r.json()
    return _parse_json(data["choices"][0]["message"]["content"])


def _offline_interview(resume: str, jd: str) -> dict:
    jd_skills = sorted(_skills_in(jd))
    have = _skills_in(resume)
    tech = []
    for s in jd_skills[:7]:
        if s in have:
            tech.append(f"Walk me through a project where you used {s}.")
        else:
            tech.append(f"How would you approach a task requiring {s}?")
    if not tech:
        tech = ["Describe a full-stack app you built end to end.", "How do you call an LLM API and handle its output?"]
    return {
        "technical": tech,
        "behavioral": [
            "Tell me about a time you shipped something fast under a deadline.",
            "Describe a bug you debugged independently — what was your process?",
            "How do you document your work and ask for help when blocked?",
        ],
        "prep_tips": [
            "Be ready to explain one project end-to-end: frontend → API → DB → LLM.",
            f"Brush up on the JD's key tech: {', '.join(jd_skills[:5]) or 'core stack'}.",
            "Have a 60-second story for each resume project (problem, approach, result).",
        ],
        "provider": "offline",
    }
