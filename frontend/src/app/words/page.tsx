"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getUserWords } from "@/lib/api";
import type { WordStatusOut } from "@/lib/types";

const STATUS_TABS = [
  { key: null, label: "All" },
  { key: "unknown", label: "Not known", color: "bg-slate-400" },
  { key: "learning", label: "Learning", color: "bg-amber-500" },
  { key: "known", label: "Known", color: "bg-green-500" },
] as const;

const SORT_OPTIONS = [
  { key: "frequency", label: "Frequency" },
  { key: "date", label: "Date added" },
  { key: "alpha", label: "Alphabetical" },
];

export default function WordsPage() {
  const router = useRouter();
  const [words, setWords] = useState<WordStatusOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string | null>(null);
  const [sort, setSort] = useState("frequency");

  useEffect(() => {
    setLoading(true);
    getUserWords({
      status: statusFilter || undefined,
      sort,
      limit: 200,
    })
      .then(setWords)
      .catch(() => setWords([]))
      .finally(() => setLoading(false));
  }, [statusFilter, sort]);

  const statusDot = (status: string) => {
    switch (status) {
      case "known":
        return "bg-green-500";
      case "learning":
        return "bg-amber-500";
      default:
        return "bg-slate-400";
    }
  };

  return (
    <div className="px-4 pt-6">
      <h1 className="mb-4 text-xl font-bold">My Words</h1>

      {/* Status tabs */}
      <div className="mb-4 flex gap-2">
        {STATUS_TABS.map((tab) => (
          <button
            key={tab.key ?? "all"}
            onClick={() => setStatusFilter(tab.key)}
            className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 text-sm font-medium transition-colors ${
              statusFilter === tab.key
                ? "bg-blue-600 text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            }`}
          >
            {"color" in tab && (
              <span className={`inline-block h-2 w-2 rounded-full ${tab.color}`} />
            )}
            {tab.label}
          </button>
        ))}
      </div>

      {/* Sort */}
      <div className="mb-4 flex items-center gap-2 text-sm text-slate-500">
        <span>Sort:</span>
        {SORT_OPTIONS.map((opt) => (
          <button
            key={opt.key}
            onClick={() => setSort(opt.key)}
            className={`rounded px-2 py-0.5 ${
              sort === opt.key
                ? "bg-slate-200 font-medium text-slate-700 dark:bg-slate-700 dark:text-slate-200"
                : "hover:text-slate-700 dark:hover:text-slate-300"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Word list */}
      {loading ? (
        <div className="flex justify-center pt-16">
          <div className="h-8 w-8 animate-spin rounded-full border-3 border-blue-500 border-t-transparent" />
        </div>
      ) : words.length === 0 ? (
        <div className="pt-16 text-center text-slate-400">
          <p className="text-lg">No words yet</p>
          <p className="mt-1 text-sm">
            Search for words and mark them as &ldquo;learning&rdquo; or &ldquo;known&rdquo;
          </p>
        </div>
      ) : (
        <div className="space-y-1">
          {words.map((w) => (
            <button
              key={w.word_family_id}
              onClick={() => router.push(`/word/${w.word_family_id}`)}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left transition-colors hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${statusDot(w.status)}`} />
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline gap-2">
                  <span className="ka-text font-medium truncate">{w.lemma}</span>
                  <span className="text-xs text-slate-400">{w.part_of_speech}</span>
                  {w.level && (
                    <span className="text-[10px] text-slate-400">{w.level}</span>
                  )}
                </div>
                <p className="truncate text-sm text-slate-500">
                  {w.translations_en.slice(0, 2).join(", ")}
                </p>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
