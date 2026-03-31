"""
One-hop SPARQL expansion of the local KB using Wikidata.

Reads  : data/entity_mapping.csv   (aligned entities with keep=True)
Writes : kg_artifacts/expanded.nt  (Wikidata triples for aligned entities)

Usage:
    python -m src.kg.expand_kb
"""
import time
from pathlib import Path

import pandas as pd
import requests
from rdflib import Graph, URIRef, Literal

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
KG_DIR = BASE_DIR / "kg_artifacts"

MAPPING_FILE = DATA_DIR / "entity_mapping.csv"
EXPANDED_FILE = KG_DIR / "expanded.nt"

WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"
HEADERS = {"User-Agent": "KG-Project/1.0 (university project)", "Accept": "application/json"}
REQUEST_DELAY = 0.2
HOP_LIMIT = 200  # max triples per entity


def _keep_predicate(p_uri: str) -> bool:
    """Keep Wikidata direct properties, rdfs:label, and schema.org/description."""
    return (
        p_uri.startswith("http://www.wikidata.org/prop/direct/")
        or p_uri == "http://www.w3.org/2000/01/rdf-schema#label"
        or p_uri == "http://schema.org/description"
    )


def fetch_one_hop(wikidata_uri: str, limit: int = HOP_LIMIT) -> list[dict]:
    """
    Fetch one-hop triples for a single Wikidata entity.
    Returns the SPARQL bindings list.
    """
    query = f"""
    SELECT ?p ?o WHERE {{
      <{wikidata_uri}> ?p ?o .
      FILTER(
        STRSTARTS(STR(?p), "http://www.wikidata.org/prop/direct/") ||
        ?p = <http://www.w3.org/2000/01/rdf-schema#label> ||
        ?p = <http://schema.org/description>
      )
      FILTER(!isLiteral(?o) || LANG(?o) = "" || LANG(?o) = "en")
    }}
    LIMIT {limit}
    """
    r = requests.get(
        WIKIDATA_SPARQL_URL,
        params={"query": query, "format": "json"},
        headers=HEADERS,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["results"]["bindings"]


def expand_kb(
    mapping_path: Path = MAPPING_FILE,
    output_path: Path = EXPANDED_FILE,
) -> Graph:
    """
    For every accepted alignment, fetch one-hop Wikidata triples and
    build an RDF graph. Returns the expanded Graph.
    """
    df = pd.read_csv(mapping_path)
    df_expand = df[df["keep"] == True].dropna(subset=["wikidata_uri"])

    expanded_g = Graph()

    for i, row in df_expand.iterrows():
        wikidata_uri = row["wikidata_uri"]
        try:
            bindings = fetch_one_hop(wikidata_uri)
            for b in bindings:
                p_uri = b["p"]["value"]
                if not _keep_predicate(p_uri):
                    continue

                s = URIRef(wikidata_uri)
                p = URIRef(p_uri)
                o_data = b["o"]

                if o_data["type"] == "uri":
                    if o_data["value"].startswith("http://www.wikidata.org/entity/"):
                        expanded_g.add((s, p, URIRef(o_data["value"])))
                elif o_data["type"] in ("literal", "typed-literal"):
                    lang = o_data.get("xml:lang", "")
                    if lang in ("", "en"):
                        expanded_g.add((s, p, Literal(o_data["value"], lang=lang or None)))

            if (i + 1) % 10 == 0:
                print(f"  {i+1} entities expanded, {len(expanded_g)} triples so far")

        except Exception as e:
            print(f"  [WARN] {wikidata_uri}: {e}")

        time.sleep(REQUEST_DELAY)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    expanded_g.serialize(destination=str(output_path), format="nt")
    print(f"Expanded KB saved: {output_path}  ({len(expanded_g)} triples)")
    return expanded_g


if __name__ == "__main__":
    expand_kb()
