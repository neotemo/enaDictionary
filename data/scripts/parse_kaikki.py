#!/usr/bin/env python3
"""Parse kaikki.org Georgian Wiktionary JSONL into structured data."""

import json
import os
from collections import Counter

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "raw")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")

# Tags to skip (not actual word forms)
SKIP_TAGS = {"romanization", "table-tags", "inflection-template"}

# Map kaikki.org tags to our grammar_tags structure
CASE_TAGS = {
    "nominative", "ergative", "dative", "genitive",
    "instrumental", "vocative", "adverbial",
}
NUMBER_TAGS = {"singular", "plural"}
PERSON_TAGS = {"first-person", "second-person", "third-person"}

# Verb screeve mapping from kaikki.org tags
SCREEVE_MAP = {
    frozenset({"present"}): "present",
    frozenset({"imperfect"}): "imperfect",
    frozenset({"present", "subjunctive"}): "present_subjunctive",
    frozenset({"future"}): "future",
    frozenset({"conditional"}): "conditional",
    frozenset({"future", "subjunctive"}): "future_subjunctive",
    frozenset({"aorist"}): "aorist",
    frozenset({"aorist", "subjunctive"}): "aorist_subjunctive",
    frozenset({"perfect"}): "perfect",
    frozenset({"pluperfect"}): "pluperfect",
    frozenset({"perfect", "subjunctive"}): "perfect_subjunctive",
}

PERSON_MAP = {
    ("first-person", "singular"): "1sg",
    ("second-person", "singular"): "2sg",
    ("third-person", "singular"): "3sg",
    ("first-person", "plural"): "1pl",
    ("second-person", "plural"): "2pl",
    ("third-person", "plural"): "3pl",
}

# POS types we care about
INCLUDE_POS = {"noun", "verb", "adj", "adv", "pron", "num", "conj", "postp",
               "particle", "det", "intj", "prep", "phrase"}


def classify_form_tags(tags: list[str], pos: str) -> dict | None:
    """Convert kaikki.org form tags into our grammar_tags structure."""
    tag_set = set(tags)

    # Skip non-word-form entries
    if tag_set & SKIP_TAGS:
        return None
    if "participle" in tag_set or "noun-from-verb" in tag_set:
        return None  # Skip participles for now

    grammar = {}

    if pos == "verb":
        # Determine person
        person_tag = tag_set & PERSON_TAGS
        number_tag = tag_set & NUMBER_TAGS
        if person_tag and number_tag:
            key = (person_tag.pop(), number_tag.pop())
            grammar["person"] = PERSON_MAP.get(key)

        # Determine screeve
        screeve_tags = tag_set - PERSON_TAGS - NUMBER_TAGS - {"archaic"}
        # Remove source-related tags
        screeve_tags -= {"perfective", "imperfective"}
        for tag_combo, screeve_name in SCREEVE_MAP.items():
            if tag_combo <= screeve_tags:
                grammar["screeve"] = screeve_name
                break

        if not grammar.get("screeve") or not grammar.get("person"):
            return None  # Can't classify this verb form

    elif pos in ("noun", "adj", "pron", "num", "det"):
        # Determine case
        case_tag = tag_set & CASE_TAGS
        if case_tag:
            grammar["case"] = case_tag.pop()
        else:
            # Check for postpositional forms
            postposition_tags = tag_set - NUMBER_TAGS - {"archaic"}
            if postposition_tags:
                grammar["postposition"] = "+".join(sorted(postposition_tags))
            else:
                return None

        # Determine number
        number_tag = tag_set & NUMBER_TAGS
        if number_tag:
            grammar["number"] = number_tag.pop()

        if "archaic" in tag_set:
            grammar["archaic"] = True

    else:
        # Other POS — just store raw tags
        grammar["tags"] = tags

    return grammar


def extract_translations(senses: list[dict]) -> list[str]:
    """Extract English translations from senses."""
    translations = []
    for sense in senses:
        glosses = sense.get("glosses", [])
        for gloss in glosses:
            if gloss and gloss not in translations:
                translations.append(gloss)
    return translations


def extract_derivatives(entry: dict) -> list[dict]:
    """Extract derived words from the entry."""
    results = []
    # Check top-level 'derived'
    for d in entry.get("derived", []):
        word = d.get("word")
        if word:
            results.append({
                "surface_form": word,
                "roman": d.get("roman"),
            })

    # Check senses-level 'derived'
    for sense in entry.get("senses", []):
        for d in sense.get("derived", []):
            if isinstance(d, dict):
                word = d.get("word")
            elif isinstance(d, str):
                word = d
            else:
                continue
            if word and not any(r["surface_form"] == word for r in results):
                results.append({"surface_form": word})

    return results


