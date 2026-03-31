"""
Named Entity Recognition over the crawled corpus.

Reads  : data/crawler_output.jsonl
Writes : data/extracted_knowledge.csv  (Entity, Type, Source_URL)

Usage:
    python -m src.ie.extract_entities
"""
import json
from pathlib import Path

import pandas as pd
import spacy

ALLOWED_LABELS = {"PERSON", "ORG", "GPE", "DATE"}

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CRAWL_FILE = DATA_DIR / "crawler_output.jsonl"
OUTPUT_FILE = DATA_DIR / "extracted_knowledge.csv"


def extract_entities(
    crawl_path: Path = CRAWL_FILE,
    output_path: Path = OUTPUT_FILE,
    model: str = "en_core_web_sm",
) -> pd.DataFrame:
    """
    Run spaCy NER on every crawled document and save entity mentions to CSV.
    Returns the resulting DataFrame.
    """
    nlp = spacy.load(model)
    records = []

    with open(crawl_path, "r", encoding="utf-8") as f:
        for line in f:
            data = json.loads(line)
            doc = nlp(data["text"])
            for ent in doc.ents:
                if ent.label_ in ALLOWED_LABELS:
                    records.append({
                        "Entity": ent.text,
                        "Type": ent.label_,
                        "Source_URL": data["url"],
                    })

    df = pd.DataFrame(records)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"{len(df)} entity mentions saved to {output_path}")
    return df


if __name__ == "__main__":
    extract_entities()
