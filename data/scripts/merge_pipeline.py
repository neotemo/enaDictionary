#!/usr/bin/env python3
"""
Merge pipeline: combine kaikki.org, UniMorph, and frequency data
into final datasets ready for PostgreSQL import.

Steps:
1. Load word_families from kaikki.org as the base
2. Load forms from kaikki.org
3. Enrich with UniMorph forms (match by lemma)
4. Assign frequency_rank from Leipzig
5. Assign approximate CEFR level by frequency
6. Build search_index
"""

import json
import os
from collections import Counter, defaultdict

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")
MERGED_DIR = os.path.join(OUTPUT_DIR, "merged")

# CEFR level thresholds based on frequency rank
CEFR_THRESHOLDS = [
    (200, "A1"),
    (500, "A2"),
    (1200, "B1"),
    (2500, "B2"),
    (5000, "C1"),
]


def assign_level(rank: int | None) -> str | None:
    """Assign CEFR level based on frequency rank."""
    if rank is None:
        return None
    for threshold, level in CEFR_THRESHOLDS:
        if rank <= threshold:
            return level
    return None


def load_jsonl(path: str) -> list[dict]:
    """Load a JSONL file into a list of dicts."""
    results = []
    with open(path) as f:
        for line in f:
            results.append(json.loads(line))
    return results


