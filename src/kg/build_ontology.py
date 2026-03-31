"""
Build the OWL ontology for the bombe_atomic knowledge base.

Writes : kg_artifacts/ontology.ttl

Usage:
    python -m src.kg.build_ontology
"""
from pathlib import Path

import pandas as pd
from rdflib import Graph, Literal, RDF, RDFS, URIRef, Namespace, OWL

from src.kg.build_kb import relation_uri, clean_text, EX, SCHEMA

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
KG_DIR = BASE_DIR / "kg_artifacts"
RELATIONS_FILE = DATA_DIR / "entity_relations_v2.csv"
OUTPUT_FILE = KG_DIR / "ontology.ttl"

# Properties whose domain/range we specify manually
MANUAL_SPECS: dict[str, tuple[str, str]] = {
    "meet_with":    ("Person", "Person"),
    "research_at":  ("Person", "Organization"),
    "organize_at":  ("Person", "Organization"),
    "approve_on":   ("Person", "Date"),
    "sign_on":      ("Person", "Date"),
    "form_on":      ("Organization", "Date"),
    "create_in":    ("Organization", "Place"),
    "negotiate_in": ("Person", "Place"),
    "choose":       ("Person", "Organization"),
    "recommend":    ("Person", "Organization"),
    "award_in":     ("Person", "Date"),
    "draft_in":     ("Person", "Date"),
    "ask_in":       ("Person", "Date"),
}

# Only these relations are promoted to OWL ObjectProperties in the ontology
ALLOWED_RELATIONS = set(MANUAL_SPECS.keys())


def build_ontology(
    relations_path: Path = RELATIONS_FILE,
    output_path: Path = OUTPUT_FILE,
) -> Graph:
    """Build and serialise the OWL ontology. Returns the Graph."""
    df_relations = pd.read_csv(relations_path)

    onto = Graph()
    onto.bind("ex", EX)
    onto.bind("schema", SCHEMA)
    onto.bind("rdf", RDF)
    onto.bind("rdfs", RDFS)
    onto.bind("owl", OWL)

    # ── Classes ───────────────────────────────────────────────────────────────
    classes = ["Thing", "Person", "Organization", "Place", "Date"]
    for cls in classes:
        cls_uri = URIRef(SCHEMA + cls)
        onto.add((cls_uri, RDF.type, OWL.Class))
        onto.add((cls_uri, RDFS.label, Literal(cls)))

    onto.add((SCHEMA.Person,       RDFS.subClassOf, SCHEMA.Thing))
    onto.add((SCHEMA.Organization, RDFS.subClassOf, SCHEMA.Thing))
    onto.add((SCHEMA.Place,        RDFS.subClassOf, SCHEMA.Thing))
    onto.add((SCHEMA.Date,         RDFS.subClassOf, SCHEMA.Thing))

    # ── Datatype properties ──────────────────────────────────────────────────
    for prop, label in [
        ("foundAt", "foundAt"),
        ("supportedBySentence", "supportedBySentence"),
    ]:
        p_uri = URIRef(SCHEMA + prop)
        onto.add((p_uri, RDF.type, OWL.DatatypeProperty))
        onto.add((p_uri, RDFS.label, Literal(label)))
        onto.add((p_uri, RDFS.domain, SCHEMA.Thing))

    # ── Object properties ─────────────────────────────────────────────────────
    relations_in_data = set(df_relations["Relation"].dropna().astype(str))
    for rel in sorted(relations_in_data & ALLOWED_RELATIONS):
        p = relation_uri(rel)
        onto.add((p, RDF.type, OWL.ObjectProperty))
        onto.add((p, RDFS.label, Literal(clean_text(rel))))

        domain_name, range_name = MANUAL_SPECS.get(rel, ("Thing", "Thing"))
        onto.add((p, RDFS.domain, URIRef(SCHEMA + domain_name)))
        onto.add((p, RDFS.range,  URIRef(SCHEMA + range_name)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    onto.serialize(destination=str(output_path), format="turtle")
    print(f"Ontology saved: {output_path}  ({len(onto)} triples)")
    return onto


if __name__ == "__main__":
    build_ontology()
