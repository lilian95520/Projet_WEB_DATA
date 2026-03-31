"""
Predicate alignment between local schema properties and Wikidata properties.

TODO: This module is a skeleton. Full implementation requires:
  1. Mapping each local relation (e.g. schema1:meet_with) to a candidate
     Wikidata property (e.g. wdt:P1344 "participant in").
  2. Computing similarity between property labels and deciding on skos:exactMatch
     or skos:closeMatch.
  3. Serialising the mappings to kg_artifacts/predicate_alignment.ttl.

Usage (once implemented):
    python -m src.kg.predicate_alignment
"""
from pathlib import Path

from rdflib import Graph, URIRef, Namespace
from rdflib.namespace import SKOS

BASE_DIR = Path(__file__).resolve().parents[2]
KG_DIR = BASE_DIR / "kg_artifacts"
OUTPUT_FILE = KG_DIR / "predicate_alignment.ttl"

SCHEMA = Namespace("http://example.org/bombe_atomic/schema/")
WDT = Namespace("http://www.wikidata.org/prop/direct/")

# Manually curated candidate mappings:  local_property -> (wdt_property, match_type)
# match_type is either skos:exactMatch or skos:closeMatch
CANDIDATE_MAPPINGS: dict[str, tuple[str, str]] = {
    # TODO: populate with validated mappings
    # "meet_with":   ("P1344", "closeMatch"),
    # "research_at": ("P108",  "closeMatch"),
    # "organize_at": ("P108",  "closeMatch"),
    # "approve_on":  ("P585",  "closeMatch"),
}


def build_predicate_alignment(output_path: Path = OUTPUT_FILE) -> Graph:
    """
    Build a Graph of skos:exactMatch / skos:closeMatch triples
    between local properties and Wikidata direct properties.
    Returns the Graph.
    """
    g = Graph()
    g.bind("schema", SCHEMA)
    g.bind("wdt", WDT)
    g.bind("skos", SKOS)

    for local_rel, (wdt_id, match_type) in CANDIDATE_MAPPINGS.items():
        local_uri = URIRef(SCHEMA + local_rel)
        wdt_uri = URIRef(WDT + wdt_id)
        match_predicate = SKOS.exactMatch if match_type == "exactMatch" else SKOS.closeMatch
        g.add((local_uri, match_predicate, wdt_uri))

    if len(g) == 0:
        print("[WARN] No predicate mappings defined yet — file will be empty.")
        print("       Edit CANDIDATE_MAPPINGS in src/kg/predicate_alignment.py")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=str(output_path), format="turtle")
    print(f"Predicate alignment saved: {output_path}  ({len(g)} triples)")
    return g


if __name__ == "__main__":
    build_predicate_alignment()
