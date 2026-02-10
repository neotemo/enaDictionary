"use client";

import type { WordStatus } from "@/lib/types";

const STATUS_CONFIG: Record<
  WordStatus,
  { label: string; bg: string; activeBg: string; ring: string }
> = {
  unknown: {
    label: "not known",
    bg: "bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400",
    activeBg: "bg-slate-500 text-white dark:bg-slate-500",
    ring: "ring-slate-400",
  },
  learning: {
    label: "learning",
    bg: "bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-400",
    activeBg: "bg-amber-500 text-white dark:bg-amber-600",
    ring: "ring-amber-400",
  },
  known: {
    label: "known",
    bg: "bg-green-50 text-green-600 dark:bg-green-950 dark:text-green-400",
    activeBg: "bg-green-500 text-white dark:bg-green-600",
    ring: "ring-green-400",
  },
};

interface StatusButtonProps {
  status: WordStatus;
  active: boolean;
  onClick: () => void;
}

export default function StatusButton({
  status,
  active,
  onClick,
}: StatusButtonProps) {
  const config = STATUS_CONFIG[status];
  return (
    <button
      onClick={onClick}
      className={`rounded-full px-4 py-1.5 text-sm font-medium transition-all ${
        active ? config.activeBg : config.bg
      } hover:ring-2 ${config.ring}`}
    >
      {config.label}
    </button>
  );
}
