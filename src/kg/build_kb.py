"""
Build the initial RDF knowledge base from extracted entities and relations.

Reads  : data/extracted_knowledge.csv
         data/entity_relations_v2.csv
Writes : kg_artifacts/initial_kb.ttl

Usage:
    python -m src.kg.build_kb
"""
import re
from pathlib import Path

import pandas as pd
from rdflib import Graph, Literal, RDF, RDFS, URIRef, Namespace, OWL
from rdflib.namespace import XSD

from src.ie.normalize_entities import clean_text, make_uri_fragment, is_valid_entity, map_type

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
KG_DIR = BASE_DIR / "kg_artifacts"

ENTITIES_FILE = DATA_DIR / "extracted_knowledge.csv"
RELATIONS_FILE = DATA_DIR / "entity_relations_v2.csv"
OUTPUT_FILE = KG_DIR / "initial_kb.ttl"

EX = Namespace("http://example.org/bombe_atomic/")
SCHEMA = Namespace("http://example.org/bombe_atomic/schema/")


def entity_uri(name: str) -> URIRef:
    return URIRef(EX + make_uri_fragment(name))


def relation_uri(rel_name: str) -> URIRef:
    rel = clean_text(rel_name)
    rel = re.sub(r"[^\w\s-]", "_", rel)
    rel = re.sub(r"\s+", "_", rel)
    rel = re.sub(r"_+", "_", rel).strip("_") or "relatedTo"
    return URIRef(SCHEMA + rel)


def _init_graph() -> Graph:
    g = Graph()
    g.bind("ex", EX)
    g.bind("schema", SCHEMA)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("owl", OWL)
    return g


def build_kb(
    entities_path: Path = ENTITIES_FILE,
    relations_path: Path = RELATIONS_FILE,
    output_path: Path = OUTPUT_FILE,
) -> Graph:
    """
    Construct the RDF KB from entity and relation CSVs.
    Returns the populated Graph.
    """
    df_entities = pd.read_csv(entities_path)
    df_relations = pd.read_csv(relations_path)

    g = _init_graph()

    # Declare local schema classes
    for cls in ["Person", "Organization", "Place", "Date", "Thing"]:
        cls_uri = URIRef(SCHEMA + cls)
        g.add((cls_uri, RDF.type, RDFS.Class))
        g.add((cls_uri, RDFS.label, Literal(cls)))

    # Declare relation properties
    for rel in set(df_relations["Relation"].dropna().astype(str)):
        p = relation_uri(rel)
        g.add((p, RDF.type, RDF.Property))
        g.add((p, RDFS.label, Literal(clean_text(rel))))

    # ── Entity triples ────────────────────────────────────────────────────────
    for _, row in df_entities.iterrows():
        name = clean_text(row["Entity"])
        if not name or not is_valid_entity(name):
            continue
        s = entity_uri(name)
        g.add((s, RDF.type, URIRef(SCHEMA + map_type(row["Type"]))))
        g.add((s, RDFS.label, Literal(name)))
        g.add((s, SCHEMA.foundAt, Literal(clean_text(row["Source_URL"]), datatype=XSD.anyURI)))

    # ── Relation triples ──────────────────────────────────────────────────────
    for _, row in df_relations.iterrows():
        e1 = clean_text(row["Entity_1"])
        e2 = clean_text(row["Entity_2"])
        rel = clean_text(row["Relation"])
        source_url = clean_text(row["Source_URL"])
        sentence = clean_text(row["Sentence"])

        if not e1 or not e2 or not rel:
            continue

        s = entity_uri(e1)
        p = relation_uri(rel)
        o = entity_uri(e2)

        # Ensure both endpoints have type + label + provenance
        g.add((s, RDF.type, URIRef(SCHEMA + map_type(row["Type_1"]))))
        g.add((s, RDFS.label, Literal(e1)))
        g.add((s, SCHEMA.foundAt, Literal(source_url, datatype=XSD.anyURI)))

        g.add((o, RDF.type, URIRef(SCHEMA + map_type(row["Type_2"]))))
        g.add((o, RDFS.label, Literal(e2)))
        g.add((o, SCHEMA.foundAt, Literal(source_url, datatype=XSD.anyURI)))

        # Main relation + sentence provenance
        g.add((s, p, o))
        g.add((s, SCHEMA.supportedBySentence, Literal(sentence)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=str(output_path), format="turtle")
    print(f"KB saved: {output_path}  ({len(g)} triples)")
    return g


if __name__ == "__main__":
    build_kb()
