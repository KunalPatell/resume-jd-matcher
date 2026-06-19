export const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/$/, "");

export type MatchResult = {
  id?: number;
  score: number;
  verdict: string;
  matched_skills: string[];
  missing_skills: string[];
  suggestions: string[];
  summary: string;
  provider: string;
};

export type HistoryItem = {
  id: number;
  created_at: string;
  score: number;
  verdict: string;
  jd_title: string;
};

export type InterviewQuestions = {
  technical: string[];
  behavioral: string[];
  prep_tips: string[];
  provider: string;
};

async function postJSON<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const d = await res.json().catch(() => null);
    throw new Error(d?.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const matchResumeToJD = (resume_text: string, jd_text: string) =>
  postJSON<MatchResult>("/api/match", { resume_text, jd_text });

export const getSemanticScore = (resume_text: string, jd_text: string) =>
  postJSON<{ semantic_score: number; method: string }>("/api/semantic-score", {
    resume_text,
    jd_text,
  });

export const getCoverLetter = (resume_text: string, jd_text: string) =>
  postJSON<{ cover_letter: string; provider: string }>("/api/cover-letter", {
    resume_text,
    jd_text,
  });

export const getInterviewQuestions = (resume_text: string, jd_text: string) =>
  postJSON<InterviewQuestions>("/api/interview-questions", { resume_text, jd_text });

export async function listHistory(): Promise<HistoryItem[]> {
  const res = await fetch(`${API_BASE}/api/history`);
  if (!res.ok) throw new Error(`History failed (${res.status})`);
  return res.json();
}

export async function getHistoryItem(id: number): Promise<MatchResult> {
  const res = await fetch(`${API_BASE}/api/history/${id}`);
  if (!res.ok) throw new Error(`Load failed (${res.status})`);
  const data = await res.json();
  return data.payload as MatchResult;
}

export async function deleteHistory(id: number): Promise<void> {
  const res = await fetch(`${API_BASE}/api/history/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`Delete failed (${res.status})`);
}

export async function extractFile(file: File): Promise<string> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${API_BASE}/api/extract`, { method: "POST", body: fd });
  if (!res.ok) {
    const d = await res.json().catch(() => null);
    throw new Error(d?.detail || `Extract failed (${res.status})`);
  }
  const data = (await res.json()) as { text: string };
  return data.text;
}
