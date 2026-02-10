"use client";

import { useState, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import { search as apiSearch } from "@/lib/api";
import type { SearchResponse, SearchResult } from "@/lib/types";

export default function SearchPage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout>>(null);

  const doSearch = useCallback(async (q: string) => {
    if (q.trim().length === 0) {
      setResults(null);
      return;
    }
    setLoading(true);
    try {
      const data = await apiSearch(q.trim());
      setResults(data);
    } catch {
      setResults(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleInput = (value: string) => {
    setQuery(value);
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => doSearch(value), 300);
  };

  const goToWord = (id: number) => {
    router.push(`/word/${id}`);
  };

  return (
    <div className="flex flex-col px-4 pt-12">
      {/* Title */}
      <h1 className="mb-6 text-center text-2xl font-bold tracking-tight">
        ena<span className="text-blue-600">Dictionary</span>
      </h1>

      {/* Search input */}
      <div className="relative mb-6">
        <input
          type="text"
          value={query}
          onChange={(e) => handleInput(e.target.value)}
          placeholder="Search in Georgian, English, or Russian..."
          autoFocus
          className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 pl-10 text-lg shadow-sm outline-none transition-shadow focus:border-blue-400 focus:ring-2 focus:ring-blue-100 dark:border-slate-700 dark:bg-slate-800 dark:focus:ring-blue-900"
        />
        <svg
          className="absolute left-3 top-3.5 h-5 w-5 text-slate-400"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={1.5}
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="m21 21-5.197-5.197m0 0A7.5 7.5 0 1 0 5.196 5.196a7.5 7.5 0 0 0 10.607 10.607Z"
          />
        </svg>
        {loading && (
          <div className="absolute right-3 top-4">
            <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-500 border-t-transparent" />
          </div>
        )}
      </div>

      {/* Fuzzy correction */}
      {results?.fuzzy_correction && (
        <p className="mb-3 text-sm text-slate-500 dark:text-slate-400">
          Did you mean:{" "}
          <button
            onClick={() => {
              setQuery(results.fuzzy_correction!.corrected);
              doSearch(results.fuzzy_correction!.corrected);
            }}
            className="font-medium text-blue-600 underline dark:text-blue-400"
          >
            {results.fuzzy_correction.corrected}
          </button>
          ?
        </p>
      )}

      {/* Results */}
      {results?.exact_match && (
        <div className="space-y-2">
          <ResultCard
            result={results.exact_match}
            onClick={() => goToWord(results.exact_match!.word_family_id)}
            primary
          />
          {results.also_found.map((r) => (
            <ResultCard
              key={r.word_family_id}
              result={r}
              onClick={() => goToWord(r.word_family_id)}
            />
          ))}
        </div>
      )}

      {/* No results */}
      {results && !results.exact_match && query.trim() && !loading && (
        <p className="mt-8 text-center text-slate-400">
          No results for &ldquo;{query}&rdquo;
        </p>
      )}

      {/* Empty state */}
      {!query && (
        <div className="mt-16 text-center text-slate-400 dark:text-slate-500">
          <p className="ka-text-lg mb-2">ქართული ენის ლექსიკონი</p>
          <p className="text-sm">Type any word in Georgian, English, or Russian</p>
        </div>
      )}
    </div>
  );
}

function ResultCard({
  result,
  onClick,
  primary,
}: {
  result: SearchResult;
  onClick: () => void;
  primary?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      className={`w-full rounded-xl border p-4 text-left transition-colors ${
        primary
          ? "border-blue-200 bg-blue-50 hover:bg-blue-100 dark:border-blue-800 dark:bg-blue-950 dark:hover:bg-blue-900"
          : "border-slate-200 bg-white hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-slate-750"
      }`}
    >
      <div className="flex items-baseline gap-2">
        <span className="ka-text font-semibold">{result.lemma}</span>
        <span className="text-xs text-slate-400">{result.part_of_speech}</span>
        {result.level && (
          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500 dark:bg-slate-700 dark:text-slate-400">
            {result.level}
          </span>
        )}
        {result.frequency_rank && (
          <span className="text-[10px] text-slate-400">
            #{result.frequency_rank}
          </span>
        )}
      </div>
      {result.translations_en.length > 0 && (
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          {result.translations_en.slice(0, 3).join(", ")}
        </p>
      )}
      {result.translations_ru.length > 0 && (
        <p className="mt-0.5 text-xs text-slate-400">
          {result.translations_ru.slice(0, 3).join(", ")}
        </p>
      )}
    </button>
  );
}
