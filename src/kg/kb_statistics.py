"""
Compute and save KB statistics for initial, expanded, and combined graphs.

Reads  : kg_artifacts/initial_kb.ttl
         kg_artifacts/expanded.nt
Writes : kg_artifacts/kb_statistics.json

Usage:
    python -m src.kg.kb_statistics
"""
import json
from pathlib import Path

from rdflib import Graph, URIRef

BASE_DIR = Path(__file__).resolve().parents[2]
KG_DIR = BASE_DIR / "kg_artifacts"

INITIAL_FILE = KG_DIR / "initial_kb.ttl"
EXPANDED_FILE = KG_DIR / "expanded.nt"
STATS_FILE = KG_DIR / "kb_statistics.json"


def _graph_stats(g: Graph) -> dict:
    entities = set()
    relations = set()
    for s, p, o in g:
        if isinstance(s, URIRef):
            entities.add(str(s))
        if isinstance(o, URIRef):
            entities.add(str(o))
        if isinstance(p, URIRef):
            relations.add(str(p))
    return {
        "triples": len(g),
        "entities": len(entities),
        "relations": len(relations),
    }


def compute_kb_statistics(
    initial_path: Path = INITIAL_FILE,
    expanded_path: Path = EXPANDED_FILE,
    output_path: Path = STATS_FILE,
) -> dict:
    """
    Load both KBs, compute triple/entity/relation counts for each version,
    save to JSON. Returns the stats dict.
    """
    initial_g = Graph()
    initial_g.parse(str(initial_path), format="turtle")

    expanded_g = Graph()
    expanded_g.parse(str(expanded_path), format="nt")

    combined_g = Graph()
    combined_g += initial_g
    combined_g += expanded_g

    stats = {
        "initial_kb": _graph_stats(initial_g),
        "expanded_kb_only": _graph_stats(expanded_g),
        "combined_kb": _graph_stats(combined_g),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    print(json.dumps(stats, indent=2))
    print(f"Stats saved: {output_path}")
    return stats


if __name__ == "__main__":
    compute_kb_statistics()
