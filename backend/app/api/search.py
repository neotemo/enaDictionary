"""Search endpoint: trilingual search with fuzzy matching."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.schemas import SearchResponse, SearchResult, FuzzyCorrection

router = APIRouter()


def detect_language(query: str) -> str:
    """Detect language by alphabet."""
    for ch in query:
        if "\u10D0" <= ch <= "\u10FA":
            return "ka"
        if "\u0400" <= ch <= "\u04FF":
            return "ru"
        if "a" <= ch.lower() <= "z":
            return "en"
    return "unknown"


@router.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    detected = detect_language(q)

    # Step 1: Exact match
    exact_rows = db.execute(
        text("""
            SELECT si.word_family_id, si.source_type,
                   wf.main_lemma, wf.part_of_speech,
                   wf.translations_en, wf.translations_ru,
                   wf.frequency_rank, wf.level
            FROM search_index si
            JOIN word_families wf ON wf.id = si.word_family_id
            WHERE si.surface_form = :q
            ORDER BY wf.frequency_rank ASC NULLS LAST
            LIMIT :limit
        """),
        {"q": q, "limit": limit},
    ).fetchall()

    if exact_rows:
        results = [
            SearchResult(
                word_family_id=row.word_family_id,
                lemma=row.main_lemma,
                part_of_speech=row.part_of_speech,
                translations_en=row.translations_en or [],
                translations_ru=row.translations_ru or [],
                frequency_rank=row.frequency_rank,
                level=row.level,
            )
            for row in exact_rows
        ]
        return SearchResponse(
            query=q,
            detected_language=detected,
            exact_match=results[0],
            also_found=results[1:],
        )

    # Step 2: Fuzzy match with pg_trgm
    fuzzy_rows = db.execute(
        text("""
            SELECT si.word_family_id, si.surface_form,
                   similarity(si.surface_form, :q) AS sim,
                   wf.main_lemma, wf.part_of_speech,
                   wf.translations_en, wf.translations_ru,
                   wf.frequency_rank, wf.level
            FROM search_index si
            JOIN word_families wf ON wf.id = si.word_family_id
            WHERE si.surface_form % :q
            ORDER BY sim DESC, wf.frequency_rank ASC NULLS LAST
            LIMIT :limit
        """),
        {"q": q, "limit": limit},
    ).fetchall()

    if fuzzy_rows:
        best = fuzzy_rows[0]
        results = [
            SearchResult(
                word_family_id=row.word_family_id,
                lemma=row.main_lemma,
                part_of_speech=row.part_of_speech,
                translations_en=row.translations_en or [],
                translations_ru=row.translations_ru or [],
                frequency_rank=row.frequency_rank,
                level=row.level,
            )
            for row in fuzzy_rows
        ]
        correction = FuzzyCorrection(
            original=q,
            corrected=best.surface_form,
            similarity=round(best.sim, 3),
        )
        return SearchResponse(
            query=q,
            detected_language=detected,
            exact_match=results[0],
            also_found=results[1:],
            fuzzy_correction=correction,
        )

    # No results
    return SearchResponse(
        query=q,
        detected_language=detected,
    )
