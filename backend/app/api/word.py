"""Word Family card endpoint."""

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import WordFamily, Form, Derivative, CorpusLink, CorpusExample
from app.schemas.schemas import WordFamilyCard, FormOut, DerivativeOut, ExampleOut

router = APIRouter()


@router.get("/word/{word_family_id}", response_model=WordFamilyCard)
def get_word_family(
    word_family_id: int,
    user_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    wf = db.get(WordFamily, word_family_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Word family not found")

    # Group forms by screeve (verbs) or case (nouns)
    forms_by_group: dict[str, list[FormOut]] = defaultdict(list)
    for form in wf.forms:
        tags = form.grammar_tags or {}
        if wf.part_of_speech == "verb":
            group_key = tags.get("screeve", "other")
        elif wf.part_of_speech in ("noun", "adj", "pron", "num", "det"):
            group_key = tags.get("case", "other")
        else:
            group_key = "forms"

        forms_by_group[group_key].append(FormOut(
            surface_form=form.surface_form,
            grammar_tags=tags,
            translation_en=form.translation_en,
            translation_ru=form.translation_ru,
            source=form.source or "wiktionary",
        ))

    # Derivatives
    derivatives = [
        DerivativeOut(
            surface_form=d.surface_form,
            part_of_speech=d.part_of_speech,
            meaning_en=d.meaning_en,
            meaning_ru=d.meaning_ru,
        )
        for d in wf.derivatives
    ]

    # Corpus examples
    examples = []
    links = db.query(CorpusLink).filter(CorpusLink.word_family_id == word_family_id).all()
    for link in links:
        ex = db.get(CorpusExample, link.corpus_example_id)
        if ex:
            highlights = []
            if link.highlight_start is not None and link.highlight_end is not None:
                highlights.append({
                    "start": link.highlight_start,
                    "end": link.highlight_end,
                })
            examples.append(ExampleOut(
                sentence=ex.sentence,
                translation_en=ex.translation_en,
                translation_ru=ex.translation_ru,
                highlights=highlights,
            ))

    # User status
    user_status = None
    if user_id:
        row = db.execute(
            text("""
                SELECT status FROM user_word_status
                WHERE user_id = :user_id AND word_family_id = :wf_id
            """),
            {"user_id": user_id, "wf_id": word_family_id},
        ).fetchone()
        if row:
            user_status = row.status

    return WordFamilyCard(
        id=wf.id,
        main_lemma=wf.main_lemma,
        part_of_speech=wf.part_of_speech,
        translations_en=wf.translations_en or [],
        translations_ru=wf.translations_ru or [],
        frequency_rank=wf.frequency_rank,
        level=wf.level,
        metadata=wf.metadata_ or {},
        user_status=user_status,
        forms_by_group=dict(forms_by_group),
        derivatives=derivatives,
        examples=examples,
    )
