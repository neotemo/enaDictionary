#!/usr/bin/env python3
"""Import merged JSONL data into PostgreSQL."""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import text

from app.database import engine, SessionLocal
from app.models import WordFamily, Form, Derivative, SearchIndex

MERGED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "output", "merged")
BATCH_SIZE = 5000


def load_jsonl(filename: str):
    path = os.path.join(MERGED_DIR, filename)
    with open(path) as f:
        for line in f:
            yield json.loads(line)


def count_lines(filename: str) -> int:
    path = os.path.join(MERGED_DIR, filename)
    with open(path) as f:
        return sum(1 for _ in f)


def import_word_families(session):
    print("\n[1/4] Importing word families...")
    total = count_lines("word_families.jsonl")
    batch = []
    count = 0

    for record in load_jsonl("word_families.jsonl"):
        batch.append({
            "id": record["id"],
            "main_lemma": record["main_lemma"],
            "part_of_speech": record["part_of_speech"],
            "translations_en": json.dumps(record.get("translations_en", [])),
            "translations_ru": json.dumps(record.get("translations_ru", [])),
            "frequency_rank": record.get("frequency_rank"),
            "level": record.get("level"),
            "metadata": json.dumps(record.get("metadata", {})),
        })
        count += 1

        if len(batch) >= BATCH_SIZE:
            session.execute(
                text("""
                    INSERT INTO word_families (id, main_lemma, part_of_speech, translations_en, translations_ru, frequency_rank, level, metadata)
                    VALUES (:id, :main_lemma, :part_of_speech, CAST(:translations_en AS jsonb), CAST(:translations_ru AS jsonb), :frequency_rank, :level, CAST(:metadata AS jsonb))
                """),
                batch,
            )
            session.flush()
            print(f"  {count:>8,} / {total:,}", end="\r")
            batch = []

    if batch:
        session.execute(
            text("""
                INSERT INTO word_families (id, main_lemma, part_of_speech, translations_en, translations_ru, frequency_rank, level, metadata)
                VALUES (:id, :main_lemma, :part_of_speech, CAST(:translations_en AS jsonb), CAST(:translations_ru AS jsonb), :frequency_rank, :level, CAST(:metadata AS jsonb))
            """),
            batch,
        )
        session.flush()

    # Reset sequence
    session.execute(text("SELECT setval('word_families_id_seq', (SELECT MAX(id) FROM word_families))"))
    session.flush()
    print(f"  {count:>8,} / {total:,} — done")


def import_forms(session):
    print("\n[2/4] Importing forms...")
    total = count_lines("forms.jsonl")
    batch = []
    count = 0

    for record in load_jsonl("forms.jsonl"):
        batch.append({
            "word_family_id": record["word_family_id"],
            "surface_form": record["surface_form"],
            "grammar_tags": json.dumps(record["grammar_tags"]),
            "source": record.get("source", "wiktionary"),
        })
        count += 1

        if len(batch) >= BATCH_SIZE:
            session.execute(
                text("""
                    INSERT INTO forms (word_family_id, surface_form, grammar_tags, source, verified)
                    VALUES (:word_family_id, :surface_form, CAST(:grammar_tags AS jsonb), :source, false)
                """),
                batch,
            )
            session.flush()
            print(f"  {count:>8,} / {total:,}", end="\r")
            batch = []

    if batch:
        session.execute(
            text("""
                INSERT INTO forms (word_family_id, surface_form, grammar_tags, source)
                VALUES (:word_family_id, :surface_form, CAST(:grammar_tags AS jsonb), :source)
            """),
            batch,
        )
        session.flush()
    print(f"  {count:>8,} / {total:,} — done")


def import_derivatives(session):
    print("\n[3/4] Importing derivatives...")
    total = count_lines("derivatives.jsonl")
    batch = []
    count = 0

    for record in load_jsonl("derivatives.jsonl"):
        batch.append({
            "word_family_id": record["word_family_id"],
            "surface_form": record["surface_form"],
            "source": "wiktionary",
        })
        count += 1

        if len(batch) >= BATCH_SIZE:
            session.execute(
                text("""
                    INSERT INTO derivatives (word_family_id, surface_form, source)
                    VALUES (:word_family_id, :surface_form, :source)
                """),
                batch,
            )
            session.flush()
            print(f"  {count:>8,} / {total:,}", end="\r")
            batch = []

    if batch:
        session.execute(
            text("""
                INSERT INTO derivatives (word_family_id, surface_form, source)
                VALUES (:word_family_id, :surface_form, :source)
            """),
            batch,
        )
        session.flush()
    print(f"  {count:>8,} / {total:,} — done")


def import_search_index(session):
    print("\n[4/4] Importing search index...")
    total = count_lines("search_index.jsonl")
    batch = []
    count = 0

    for record in load_jsonl("search_index.jsonl"):
        batch.append({
            "surface_form": record["surface_form"],
            "word_family_id": record["word_family_id"],
            "source_type": record["source_type"],
        })
        count += 1

        if len(batch) >= BATCH_SIZE:
            session.execute(
                text("""
                    INSERT INTO search_index (surface_form, word_family_id, source_type)
                    VALUES (:surface_form, :word_family_id, :source_type)
                    ON CONFLICT (surface_form, word_family_id, source_type) DO NOTHING
                """),
                batch,
            )
            session.flush()
            print(f"  {count:>8,} / {total:,}", end="\r")
            batch = []

    if batch:
        session.execute(
            text("""
                INSERT INTO search_index (surface_form, word_family_id, source_type)
                VALUES (:surface_form, :word_family_id, :source_type)
                ON CONFLICT (surface_form, word_family_id, source_type) DO NOTHING
            """),
            batch,
        )
        session.flush()
    print(f"  {count:>8,} / {total:,} — done")


def main():
    print("=" * 60)
    print("enaDictionary — Data Import")
    print("=" * 60)

    session = SessionLocal()
    start = time.time()

    try:
        # Clear existing data
        print("\nClearing existing data...")
        for table in ["search_index", "corpus_links", "corpus_examples",
                       "derivatives", "forms", "word_families"]:
            session.execute(text(f"TRUNCATE {table} CASCADE"))
        session.flush()

        import_word_families(session)
        import_forms(session)
        import_derivatives(session)
        import_search_index(session)

        session.commit()

        elapsed = time.time() - start
        print(f"\n{'=' * 60}")
        print(f"Import complete in {elapsed:.1f}s")

        # Verify counts
        for table in ["word_families", "forms", "derivatives", "search_index"]:
            result = session.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.scalar()
            print(f"  {table}: {count:,}")

        print("=" * 60)

    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
