"use client";

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import { getWordFamily, setWordStatus } from "@/lib/api";
import type { WordFamilyCard, WordStatus, FormOut } from "@/lib/types";
import StatusButton from "@/components/StatusButton";

// Georgian screeve names
const SCREEVE_NAMES: Record<string, string> = {
  present: "აწმყო (Present)",
  imperfect: "უწყვეტელი (Imperfect)",
  aorist: "წყვეტილი (Aorist)",
  future: "მყოფადი (Future)",
  conditional: "პირობითი (Conditional)",
  subjunctive: "კავშირებითი (Subjunctive)",
  optative: "ოპტატივი (Optative)",
  other: "Other forms",
};

// Georgian case names
const CASE_NAMES: Record<string, string> = {
  nominative: "სახელობითი (Nom.)",
  ergative: "მოთხრობითი (Erg.)",
  dative: "მიცემითი (Dat.)",
  genitive: "ნათესაობითი (Gen.)",
  instrumental: "მოქმედებითი (Inst.)",
  vocative: "წოდებითი (Voc.)",
  adverbial: "ვითარებითი (Adv.)",
  other: "Other forms",
  forms: "Forms",
};

export default function WordPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const router = useRouter();
  const [card, setCard] = useState<WordFamilyCard | null>(null);
  const [loading, setLoading] = useState(true);
  const [currentStatus, setCurrentStatus] = useState<WordStatus | null>(null);

  useEffect(() => {
    setLoading(true);
    getWordFamily(Number(id))
      .then((data) => {
        setCard(data);
        setCurrentStatus((data.user_status as WordStatus) || null);
      })
      .catch(() => setCard(null))
      .finally(() => setLoading(false));
  }, [id]);

  const handleStatus = async (status: WordStatus) => {
    if (!card) return;
    const newStatus = currentStatus === status ? null : status;
    setCurrentStatus(newStatus);
    try {
      if (newStatus) {
        await setWordStatus(card.id, newStatus);
      } else {
        await setWordStatus(card.id, "unknown");
      }
    } catch {
      setCurrentStatus(currentStatus);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center pt-32">
        <div className="h-8 w-8 animate-spin rounded-full border-3 border-blue-500 border-t-transparent" />
      </div>
    );
  }

  if (!card) {
    return (
      <div className="px-4 pt-16 text-center">
        <p className="text-lg text-slate-400">Word not found</p>
        <button
          onClick={() => router.push("/")}
          className="mt-4 text-blue-600 underline"
        >
          Back to search
        </button>
      </div>
    );
  }

  return (
    <div className="px-4 pb-8 pt-6">
      {/* Back button */}
      <button
        onClick={() => router.back()}
        className="mb-4 flex items-center gap-1 text-sm text-slate-400 hover:text-slate-600"
      >
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 19.5 8.25 12l7.5-7.5" />
        </svg>
        Back
      </button>

      {/* Header */}
      <div className="mb-4">
        <h1 className="ka-text-xl font-bold">{card.main_lemma}</h1>
        <div className="mt-1 flex items-center gap-2 text-sm text-slate-500">
          <span>{card.part_of_speech}</span>
          {card.level && (
            <span className="rounded bg-blue-100 px-1.5 py-0.5 text-xs font-medium text-blue-700 dark:bg-blue-900 dark:text-blue-300">
              {card.level}
            </span>
          )}
          {card.frequency_rank && (
            <span className="text-xs text-slate-400">#{card.frequency_rank}</span>
          )}
        </div>
      </div>

      {/* Translations */}
      <div className="mb-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800">
        {card.translations_en.length > 0 && (
          <p className="text-base font-medium text-slate-700 dark:text-slate-200">
            {card.translations_en.join(", ")}
          </p>
        )}
        {card.translations_ru.length > 0 && (
          <p className="mt-1 text-sm text-slate-400">
            {card.translations_ru.join(", ")}
          </p>
        )}
      </div>

      {/* Status buttons */}
      <div className="mb-6 flex gap-2">
        {(["unknown", "learning", "known"] as WordStatus[]).map((s) => (
          <StatusButton
            key={s}
            status={s}
            active={currentStatus === s}
            onClick={() => handleStatus(s)}
          />
        ))}
      </div>

      {/* Forms */}
      {Object.keys(card.forms_by_group).length > 0 && (
        <section className="mb-6">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
            Forms
          </h2>
          {Object.entries(card.forms_by_group).map(([group, forms], idx) => (
            <FormsAccordion
              key={group}
              group={group}
              forms={forms}
              partOfSpeech={card.part_of_speech}
              defaultOpen={idx === 0}
            />
          ))}
        </section>
      )}

      {/* Derivatives */}
      {card.derivatives.length > 0 && (
        <section className="mb-6">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
            Derivatives
          </h2>
          <div className="rounded-xl border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-800">
            {card.derivatives.map((d, i) => (
              <div
                key={i}
                className={`px-4 py-3 ${i > 0 ? "border-t border-slate-100 dark:border-slate-700" : ""}`}
              >
                <span className="ka-text font-medium">{d.surface_form}</span>
                {d.part_of_speech && (
                  <span className="ml-2 text-xs text-slate-400">{d.part_of_speech}</span>
                )}
                {d.meaning_en && (
                  <p className="text-sm text-slate-600 dark:text-slate-300">{d.meaning_en}</p>
                )}
                {d.meaning_ru && (
                  <p className="text-xs text-slate-400">{d.meaning_ru}</p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Examples */}
      {card.examples.length > 0 && (
        <section className="mb-6">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
            Examples
          </h2>
          <div className="space-y-3">
            {card.examples.map((ex, i) => (
              <div
                key={i}
                className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800"
              >
                <p className="ka-text">
                  <HighlightedSentence
                    sentence={ex.sentence}
                    highlights={ex.highlights}
                  />
                </p>
                {ex.translation_en && (
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
                    {ex.translation_en}
                  </p>
                )}
                {ex.translation_ru && (
                  <p className="text-xs text-slate-400">{ex.translation_ru}</p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

function FormsAccordion({
  group,
  forms,
  partOfSpeech,
  defaultOpen,
}: {
  group: string;
  forms: FormOut[];
  partOfSpeech: string;
  defaultOpen: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);

  const nameMap = partOfSpeech === "verb" ? SCREEVE_NAMES : CASE_NAMES;
  const displayName = nameMap[group] || group;

  return (
    <div className="mb-2 rounded-xl border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-800">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between px-4 py-3 text-left"
      >
        <span className="text-sm font-medium">{displayName}</span>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">{forms.length}</span>
          <svg
            className={`h-4 w-4 text-slate-400 transition-transform ${open ? "rotate-180" : ""}`}
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="m19.5 8.25-7.5 7.5-7.5-7.5" />
          </svg>
        </div>
      </button>
      {open && (
        <div className="border-t border-slate-100 dark:border-slate-700">
          {forms.map((f, i) => (
            <div
              key={i}
              className={`flex items-baseline justify-between px-4 py-2 ${
                i > 0 ? "border-t border-slate-50 dark:border-slate-750" : ""
              }`}
            >
              <div>
                <span className="ka-text">{f.surface_form}</span>
                {f.grammar_tags.person && (
                  <span className="ml-2 text-xs text-slate-400">
                    {f.grammar_tags.person}
                    {f.grammar_tags.number ? ` ${f.grammar_tags.number}` : ""}
                  </span>
                )}
              </div>
              <div className="text-right">
                {f.translation_en && (
                  <span className="text-xs text-slate-500">{f.translation_en}</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function HighlightedSentence({
  sentence,
  highlights,
}: {
  sentence: string;
  highlights: { start: number; end: number }[];
}) {
  if (highlights.length === 0) return <>{sentence}</>;

  const parts: React.ReactNode[] = [];
  let lastEnd = 0;

  const sorted = [...highlights].sort((a, b) => a.start - b.start);
  for (const h of sorted) {
    if (h.start > lastEnd) {
      parts.push(sentence.slice(lastEnd, h.start));
    }
    parts.push(
      <mark key={h.start} className="rounded bg-yellow-200 px-0.5 dark:bg-yellow-800">
        {sentence.slice(h.start, h.end)}
      </mark>,
    );
    lastEnd = h.end;
  }
  if (lastEnd < sentence.length) {
    parts.push(sentence.slice(lastEnd));
  }

  return <>{parts}</>;
}
