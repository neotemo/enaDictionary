#!/usr/bin/env python3
"""Verify data quality and coverage for enaDictionary."""

import json
import os
from collections import Counter, defaultdict

MERGED_DIR = os.path.join(os.path.dirname(__file__), "..", "output", "merged")


def load_jsonl(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f]


def main():
    print("=" * 70)
    print("enaDictionary — Data Quality Report")
    print("=" * 70)

    # Load data
    wf = load_jsonl(os.path.join(MERGED_DIR, "word_families.jsonl"))
    forms = load_jsonl(os.path.join(MERGED_DIR, "forms.jsonl"))
    derivs = load_jsonl(os.path.join(MERGED_DIR, "derivatives.jsonl"))
    search = load_jsonl(os.path.join(MERGED_DIR, "search_index.jsonl"))

    wf_by_id = {w["id"]: w for w in wf}

    # ── 1. Overall Statistics ──
    print("\n1. OVERALL STATISTICS")
    print("-" * 40)
    print(f"  Word families:     {len(wf):>10,}")
    print(f"  Forms:             {len(forms):>10,}")
    print(f"  Derivatives:       {len(derivs):>10,}")
    print(f"  Search index:      {len(search):>10,}")

    # ── 2. POS Distribution ──
    print("\n2. POS DISTRIBUTION")
    print("-" * 40)
    pos_counts = Counter(w["part_of_speech"] for w in wf)
    for pos, count in pos_counts.most_common():
        print(f"  {pos:<15} {count:>8,}")

    # ── 3. Frequency Coverage ──
    print("\n3. FREQUENCY COVERAGE")
    print("-" * 40)
    with_freq = [w for w in wf if w["frequency_rank"] is not None]
    without_freq = [w for w in wf if w["frequency_rank"] is None]
    print(f"  With frequency rank:    {len(with_freq):>8,}")
    print(f"  Without frequency rank: {len(without_freq):>8,}")

    # ── 4. Top-2000 Analysis ──
    print("\n4. TOP-2000 WORD ANALYSIS (MVP Vocabulary)")
    print("-" * 40)
    top2000 = sorted(with_freq, key=lambda w: w["frequency_rank"])[:2000]

    # Forms per word family
    forms_by_wf = defaultdict(list)
    for f in forms:
        forms_by_wf[f["word_family_id"]].append(f)

    top_with_forms = sum(1 for w in top2000 if forms_by_wf[w["id"]])
    top_with_translations = sum(1 for w in top2000 if w["translations_en"])

    pos_in_top = Counter(w["part_of_speech"] for w in top2000)
    print(f"  With forms:           {top_with_forms:>6,} / 2,000")
    print(f"  With EN translations: {top_with_translations:>6,} / 2,000")
    print(f"  POS in top-2000:")
    for pos, count in pos_in_top.most_common():
        print(f"    {pos:<15} {count:>6,}")

    # Average forms per word
    form_counts = [len(forms_by_wf[w["id"]]) for w in top2000]
    avg_forms = sum(form_counts) / len(form_counts) if form_counts else 0
    max_forms = max(form_counts) if form_counts else 0
    print(f"  Avg forms per word:   {avg_forms:.1f}")
    print(f"  Max forms per word:   {max_forms:,}")

    # ── 5. CEFR Level Distribution ──
    print("\n5. CEFR LEVEL DISTRIBUTION")
    print("-" * 40)
    level_counts = Counter(w["level"] for w in wf if w["level"])
    for level in ["A1", "A2", "B1", "B2", "C1"]:
        count = level_counts.get(level, 0)
        bar = "#" * (count // 50)
        print(f"  {level}: {count:>6,}  {bar}")

    # ── 6. Search Index Breakdown ──
    print("\n6. SEARCH INDEX BREAKDOWN")
    print("-" * 40)
    source_counts = Counter(s["source_type"] for s in search)
    for source_type, count in source_counts.most_common():
        print(f"  {source_type:<20} {count:>10,}")

    # Unique surface forms
    unique_surfaces = len(set(s["surface_form"] for s in search))
    print(f"  Unique surface forms: {unique_surfaces:>9,}")

    # ── 7. Form Source Distribution ──
    print("\n7. FORM SOURCE DISTRIBUTION")
    print("-" * 40)
    form_sources = Counter(f.get("source", "unknown") for f in forms)
    for source, count in form_sources.most_common():
        print(f"  {source:<15} {count:>10,}")

    # ── 8. Sample Entries ──
    print("\n8. SAMPLE ENTRIES (Top-10 by frequency)")
    print("-" * 70)
    for w in top2000[:10]:
        wf_forms = forms_by_wf[w["id"]]
        wf_derivs = [d for d in derivs if d["word_family_id"] == w["id"]]
        form_sources_for_wf = Counter(f.get("source", "?") for f in wf_forms)

        print(f"\n  #{w['frequency_rank']} {w['main_lemma']} ({w['part_of_speech']}) "
              f"[{w.get('level', '?')}]")
        print(f"    EN: {', '.join(w['translations_en'][:3])}")
        print(f"    Forms: {len(wf_forms)} "
              f"(wiktionary: {form_sources_for_wf.get('wiktionary', 0)}, "
              f"unimorph: {form_sources_for_wf.get('unimorph', 0)})")
        if wf_derivs:
            deriv_words = [d["surface_form"] for d in wf_derivs[:3]]
            print(f"    Derivatives: {', '.join(deriv_words)}")

    # ── 9. Gaps and Issues ──
    print("\n\n9. GAPS AND ISSUES")
    print("-" * 40)

    # Words without any forms
    no_forms = sum(1 for w in wf if not forms_by_wf[w["id"]])
    print(f"  Word families with 0 forms:  {no_forms:,}")

    # Words without translations
    no_trans = sum(1 for w in wf if not w["translations_en"])
    print(f"  Word families with 0 EN translations: {no_trans:,}")

    # Top-2000 without Russian translations (all for now)
    no_ru = sum(1 for w in top2000 if not w.get("translations_ru"))
    print(f"  Top-2000 without RU translations: {no_ru:,} (expected — Phase 2)")

    print("\n" + "=" * 70)
    print("Verification complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()
