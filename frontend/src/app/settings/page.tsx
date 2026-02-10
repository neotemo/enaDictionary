"use client";

import { useState } from "react";

export default function SettingsPage() {
  const [translationLang, setTranslationLang] = useState("en");
  const [screeveMode, setScreeveMode] = useState("basic");
  const [userLevel, setUserLevel] = useState("A1");

  return (
    <div className="px-4 pt-6">
      <h1 className="mb-6 text-xl font-bold">Settings</h1>

      {/* Translation language */}
      <SettingGroup label="Translation Language">
        <div className="flex gap-2">
          {[
            { key: "en", label: "English" },
            { key: "ru", label: "Russian" },
            { key: "both", label: "Both" },
          ].map((opt) => (
            <button
              key={opt.key}
              onClick={() => setTranslationLang(opt.key)}
              className={`rounded-lg px-4 py-2 text-sm font-medium transition-colors ${
                translationLang === opt.key
                  ? "bg-blue-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </SettingGroup>

      {/* Screeve mode */}
      <SettingGroup label="Verb Forms Display">
        <div className="flex gap-2">
          {[
            { key: "basic", label: "4 Basic", desc: "Present, Imperfect, Aorist, Future" },
            { key: "all", label: "All 11", desc: "All screeves including subjunctive, optative" },
          ].map((opt) => (
            <button
              key={opt.key}
              onClick={() => setScreeveMode(opt.key)}
              className={`flex-1 rounded-lg px-4 py-3 text-left transition-colors ${
                screeveMode === opt.key
                  ? "border-2 border-blue-500 bg-blue-50 dark:bg-blue-950"
                  : "border-2 border-transparent bg-slate-100 dark:bg-slate-800"
              }`}
            >
              <span className="text-sm font-medium">{opt.label}</span>
              <p className="mt-0.5 text-xs text-slate-400">{opt.desc}</p>
            </button>
          ))}
        </div>
      </SettingGroup>

      {/* User level */}
      <SettingGroup label="Your Level">
        <div className="flex gap-2">
          {["A1", "A2", "B1", "B2", "C1"].map((level) => (
            <button
              key={level}
              onClick={() => setUserLevel(level)}
              className={`flex-1 rounded-lg py-2 text-center text-sm font-medium transition-colors ${
                userLevel === level
                  ? "bg-blue-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              {level}
            </button>
          ))}
        </div>
      </SettingGroup>

      {/* About */}
      <div className="mt-8 text-center text-sm text-slate-400">
        <p>enaDictionary v0.1.0</p>
        <p className="mt-1">Georgian Language Dictionary</p>
      </div>
    </div>
  );
}

function SettingGroup({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="mb-6">
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wider text-slate-400">
        {label}
      </h2>
      {children}
    </div>
  );
}
