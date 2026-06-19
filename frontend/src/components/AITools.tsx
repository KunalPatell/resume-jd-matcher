"use client";

import { useState } from "react";
import { FileSignature, MessagesSquare, Loader2, Copy, Check } from "lucide-react";
import {
  getCoverLetter,
  getInterviewQuestions,
  type InterviewQuestions,
} from "@/lib/api";

function CopyButton({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  return (
    <button
      onClick={async () => {
        await navigator.clipboard.writeText(text).catch(() => {});
        setDone(true);
        setTimeout(() => setDone(false), 1500);
      }}
      className="btn-ghost px-3 py-1.5 text-xs"
    >
      {done ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
      {done ? "Copied" : "Copy"}
    </button>
  );
}

export function AITools({ resume, jd }: { resume: string; jd: string }) {
  const [letter, setLetter] = useState<string | null>(null);
  const [qs, setQs] = useState<InterviewQuestions | null>(null);
  const [loadingLetter, setLoadingLetter] = useState(false);
  const [loadingQs, setLoadingQs] = useState(false);

  async function genLetter() {
    setLoadingLetter(true);
    try {
      setLetter((await getCoverLetter(resume, jd)).cover_letter);
    } catch {
      setLetter("Could not generate — is the backend running?");
    } finally {
      setLoadingLetter(false);
    }
  }

  async function genQs() {
    setLoadingQs(true);
    try {
      setQs(await getInterviewQuestions(resume, jd));
    } finally {
      setLoadingQs(false);
    }
  }

  return (
    <div className="border-t border-white/10 pt-6">
      <h3 className="mb-4 text-sm font-semibold text-white/80">AI tools</h3>
      <div className="flex flex-wrap gap-3">
        <button onClick={genLetter} disabled={loadingLetter} className="btn-ghost">
          {loadingLetter ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileSignature className="h-4 w-4" />}
          Generate Cover Letter
        </button>
        <button onClick={genQs} disabled={loadingQs} className="btn-ghost">
          {loadingQs ? <Loader2 className="h-4 w-4 animate-spin" /> : <MessagesSquare className="h-4 w-4" />}
          Interview Questions
        </button>
      </div>

      {letter && (
        <div className="mt-5 rounded-xl border border-white/10 bg-black/30 p-5">
          <div className="mb-3 flex items-center justify-between">
            <h4 className="flex items-center gap-2 text-sm font-semibold">
              <FileSignature className="h-4 w-4 text-accent" /> Cover Letter
            </h4>
            <CopyButton text={letter} />
          </div>
          <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-white/80">
            {letter}
          </pre>
        </div>
      )}

      {qs && (
        <div className="mt-5 rounded-xl border border-white/10 bg-black/30 p-5">
          <h4 className="mb-4 flex items-center gap-2 text-sm font-semibold">
            <MessagesSquare className="h-4 w-4 text-accent" /> Likely Interview Questions
          </h4>
          <QList title="Technical" items={qs.technical} />
          <QList title="Behavioral" items={qs.behavioral} />
          <QList title="Prep tips" items={qs.prep_tips} tone="text-amber-300" />
        </div>
      )}
    </div>
  );
}

function QList({ title, items, tone }: { title: string; items: string[]; tone?: string }) {
  if (!items?.length) return null;
  return (
    <div className="mb-4 last:mb-0">
      <p className={`mb-2 text-xs font-semibold uppercase tracking-wider ${tone ?? "text-accent"}`}>
        {title}
      </p>
      <ul className="space-y-1.5">
        {items.map((q, i) => (
          <li key={i} className="flex gap-2 text-sm text-white/80">
            <span className="text-white/30">{i + 1}.</span>
            {q}
          </li>
        ))}
      </ul>
    </div>
  );
}
