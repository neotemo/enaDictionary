export interface SearchResult {
  word_family_id: number;
  lemma: string;
  part_of_speech: string;
  translations_en: string[];
  translations_ru: string[];
  frequency_rank: number | null;
  level: string | null;
}

export interface FuzzyCorrection {
  original: string;
  corrected: string;
  similarity: number;
}

export interface SearchResponse {
  query: string;
  detected_language: string;
  exact_match: SearchResult | null;
  also_found: SearchResult[];
  fuzzy_correction: FuzzyCorrection | null;
}

export interface FormOut {
  surface_form: string;
  grammar_tags: Record<string, string>;
  translation_en: string | null;
  translation_ru: string | null;
  source: string;
}

export interface DerivativeOut {
  surface_form: string;
  part_of_speech: string | null;
  meaning_en: string | null;
  meaning_ru: string | null;
}

export interface ExampleOut {
  sentence: string;
  translation_en: string | null;
  translation_ru: string | null;
  highlights: { start: number; end: number }[];
}

export interface WordFamilyCard {
  id: number;
  main_lemma: string;
  part_of_speech: string;
  translations_en: string[];
  translations_ru: string[];
  frequency_rank: number | null;
  level: string | null;
  metadata: Record<string, unknown>;
  user_status: string | null;
  forms_by_group: Record<string, FormOut[]>;
  derivatives: DerivativeOut[];
  examples: ExampleOut[];
}

export interface WordStatusOut {
  word_family_id: number;
  lemma: string;
  part_of_speech: string;
  translations_en: string[];
  translations_ru: string[];
  level: string | null;
  status: string;
}

export interface UserStatsResponse {
  total_known: number;
  total_learning: number;
  total_unknown: number;
  total_words: number;
  estimated_text_coverage: number;
  by_level: Record<string, { known: number; total: number }>;
}

export type WordStatus = "unknown" | "learning" | "known";
