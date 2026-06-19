"use client";

import { useRef, useState } from "react";
import {
  Upload,
  Sparkles,
  Loader2,
  CheckCircle2,
  XCircle,
  Lightbulb,
  FileText,
} from "lucide-react";
import {
  extractFile,
  matchResumeToJD,
  getSemanticScore,
  type MatchResult,
} from "@/lib/api";
import { ScoreRing } from "@/components/ScoreRing";
import { AITools } from "@/components/AITools";
import { HistoryPanel } from "@/components/HistoryPanel";

type Side = "resume" | "jd";

export function Matcher() {
  const [resume, setResume] = useState("");
  const [jd, setJd] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MatchResult | null>(null);
  const [semantic, setSemantic] = useState<number | null>(null);
  const [historyKey, setHistoryKey] = useState(0);
  const resumeFile = useRef<HTMLInputElement>(null);
  const jdFile = useRef<HTMLInputElement>(null);

  async function onUpload(side: Side, file?: File) {
    if (!file) return;
    setError(null);
    try {
      const text = await extractFile(file);
      if (side === "resume") setResume(text);
      else setJd(text);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    }
  }

  async function analyze() {
    if (!resume.trim() || !jd.trim()) {
      setError("Paste or upload both your resume and the job description.");
      return;
    }
    setError(null);
    setLoading(true);
    setResult(null);
    setSemantic(null);
    try {
      const [match, sem] = await Promise.all([
        matchResumeToJD(resume, jd),
        getSemanticScore(resume, jd).catch(() => null),
      ]);
      setResult(match);
      if (sem) setSemantic(sem.semantic_score);
      setHistoryKey((k) => k + 1);
    } catch (e) {
      setError(
        e instanceof Error
          ? `${e.message}. Is the backend running? (uvicorn main:app --port 8000)`
          : "Analysis failed"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      {/* inputs */}
      <div className="grid gap-6 md:grid-cols-2">
        <InputPanel
          title="Your Resume"
          value={resume}
          onChange={setResume}
          onPick={() => resumeFile.current?.click()}
          placeholder="Paste your resume text here, or upload a PDF/DOCX…"
        />
        <InputPanel
          title="Job Description"
          value={jd}
          onChange={setJd}
          onPick={() => jdFile.current?.click()}
          placeholder="Paste the job description here, or upload a file…"
        />
      </div>

      <input
        ref={resumeFile}
        type="file"
        accept=".pdf,.docx,.txt,.md"
        className="hidden"
        onChange={(e) => onUpload("resume", e.target.files?.[0])}
      />
      <input
        ref={jdFile}
        type="file"
        accept=".pdf,.docx,.txt,.md"
        className="hidden"
        onChange={(e) => onUpload("jd", e.target.files?.[0])}
      />

      <div className="flex flex-col items-center gap-3">
        <button onClick={analyze} disabled={loading} className="btn-primary px-8 py-3.5">
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" /> Analyzing…
            </>
          ) : (
            <>
              <Sparkles className="h-4 w-4" /> Analyze Match
            </>
          )}
        </button>
        {error && <p className="text-sm text-amber-400">{error}</p>}
      </div>

      {result && (
        <Results result={result} semantic={semantic} resume={resume} jd={jd} />
      )}

      <HistoryPanel refreshKey={historyKey} onView={(r) => setResult(r)} />
    </div>
  );
}

function InputPanel({
  title,
  value,
  onChange,
  onPick,
  placeholder,
}: {
  title: string;
  value: string;
  onChange: (v: string) => void;
  onPick: () => void;
  placeholder: string;
}) {
  return (
    <div className="panel p-5">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-sm font-semibold">
          <FileText className="h-4 w-4 text-accent" /> {title}
        </h3>
        <button onClick={onPick} className="btn-ghost px-3 py-1.5 text-xs">
          <Upload className="h-3.5 w-3.5" /> Upload
        </button>
      </div>
      <textarea
        className="textarea"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
      <p className="mt-2 text-right text-[11px] text-white/30">{value.length} chars</p>
    </div>
  );
}

function Results({
  result,
  semantic,
  resume,
  jd,
}: {
  result: MatchResult;
  semantic: number | null;
  resume: string;
  jd: string;
}) {
  return (
    <div className="panel space-y-6 p-6 sm:p-8">
      <div className="flex flex-col items-center gap-5 sm:flex-row sm:items-center sm:gap-8">
        <ScoreRing score={result.score} />
        <div className="flex-1 text-center sm:text-left">
          <h2 className="text-xl font-bold">{result.verdict}</h2>
          <p className="mt-2 text-sm leading-relaxed text-white/70">{result.summary}</p>
          <div className="mt-3 flex flex-wrap justify-center gap-2 sm:justify-start">
            <span className="rounded-full border border-white/10 px-3 py-1 text-[11px] uppercase tracking-wider text-white/40">
              engine: {result.provider}
            </span>
            {semantic !== null && (
              <span className="rounded-full border border-accent/30 bg-accent/10 px-3 py-1 text-[11px] uppercase tracking-wider text-accent">
                semantic similarity: {semantic}%
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <SkillList
          title="Matched skills"
          icon={<CheckCircle2 className="h-4 w-4 text-emerald-400" />}
          skills={result.matched_skills}
          tone="bg-emerald-400/10 text-emerald-300 border border-emerald-400/20"
          empty="No overlapping skills detected."
        />
        <SkillList
          title="Missing skills"
          icon={<XCircle className="h-4 w-4 text-rose-400" />}
          skills={result.missing_skills}
          tone="bg-rose-400/10 text-rose-300 border border-rose-400/20"
          empty="Nothing major missing — nice!"
        />
      </div>

      <div>
        <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold">
          <Lightbulb className="h-4 w-4 text-amber-400" /> Suggestions to improve your match
        </h3>
        <ul className="space-y-2">
          {result.suggestions.map((s, i) => (
            <li
              key={i}
              className="flex gap-3 rounded-xl border border-white/5 bg-black/20 p-3 text-sm text-white/80"
            >
              <span className="mt-0.5 text-accent">→</span>
              {s}
            </li>
          ))}
        </ul>
      </div>

      <AITools resume={resume} jd={jd} />
    </div>
  );
}

function SkillList({
  title,
  icon,
  skills,
  tone,
  empty,
}: {
  title: string;
  icon: React.ReactNode;
  skills: string[];
  tone: string;
  empty: string;
}) {
  return (
    <div>
      <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold">
        {icon} {title} <span className="text-white/30">({skills.length})</span>
      </h3>
      {skills.length ? (
        <div className="flex flex-wrap gap-2">
          {skills.map((s) => (
            <span key={s} className={`chip ${tone}`}>
              {s}
            </span>
          ))}
        </div>
      ) : (
        <p className="text-sm text-white/40">{empty}</p>
      )}
    </div>
  );
}