def main():
    os.makedirs(MERGED_DIR, exist_ok=True)

    print("=" * 60)
    print("Merge Pipeline")
    print("=" * 60)

    stats = Counter()

    # ── Step 1: Load word families ──
    print("\n[1/6] Loading word families from kaikki.org...")
    word_families = load_jsonl(os.path.join(OUTPUT_DIR, "word_families.jsonl"))
    lemma_to_wf = {}  # lemma → word_family record
    id_to_wf = {}     # id → word_family record
    for wf in word_families:
        wf["frequency_rank"] = None
        wf["level"] = None
        wf["translations_ru"] = []
        lemma_to_wf[wf["main_lemma"]] = wf
        id_to_wf[wf["id"]] = wf
    print(f"  Loaded {len(word_families):,} word families")

    # ── Step 2: Load kaikki.org forms ──
    print("\n[2/6] Loading forms from kaikki.org...")
    kaikki_forms = load_jsonl(os.path.join(OUTPUT_DIR, "forms.jsonl"))
    print(f"  Loaded {len(kaikki_forms):,} forms")

    # Build a set of (word_family_id, surface_form) to avoid duplicates
    existing_forms = set()
    for form in kaikki_forms:
        existing_forms.add((form["word_family_id"], form["surface_form"]))

    # ── Step 3: Enrich with UniMorph forms ──
    print("\n[3/6] Enriching with UniMorph forms...")
    unimorph_forms = load_jsonl(os.path.join(OUTPUT_DIR, "unimorph_forms.jsonl"))

    new_forms_from_unimorph = []
    unmatched_lemmas = set()

    for uf in unimorph_forms:
        lemma = uf["lemma"]
        wf = lemma_to_wf.get(lemma)
        if wf is None:
            unmatched_lemmas.add(lemma)
            stats["unimorph_unmatched"] += 1
            continue

        wf_id = wf["id"]
        surface = uf["surface_form"]

        # Skip if this exact form already exists from kaikki
        if (wf_id, surface) in existing_forms:
            stats["unimorph_duplicate"] += 1
            continue

        new_form = {
            "word_family_id": wf_id,
            "surface_form": surface,
            "grammar_tags": uf["grammar_tags"],
            "source": "unimorph",
        }
        new_forms_from_unimorph.append(new_form)
        existing_forms.add((wf_id, surface))
        stats["unimorph_added"] += 1

    all_forms = kaikki_forms + new_forms_from_unimorph
    print(f"  UniMorph forms added:      {stats['unimorph_added']:,}")
    print(f"  UniMorph duplicates:       {stats['unimorph_duplicate']:,}")
    print(f"  UniMorph unmatched lemmas: {len(unmatched_lemmas):,}")
    print(f"  Total forms now:           {len(all_forms):,}")

    # ── Step 4: Assign frequency rank ──
    print("\n[4/6] Assigning frequency ranks from Leipzig...")
    frequency_data = load_jsonl(os.path.join(OUTPUT_DIR, "frequency.jsonl"))

    # Build surface_form → frequency mapping
    surface_to_freq = {}
    for fd in frequency_data:
        surface_to_freq[fd["word"]] = fd

    # Build reverse index: surface_form → word_family_id
    form_to_wf_ids = defaultdict(set)
    for form in all_forms:
        form_to_wf_ids[form["surface_form"]].add(form["word_family_id"])
    # Also add lemmas
    for wf in word_families:
        form_to_wf_ids[wf["main_lemma"]].add(wf["id"])

    # For each word family, accumulate frequency from all its forms
    wf_cumulative_freq = Counter()
    for surface, freq_entry in surface_to_freq.items():
        wf_ids = form_to_wf_ids.get(surface, set())
        for wf_id in wf_ids:
            wf_cumulative_freq[wf_id] += freq_entry["frequency"]
            stats["freq_matched"] += 1

    # Sort by cumulative frequency and assign rank
    ranked = sorted(wf_cumulative_freq.items(), key=lambda x: -x[1])
    for rank, (wf_id, cum_freq) in enumerate(ranked, 1):
        wf = id_to_wf[wf_id]
        wf["frequency_rank"] = rank
        wf["cumulative_frequency"] = cum_freq

    # Also check direct lemma matches for unmatched word families
    direct_matches = 0
    for wf in word_families:
        if wf["frequency_rank"] is not None:
            continue
        freq_entry = surface_to_freq.get(wf["main_lemma"])
        if freq_entry:
            direct_matches += 1

    wf_with_freq = sum(1 for wf in word_families if wf["frequency_rank"] is not None)
    print(f"  Word families with frequency: {wf_with_freq:,} / {len(word_families):,}")
    print(f"  Top-2000 families assigned")

    # ── Step 5: Assign CEFR levels ──
    print("\n[5/6] Assigning CEFR levels...")
    level_counts = Counter()
    for wf in word_families:
        wf["level"] = assign_level(wf["frequency_rank"])
        if wf["level"]:
            level_counts[wf["level"]] += 1

    for level in ["A1", "A2", "B1", "B2", "C1"]:
        print(f"  {level}: {level_counts.get(level, 0):,} words")
    print(f"  No level: {sum(1 for wf in word_families if wf['level'] is None):,}")

    # ── Step 6: Build search_index ──
    print("\n[6/6] Building search index...")

    search_entries = {}  # (surface_form, wf_id, source_type) → True

    # Add all forms
    for form in all_forms:
        key = (form["surface_form"], form["word_family_id"], "form")
        search_entries[key] = True
        stats["search_forms"] += 1

    # Add all lemmas
    for wf in word_families:
        key = (wf["main_lemma"], wf["id"], "lemma")
        search_entries[key] = True
        stats["search_lemmas"] += 1

    # Add EN translations
    for wf in word_families:
        for trans in wf.get("translations_en", []):
            key = (trans.lower(), wf["id"], "translation_en")
            search_entries[key] = True
            stats["search_translations_en"] += 1

    print(f"  Search index entries:    {len(search_entries):,}")
    print(f"    from forms:            {stats['search_forms']:,}")
    print(f"    from lemmas:           {stats['search_lemmas']:,}")
    print(f"    from EN translations:  {stats['search_translations_en']:,}")

    # ── Write outputs ──
    print("\n" + "=" * 60)
    print("Writing merged data...")

    # Word families
    wf_path = os.path.join(MERGED_DIR, "word_families.jsonl")
    with open(wf_path, "w") as f:
        for wf in word_families:
            # Remove cumulative_frequency (internal only)
            out = {k: v for k, v in wf.items() if k != "cumulative_frequency"}
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
    print(f"  word_families.jsonl:  {len(word_families):,} records")

    # Forms
    forms_path = os.path.join(MERGED_DIR, "forms.jsonl")
    with open(forms_path, "w") as f:
        for form in all_forms:
            f.write(json.dumps(form, ensure_ascii=False) + "\n")
    print(f"  forms.jsonl:          {len(all_forms):,} records")

    # Derivatives
    derivatives = load_jsonl(os.path.join(OUTPUT_DIR, "derivatives.jsonl"))
    deriv_path = os.path.join(MERGED_DIR, "derivatives.jsonl")
    with open(deriv_path, "w") as f:
        for d in derivatives:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"  derivatives.jsonl:    {len(derivatives):,} records")

    # Search index
    si_path = os.path.join(MERGED_DIR, "search_index.jsonl")
    with open(si_path, "w") as f:
        for (surface, wf_id, source_type) in search_entries:
            record = {
                "surface_form": surface,
                "word_family_id": wf_id,
                "source_type": source_type,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"  search_index.jsonl:   {len(search_entries):,} records")

    print()
    print("=" * 60)
    print("Merge complete!")
    print(f"Output: {os.path.abspath(MERGED_DIR)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
