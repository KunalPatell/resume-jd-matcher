"use client";

import { useEffect, useState } from "react";

export function ScoreRing({ score }: { score: number }) {
  const [val, setVal] = useState(0);
  const r = 54;
  const c = 2 * Math.PI * r;

  useEffect(() => {
    const t = setTimeout(() => setVal(score), 60);
    return () => clearTimeout(t);
  }, [score]);

  const color = score >= 80 ? "#34d399" : score >= 60 ? "#38bdf8" : score >= 40 ? "#fbbf24" : "#fb7185";

  return (
    <div className="relative grid h-36 w-36 place-items-center">
      <svg className="h-36 w-36 -rotate-90" viewBox="0 0 128 128">
        <circle cx="64" cy="64" r={r} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="10" />
        <circle
          cx="64"
          cy="64"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c - (val / 100) * c}
          style={{ transition: "stroke-dashoffset 1s cubic-bezier(0.22,1,0.36,1)" }}
        />
      </svg>
      <div className="absolute text-center">
        <div className="text-3xl font-bold" style={{ color }}>
          {val}%
        </div>
        <div className="text-[10px] uppercase tracking-widest text-white/40">match</div>
      </div>
    </div>
  );
}
