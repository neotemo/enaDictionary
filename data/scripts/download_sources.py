#!/usr/bin/env python3
"""Download all data sources for enaDictionary."""

import os
import tarfile
import requests
from tqdm import tqdm

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "raw")

SOURCES = {
    "kaikki-ka.jsonl": {
        "url": "https://kaikki.org/dictionary/Georgian/kaikki.org-dictionary-Georgian.jsonl",
        "description": "kaikki.org Georgian Wiktionary extract (JSONL, ~123 MB)",
    },
    "unimorph-kat.tsv": {
        "url": "https://raw.githubusercontent.com/unimorph/kat/master/kat",
        "description": "UniMorph Georgian morphological data (TSV, ~3 MB)",
    },
    "kat_newscrawl_2016_1M.tar.gz": {
        "url": "https://downloads.wortschatz-leipzig.de/corpora/kat_newscrawl_2016_1M.tar.gz",
        "description": "Leipzig Corpora Georgian newscrawl 2016 (tar.gz, ~50 MB)",
    },
}


def download_file(url: str, dest: str, description: str) -> None:
    """Download a file with progress bar."""
    if os.path.exists(dest):
        print(f"  [skip] {os.path.basename(dest)} already exists")
        return

    print(f"  Downloading: {description}")
    print(f"  URL: {url}")

    response = requests.get(url, stream=True, timeout=300)
    response.raise_for_status()

    total = int(response.headers.get("content-length", 0))
    with open(dest, "wb") as f, tqdm(total=total, unit="B", unit_scale=True) as bar:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
            bar.update(len(chunk))

    size_mb = os.path.getsize(dest) / (1024 * 1024)
    print(f"  Done: {size_mb:.1f} MB\n")


def extract_leipzig(tar_path: str) -> None:
    """Extract Leipzig tar.gz and locate the words file."""
    extract_dir = os.path.join(RAW_DIR, "leipzig")
    if os.path.exists(extract_dir):
        print(f"  [skip] Leipzig already extracted to {extract_dir}")
        return

    print("  Extracting Leipzig corpus...")
    os.makedirs(extract_dir, exist_ok=True)
    with tarfile.open(tar_path, "r:gz") as tar:
        tar.extractall(path=extract_dir)

    # Find the words file
    for root, _dirs, files in os.walk(extract_dir):
        for f in files:
            if f.endswith("-words.txt"):
                print(f"  Found frequency file: {os.path.join(root, f)}")
            elif f.endswith("-sentences.txt"):
                print(f"  Found sentences file: {os.path.join(root, f)}")
    print()


def main():
    os.makedirs(RAW_DIR, exist_ok=True)

    print("=" * 60)
    print("enaDictionary — Data Source Downloader")
    print("=" * 60)
    print()

    for filename, info in SOURCES.items():
        dest = os.path.join(RAW_DIR, filename)
        download_file(info["url"], dest, info["description"])

    # Extract Leipzig corpus
    tar_path = os.path.join(RAW_DIR, "kat_newscrawl_2016_1M.tar.gz")
    if os.path.exists(tar_path):
        extract_leipzig(tar_path)

    print("=" * 60)
    print("All downloads complete!")
    print(f"Files saved to: {os.path.abspath(RAW_DIR)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