def parse_entry(entry: dict) -> dict | None:
    """Parse a single kaikki.org entry into our structure."""
    pos = entry.get("pos", "")
    if pos not in INCLUDE_POS:
        return None

    word = entry.get("word", "")
    if not word:
        return None

    # Skip entries that are just romanizations or non-Georgian
    if not any("\u10D0" <= c <= "\u10FA" for c in word):
        return None

    senses = entry.get("senses", [])
    translations_en = extract_translations(senses)
    if not translations_en:
        return None  # No translations = not useful

    # Extract forms
    forms = []
    raw_forms = entry.get("forms", [])
    for raw_form in raw_forms:
        surface = raw_form.get("form", "")
        if not surface or surface == "-":
            continue
        # Must contain Georgian characters
        if not any("\u10D0" <= c <= "\u10FA" for c in surface):
            continue

        tags = raw_form.get("tags", [])
        grammar = classify_form_tags(tags, pos)
        if grammar is None:
            continue

        forms.append({
            "surface_form": surface,
            "grammar_tags": grammar,
            "source": "wiktionary",
        })

    # Extract derivatives
    derivatives = extract_derivatives(entry)

    # Build metadata
    metadata = {}
    etymology = entry.get("etymology_text")
    if etymology:
        metadata["etymology"] = etymology

    categories = []
    for sense in senses:
        for cat in sense.get("categories", []):
            name = cat.get("name", "")
            if name and cat.get("kind") == "other":
                orig = cat.get("orig", "")
                if orig.startswith("ka:"):
                    categories.append(orig[3:])
    if categories:
        metadata["categories"] = categories

    return {
        "main_lemma": word,
        "part_of_speech": pos,
        "translations_en": translations_en,
        "metadata": metadata,
        "forms": forms,
        "derivatives": derivatives,
    }


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    input_path = os.path.join(RAW_DIR, "kaikki-ka.jsonl")
    wf_path = os.path.join(OUTPUT_DIR, "word_families.jsonl")
    forms_path = os.path.join(OUTPUT_DIR, "forms.jsonl")
    deriv_path = os.path.join(OUTPUT_DIR, "derivatives.jsonl")

    print("=" * 60)
    print("Parsing kaikki.org Georgian JSONL")
    print("=" * 60)

    stats = Counter()
    wf_id = 0

    with (
        open(input_path) as fin,
        open(wf_path, "w") as f_wf,
        open(forms_path, "w") as f_forms,
        open(deriv_path, "w") as f_deriv,
    ):
        for line in fin:
            stats["total_raw"] += 1
            entry = json.loads(line)
            parsed = parse_entry(entry)
            if parsed is None:
                stats["skipped"] += 1
                continue

            wf_id += 1
            stats["word_families"] += 1
            stats[f"pos_{parsed['part_of_speech']}"] += 1

            # Write word family
            wf_record = {
                "id": wf_id,
                "main_lemma": parsed["main_lemma"],
                "part_of_speech": parsed["part_of_speech"],
                "translations_en": parsed["translations_en"],
                "metadata": parsed["metadata"],
            }
            f_wf.write(json.dumps(wf_record, ensure_ascii=False) + "\n")

            # Write forms
            for form in parsed["forms"]:
                form["word_family_id"] = wf_id
                f_forms.write(json.dumps(form, ensure_ascii=False) + "\n")
                stats["forms"] += 1

            # Write derivatives
            for deriv in parsed["derivatives"]:
                deriv["word_family_id"] = wf_id
                f_deriv.write(json.dumps(deriv, ensure_ascii=False) + "\n")
                stats["derivatives"] += 1

    print()
    print("Results:")
    print(f"  Raw entries read:    {stats['total_raw']:,}")
    print(f"  Skipped:             {stats['skipped']:,}")
    print(f"  Word families:       {stats['word_families']:,}")
    print(f"  Forms extracted:     {stats['forms']:,}")
    print(f"  Derivatives:         {stats['derivatives']:,}")
    print()
    print("POS breakdown:")
    for key in sorted(stats):
        if key.startswith("pos_"):
            print(f"  {key[4:]}: {stats[key]:,}")
    print()
    print(f"Output: {os.path.abspath(OUTPUT_DIR)}")


if __name__ == "__main__":
    main()
