"""
Entity linking: align local KB entities to Wikidata using the search API.

Reads  : data/extracted_knowledge.csv
         kg_artifacts/initial_kb.ttl
Writes : data/entity_mapping.csv
         kg_artifacts/alignment.ttl

Usage:
    python -m src.kg.entity_linking
"""
import time
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
import requests
from rdflib import Graph, URIRef, Namespace, OWL

from src.ie.normalize_entities import clean_text, map_type

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
KG_DIR = BASE_DIR / "kg_artifacts"

ENTITIES_FILE = DATA_DIR / "extracted_knowledge.csv"
MAPPING_FILE = DATA_DIR / "entity_mapping.csv"
ALIGNMENT_FILE = KG_DIR / "alignment.ttl"
INITIAL_KB_FILE = KG_DIR / "initial_kb.ttl"

EX = Namespace("http://example.org/bombe_atomic/")
SCHEMA = Namespace("http://example.org/bombe_atomic/schema/")
WIKIDATA_SEARCH_URL = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "KG-Project/1.0 (university project)"}

CONFIDENCE_THRESHOLD = 0.75
TOP_N_ENTITIES = 200
REQUEST_DELAY = 0.3


def search_wikidata(name: str, entity_type: str) -> list[dict]:
    """Query the Wikidata wbsearchentities API for a given entity name."""
    params = {
        "action": "wbsearchentities",
        "search": name,
        "language": "en",
        "format": "json",
        "limit": 5,
    }
    try:
        r = requests.get(WIKIDATA_SEARCH_URL, params=params, headers=HEADERS, timeout=15)
        r.raise_for_status()
        return r.json().get("search", [])
    except Exception as e:
        print(f"  [WARN] Wikidata search failed for '{name}': {e}")
        return []


def compute_confidence(name: str, result: dict, expected_class: str) -> float:
    """
    Score a Wikidata candidate against the local entity name.
    Adds a small bonus when the Wikidata description mentions the expected class.
    """
    label = result.get("label", "")
    description = result.get("description", "").lower()
    similarity = SequenceMatcher(None, name.lower(), label.lower()).ratio()

    type_bonus = 0.05 if expected_class.lower() in description else 0.0
    return min(similarity + type_bonus, 1.0)


def link_entities(
    entities_path: Path = ENTITIES_FILE,
    mapping_path: Path = MAPPING_FILE,
    alignment_path: Path = ALIGNMENT_FILE,
    kb_path: Path = INITIAL_KB_FILE,
    top_n: int = TOP_N_ENTITIES,
    threshold: float = CONFIDENCE_THRESHOLD,
) -> pd.DataFrame:
    """
    Align the top-N most frequent non-DATE entities to Wikidata.
    Saves entity_mapping.csv and alignment.ttl. Returns the mapping DataFrame.
    """
    df = pd.read_csv(entities_path)

    # Select top-N most frequent non-DATE entities
    df_filtered = df[df["Type"] != "DATE"]
    top_entities = (
        df_filtered.groupby(["Entity", "Type"])
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
        .head(top_n)
    )

    g_local = Graph()
    g_local.parse(str(kb_path), format="turtle")

    alignment_g = Graph()
    alignment_g.bind("ex", EX)
    alignment_g.bind("owl", OWL)

    rows = []
    for _, row in top_entities.iterrows():
        name = clean_text(row["Entity"])
        ner_type = row["Type"]
        expected_class = map_type(ner_type)

        results = search_wikidata(name, expected_class)
        time.sleep(REQUEST_DELAY)

        best = None
        best_conf = 0.0
        for res in results:
            conf = compute_confidence(name, res, expected_class)
            if conf > best_conf:
                best_conf = conf
                best = res

        keep = best is not None and best_conf >= threshold
        wikidata_uri = best["concepturi"] if best else None
        wikidata_label = best.get("label", "") if best else ""
        wikidata_desc = best.get("description", "") if best else ""

        rows.append({
            "entity_name": name,
            "local_type": ner_type,
            "wikidata_uri": wikidata_uri,
            "wikidata_label": wikidata_label,
            "wikidata_description": wikidata_desc,
            "confidence": round(best_conf, 4),
            "keep": keep,
        })

        if keep:
            from src.ie.normalize_entities import make_uri_fragment
            local_uri = URIRef(EX + make_uri_fragment(name))
            alignment_g.add((local_uri, OWL.sameAs, URIRef(wikidata_uri)))

        print(f"  {'[OK]' if keep else '[--]'} {name} -> {wikidata_uri} (conf={best_conf:.3f})")

    df_mapping = pd.DataFrame(rows)
    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    df_mapping.to_csv(mapping_path, index=False, encoding="utf-8")
    print(f"\nMapping saved: {mapping_path}  ({keep_count(df_mapping)} accepted)")

    alignment_path.parent.mkdir(parents=True, exist_ok=True)
    alignment_g.serialize(destination=str(alignment_path), format="turtle")
    print(f"Alignment saved: {alignment_path}")

    return df_mapping


def keep_count(df: pd.DataFrame) -> int:
    return int(df["keep"].sum())


if __name__ == "__main__":
    link_entities()
