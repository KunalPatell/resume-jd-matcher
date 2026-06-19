"use client";

import { useCallback, useEffect, useState } from "react";
import { History, Trash2, Eye, Loader2 } from "lucide-react";
import {
  listHistory,
  deleteHistory,
  getHistoryItem,
  type HistoryItem,
  type MatchResult,
} from "@/lib/api";

export function HistoryPanel({
  refreshKey,
  onView,
}: {
  refreshKey: number;
  onView: (r: MatchResult) => void;
}) {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [unavailable, setUnavailable] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setItems(await listHistory());
      setUnavailable(false);
    } catch {
      setUnavailable(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  async function remove(id: number) {
    await deleteHistory(id).catch(() => {});
    setItems((prev) => prev.filter((i) => i.id !== id));
  }

  async function view(id: number) {
    try {
      onView(await getHistoryItem(id));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch {
      /* ignore */
    }
  }

  if (unavailable) return null;

  return (
    <div className="panel p-6">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-sm font-semibold">
          <History className="h-4 w-4 text-accent" /> Saved analyses
          <span className="text-white/30">({items.length})</span>
        </h3>
        {loading && <Loader2 className="h-4 w-4 animate-spin text-white/40" />}
      </div>

      {items.length === 0 && !loading ? (
        <p className="text-sm text-white/40">
          No saved analyses yet — run a match and it&apos;ll appear here (stored in the database).
        </p>
      ) : (
        <ul className="divide-y divide-white/5">
          {items.map((it) => (
            <li key={it.id} className="flex items-center gap-3 py-3">
              <span
                className={`grid h-9 w-12 shrink-0 place-items-center rounded-lg text-xs font-bold ${
                  it.score >= 80
                    ? "bg-emerald-400/10 text-emerald-300"
                    : it.score >= 60
                      ? "bg-sky-400/10 text-sky-300"
                      : it.score >= 40
                        ? "bg-amber-400/10 text-amber-300"
                        : "bg-rose-400/10 text-rose-300"
                }`}
              >
                {it.score}%
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm text-white/85">{it.jd_title}</p>
                <p className="text-[11px] text-white/40">
                  {it.verdict} · {new Date(it.created_at).toLocaleString()}
                </p>
              </div>
              <button
                onClick={() => view(it.id)}
                className="rounded-lg p-2 text-white/50 transition hover:bg-white/5 hover:text-accent"
                title="View"
              >
                <Eye className="h-4 w-4" />
              </button>
              <button
                onClick={() => remove(it.id)}
                className="rounded-lg p-2 text-white/50 transition hover:bg-rose-400/10 hover:text-rose-400"
                title="Delete"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
