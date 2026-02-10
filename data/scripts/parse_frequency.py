#!/usr/bin/env python3
"""Parse Leipzig Corpora frequency list for Georgian."""

import json
import os
from collections import Counter

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "raw")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")

WORDS_FILE = os.path.join(
    RAW_DIR, "leipzig", "kat_newscrawl_2016_1M",
    "kat_newscrawl_2016_1M-words.txt"
)


def is_georgian(word: str) -> bool:
    """Check if word contains Georgian Mkhedruli characters."""
    return any("\u10D0" <= c <= "\u10FA" for c in word)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, "frequency.jsonl")

    print("=" * 60)
    print("Parsing Leipzig Corpora frequency list")
    print("=" * 60)

    stats = Counter()
    georgian_rank = 0

    with open(WORDS_FILE) as fin, open(output_path, "w") as fout:
        for line in fin:
            parts = line.strip().split("\t")
            if len(parts) < 3:
                continue
            stats["total"] += 1

            _original_rank, word, freq_str = parts[0], parts[1], parts[2]
            try:
                frequency = int(freq_str)
            except ValueError:
                stats["bad_freq"] += 1
                continue

            if not is_georgian(word):
                stats["non_georgian"] += 1
                continue

            # Skip single-character words and punctuation-only
            if len(word) < 2:
                stats["too_short"] += 1
                continue

            georgian_rank += 1
            stats["output"] += 1

            record = {
                "rank": georgian_rank,
                "word": word,
                "frequency": frequency,
            }
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")

    print()
    print("Results:")
    print(f"  Total lines read:    {stats['total']:,}")
    print(f"  Non-Georgian:        {stats['non_georgian']:,}")
    print(f"  Georgian words:      {stats['output']:,}")
    print()

    # Show top 20
    print("Top 20 Georgian words by frequency:")
    with open(output_path) as f:
        for i, line in enumerate(f):
            if i >= 20:
                break
            entry = json.loads(line)
            print(f"  #{entry['rank']:>5}  {entry['word']:<20}  freq={entry['frequency']:,}")

    print()
    print(f"Output: {os.path.abspath(output_path)}")


if __name__ == "__main__":
    main()
