"""Pydantic schemas for API responses."""

from pydantic import BaseModel


class SearchResult(BaseModel):
    word_family_id: int
    lemma: str
    part_of_speech: str
    translations_en: list[str]
    translations_ru: list[str]
    frequency_rank: int | None
    level: str | None


class FuzzyCorrection(BaseModel):
    original: str
    corrected: str
    similarity: float


class SearchResponse(BaseModel):
    query: str
    detected_language: str
    exact_match: SearchResult | None = None
    also_found: list[SearchResult] = []
    fuzzy_correction: FuzzyCorrection | None = None


class FormOut(BaseModel):
    surface_form: str
    grammar_tags: dict
    translation_en: str | None
    translation_ru: str | None
    source: str


class DerivativeOut(BaseModel):
    surface_form: str
    part_of_speech: str | None
    meaning_en: str | None
    meaning_ru: str | None


class ExampleOut(BaseModel):
    sentence: str
    translation_en: str | None
    translation_ru: str | None
    highlights: list[dict] = []


class WordFamilyCard(BaseModel):
    id: int
    main_lemma: str
    part_of_speech: str
    translations_en: list[str]
    translations_ru: list[str]
    frequency_rank: int | None
    level: str | None
    metadata: dict
    user_status: str | None = None
    forms_by_group: dict[str, list[FormOut]] = {}
    derivatives: list[DerivativeOut] = []
    examples: list[ExampleOut] = []


class StatusUpdate(BaseModel):
    word_family_id: int
    status: str


class WordStatusOut(BaseModel):
    word_family_id: int
    lemma: str
    part_of_speech: str
    translations_en: list[str]
    translations_ru: list[str]
    level: str | None
    status: str


class UserStatsResponse(BaseModel):
    total_known: int
    total_learning: int
    total_unknown: int
    total_words: int
    estimated_text_coverage: float
    by_level: dict[str, dict[str, int]]
