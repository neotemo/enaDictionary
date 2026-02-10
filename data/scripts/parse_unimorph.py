#!/usr/bin/env python3
"""Parse UniMorph Georgian (kat) TSV into structured form data."""

import json
import os
from collections import Counter

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "raw")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")

# UniMorph person tags → our format
PERSON_MAP = {
    "ARGNO1S": "1sg",
    "ARGNO2S": "2sg",
    "ARGNO3S": "3sg",
    "ARGNO1P": "1pl",
    "ARGNO2P": "2pl",
    "ARGNO3P": "3pl",
}

# UniMorph tense/aspect/mood → screeve
# Georgian screeves are mapped from combinations of TAM features
SCREEVE_RULES = [
    # (required_tags, screeve_name)
    ({"PRS"}, "present"),
    ({"IPFV"}, "imperfect"),       # IND;IPFV = imperfect
    ({"FUT"}, "future"),
    ({"PST", "PFV"}, "aorist"),    # IND;PST;PFV = aorist
    ({"PRF"}, "perfect"),          # IND;PRF = perfect
    ({"PST", "PRF"}, "pluperfect"),  # IND;PST;PRF = pluperfect
    ({"OPT"}, "optative"),         # OPT = subjunctive/optative
]

# UniMorph case tags → our format
CASE_MAP = {
    "NOM": "nominative",
    "ERG": "ergative",
    "DAT": "dative",
    "GEN": "genitive",
    "INS": "instrumental",
    "VOC": "vocative",
    "LGSPEC1": "adverbial",
}


def parse_verb_tags(tag_parts: list[str]) -> dict | None:
    """Parse UniMorph verb tags into our grammar structure."""
    tag_set = set(tag_parts)

    # Find person (nominative argument = subject)
    person = None
    for tag in tag_parts:
        if tag in PERSON_MAP:
            person = PERSON_MAP[tag]
            break

    if not person:
        return None  # Can't determine person

    # Find screeve
    screeve = None
    # Check most specific rules first (PST;PRF before PRF alone)
    for required, screeve_name in sorted(SCREEVE_RULES, key=lambda x: -len(x[0])):
        if required <= tag_set:
            screeve = screeve_name
            break

    if not screeve:
        return None

    grammar = {"person": person, "screeve": screeve}

    # Check for object agreement (ARGAC = accusative argument)
    for tag in tag_parts:
        if tag.startswith("ARGAC"):
            grammar["object"] = PERSON_MAP.get(tag.replace("ARGAC", "ARGNO"))

    return grammar


def parse_noun_tags(tag_parts: list[str]) -> dict | None:
    """Parse UniMorph noun/adj tags into our grammar structure."""
    grammar = {}

    for tag in tag_parts:
        if tag in CASE_MAP:
            grammar["case"] = CASE_MAP[tag]
        elif tag == "SG":
            grammar["number"] = "singular"
        elif tag == "PL":
            grammar["number"] = "plural"
        elif tag == "LGSPEC2":
            grammar["archaic"] = True

    if "case" not in grammar:
        return None

    return grammar


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    input_path = os.path.join(RAW_DIR, "unimorph-kat.tsv")
    output_path = os.path.join(OUTPUT_DIR, "unimorph_forms.jsonl")

    print("=" * 60)
    print("Parsing UniMorph Georgian TSV")
    print("=" * 60)

    stats = Counter()
    lemmas = set()

    with open(input_path) as fin, open(output_path, "w") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) != 3:
                stats["bad_lines"] += 1
                continue

            lemma, form, tags_str = parts
            stats["total"] += 1
            lemmas.add(lemma)

            tag_parts = tags_str.split(";")
            pos = tag_parts[0]  # V, N, or ADJ
            remaining_tags = tag_parts[1:]

            if pos == "V":
                # Skip masdar (verbal noun) forms
                if "V.MSDR" in tag_parts:
                    stats["skipped_masdar"] += 1
                    continue
                grammar = parse_verb_tags(remaining_tags)
                if grammar is None:
                    stats["skipped_no_parse"] += 1
                    continue
                our_pos = "verb"
            elif pos in ("N", "ADJ"):
                grammar = parse_noun_tags(remaining_tags)
                if grammar is None:
                    stats["skipped_no_parse"] += 1
                    continue
                our_pos = "noun" if pos == "N" else "adj"
            else:
                stats["skipped_unknown_pos"] += 1
                continue

            record = {
                "lemma": lemma,
                "surface_form": form,
                "part_of_speech": our_pos,
                "grammar_tags": grammar,
                "source": "unimorph",
                "raw_tags": tags_str,
            }
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")
            stats["output"] += 1
            stats[f"pos_{our_pos}"] += 1

    print()
    print("Results:")
    print(f"  Total lines read:      {stats['total']:,}")
    print(f"  Unique lemmas:         {len(lemmas):,}")
    print(f"  Forms output:          {stats['output']:,}")
    print(f"  Skipped (masdar):      {stats.get('skipped_masdar', 0):,}")
    print(f"  Skipped (no parse):    {stats.get('skipped_no_parse', 0):,}")
    print()
    print("POS breakdown:")
    for key in sorted(stats):
        if key.startswith("pos_"):
            print(f"  {key[4:]}: {stats[key]:,}")
    print()
    print(f"Output: {os.path.abspath(output_path)}")


if __name__ == "__main__":
    main()
