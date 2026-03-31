"""
Crawl Wikipedia seed URLs, extract clean text with trafilatura,
and save the results as a JSON-Lines file.

Usage:
    python -m src.crawl.crawl_and_clean
    # or
    python src/crawl/crawl_and_clean.py
"""
import json
from pathlib import Path

import trafilatura

from .utils import is_useful_page

# ── Seed URLs ─────────────────────────────────────────────────────────────────
SEED_URLS = [
    "https://en.wikipedia.org/wiki/Manhattan_Project",
    "https://en.wikipedia.org/wiki/Atomic_bombings_of_Hiroshima_and_Nagasaki",
    "https://en.wikipedia.org/wiki/J._Robert_Oppenheimer",
    "https://en.wikipedia.org/wiki/Trinity_(nuclear_test)",
    "https://en.wikipedia.org/wiki/History_of_nuclear_weapons",
    "https://en.wikipedia.org/wiki/Little_Boy",
    "https://en.wikipedia.org/wiki/Fat_Man",
    "https://en.wikipedia.org/wiki/Los_Alamos_National_Laboratory",
    "https://en.wikipedia.org/wiki/Leslie_Groves",
    "https://en.wikipedia.org/wiki/Nuclear_weapon_design",
]

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / "crawler_output.jsonl"


def crawl_url(url: str, min_words: int = 500) -> dict | None:
    """
    Fetch and extract clean text from a single URL.
    Returns a dict {url, text} or None if extraction failed / too short.
    """
    downloaded = trafilatura.fetch_url(url)
    content = trafilatura.extract(downloaded)
    if content and is_useful_page(content, min_words):
        return {"url": url, "text": content}
    return None


def crawl_all(
    urls: list[str] = SEED_URLS,
    output_path: Path = OUTPUT_FILE,
    min_words: int = 500,
) -> list[dict]:
    """
    Crawl all seed URLs, save results to a JSONL file, and return the list.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    results = []

    for url in urls:
        entry = crawl_url(url, min_words)
        if entry:
            results.append(entry)
            print(f"[OK]   {url}")
        else:
            print(f"[SKIP] {url}")

    with open(output_path, "w", encoding="utf-8") as f:
        for entry in results:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(f"\n{len(results)}/{len(urls)} pages saved to {output_path}")
    return results


if __name__ == "__main__":
    crawl_all()
