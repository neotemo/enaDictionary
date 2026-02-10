"use client";

import { useEffect, useState } from "react";
import { getUserStats } from "@/lib/api";
import type { UserStatsResponse } from "@/lib/types";

const LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1"];
const LEVEL_COLORS: Record<string, string> = {
  A1: "bg-green-500",
  A2: "bg-emerald-500",
  B1: "bg-blue-500",
  B2: "bg-indigo-500",
  C1: "bg-purple-500",
};

export default function ProgressPage() {
  const [stats, setStats] = useState<UserStatsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getUserStats()
      .then(setStats)
      .catch(() => setStats(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center pt-32">
        <div className="h-8 w-8 animate-spin rounded-full border-3 border-blue-500 border-t-transparent" />
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="px-4 pt-16 text-center text-slate-400">
        <p>Could not load stats</p>
      </div>
    );
  }

  const knownPct = stats.total_words > 0
    ? Math.round((stats.total_known / stats.total_words) * 100)
    : 0;

  return (
    <div className="px-4 pt-6">
      <h1 className="mb-6 text-xl font-bold">Progress</h1>

      {/* Main progress */}
      <div className="mb-6 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-700 dark:bg-slate-800">
        <div className="mb-2 flex items-end justify-between">
          <div>
            <p className="text-3xl font-bold text-blue-600">{stats.total_known}</p>
            <p className="text-sm text-slate-500">of {stats.total_words} words known</p>
          </div>
          <p className="text-lg font-semibold text-slate-600 dark:text-slate-300">
            {knownPct}%
          </p>
        </div>
        <div className="h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700">
          <div
            className="h-full rounded-full bg-gradient-to-r from-blue-500 to-green-500 transition-all"
            style={{ width: `${knownPct}%` }}
          />
        </div>
      </div>

      {/* Stats grid */}
      <div className="mb-6 grid grid-cols-3 gap-3">
        <StatCard
          label="Known"
          value={stats.total_known}
          color="text-green-600"
          bg="bg-green-50 dark:bg-green-950"
        />
        <StatCard
          label="Learning"
          value={stats.total_learning}
          color="text-amber-600"
          bg="bg-amber-50 dark:bg-amber-950"
        />
        <StatCard
          label="Remaining"
          value={stats.total_unknown}
          color="text-slate-500"
          bg="bg-slate-50 dark:bg-slate-800"
        />
      </div>

      {/* Text coverage */}
      <div className="mb-6 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-700 dark:bg-slate-800">
        <h2 className="mb-1 text-sm font-semibold uppercase tracking-wider text-slate-400">
          Estimated Text Coverage
        </h2>
        <p className="text-2xl font-bold">
          {Math.round(stats.estimated_text_coverage * 100)}%
        </p>
        <p className="text-xs text-slate-400">
          of Georgian text you can understand
        </p>
      </div>

      {/* By level */}
      <div className="mb-6">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
          By Level
        </h2>
        <div className="space-y-3">
          {LEVEL_ORDER.map((level) => {
            const data = stats.by_level[level];
            if (!data) return null;
            const pct = data.total > 0 ? Math.round((data.known / data.total) * 100) : 0;
            return (
              <div key={level}>
                <div className="mb-1 flex items-center justify-between text-sm">
                  <span className="font-medium">{level}</span>
                  <span className="text-slate-500">
                    {data.known} / {data.total}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700">
                  <div
                    className={`h-full rounded-full transition-all ${LEVEL_COLORS[level] || "bg-blue-500"}`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  color,
  bg,
}: {
  label: string;
  value: number;
  color: string;
  bg: string;
}) {
  return (
    <div className={`rounded-xl p-4 text-center ${bg}`}>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </div>
  );
}
