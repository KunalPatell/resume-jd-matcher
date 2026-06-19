import { Target, Github } from "lucide-react";
import { Matcher } from "@/components/Matcher";

export default function Home() {
  return (
    <main className="mx-auto w-full max-w-5xl px-5 py-12 sm:py-16">
      <header className="mb-10 text-center">
        <span className="mb-4 inline-flex items-center gap-2 rounded-full border border-accent/30 bg-accent/10 px-3 py-1 text-xs font-medium uppercase tracking-widest text-accent">
          <Target className="h-3.5 w-3.5" /> AI Resume ↔ JD Matcher
        </span>
        <h1 className="text-3xl font-bold tracking-tight sm:text-5xl">
          How well does your resume fit the job?
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-white/60">
          Paste your resume and a job description — get an instant match score, the
          skills you&apos;re missing, and concrete suggestions to improve your odds.
        </p>
      </header>

      <Matcher />

      <footer className="mt-16 flex flex-col items-center gap-2 border-t border-white/10 pt-8 text-center text-sm text-white/40">
        <p>Built with Next.js + FastAPI · LLM-powered with an offline fallback.</p>
        <a
          href="https://github.com/"
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 hover:text-accent"
        >
          <Github className="h-4 w-4" /> Source
        </a>
      </footer>
    </main>
  );
}
