"""
RDF graph loading and schema introspection for the RAG pipeline.

Main entry-points:
    load_graph(path)          -> rdflib.Graph
    build_schema_summary(g)   -> str
"""
from pathlib import Path
from typing import List, Tuple

from rdflib import Graph

BASE_DIR = Path(__file__).resolve().parents[2]
KG_DIR = BASE_DIR / "kg_artifacts"
GRAPH_FILE = KG_DIR / "initial_kb.ttl"

LOCAL_SCHEMA_PREFIX = "http://example.org/bombe_atomic/schema/"
MAX_PREDICATES = 50
MAX_CLASSES = 20
SAMPLE_TRIPLES = 15


# ---------------------------------------------------------------------------
# Graph loader
# ---------------------------------------------------------------------------

def load_graph(path: Path = GRAPH_FILE) -> Graph:
    """Parse a Turtle (.ttl) or N-Triples (.nt) file and return a Graph."""
    g = Graph()
    fmt = "turtle" if str(path).endswith(".ttl") else "nt"
    g.parse(str(path), format=fmt)
    print(f"[+] Loaded {len(g)} triples from {path}")
    return g


# ---------------------------------------------------------------------------
# Schema introspection helpers
# ---------------------------------------------------------------------------

def get_prefix_block(g: Graph) -> str:
    defaults = {
        "rdf":     "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
        "rdfs":    "http://www.w3.org/2000/01/rdf-schema#",
        "xsd":     "http://www.w3.org/2001/XMLSchema#",
        "owl":     "http://www.w3.org/2002/07/owl#",
        "schema1": LOCAL_SCHEMA_PREFIX,
    }
    ns_map = {p: str(ns) for p, ns in g.namespace_manager.namespaces()}
    for k, v in defaults.items():
        ns_map.setdefault(k, v)
    lines = [f"PREFIX {p}: <{ns}>" for p, ns in ns_map.items()]
    return "\n".join(sorted(lines))


def list_distinct_predicates(g: Graph, limit: int = MAX_PREDICATES) -> List[str]:
    q = f"SELECT DISTINCT ?p WHERE {{ ?s ?p ?o . }} LIMIT {limit}"
    return [str(row.p) for row in g.query(q)]


def list_distinct_classes(g: Graph, limit: int = MAX_CLASSES) -> List[str]:
    q = f"SELECT DISTINCT ?cls WHERE {{ ?s a ?cls . }} LIMIT {limit}"
    return [str(row.cls) for row in g.query(q)]


def sample_triples(g: Graph, limit: int = SAMPLE_TRIPLES) -> List[Tuple[str, str, str]]:
    q = f"SELECT ?s ?p ?o WHERE {{ ?s ?p ?o . }} LIMIT {limit}"
    return [(str(r.s), str(r.p), str(r.o)) for r in g.query(q)]


def build_schema_summary(g: Graph) -> str:
    """Build a concise schema description for use in LLM prompts."""
    prefixes    = get_prefix_block(g)
    preds       = list_distinct_predicates(g)
    clss        = list_distinct_classes(g)
    samples     = sample_triples(g)

    pred_lines   = "\n".join(f"- {p}" for p in preds)
    cls_lines    = "\n".join(f"- {c}" for c in clss) if clss else "- (no explicit classes found)"
    sample_lines = "\n".join(f"- {s} {p} {o}" for s, p, o in samples)

    return f"""\
{prefixes}

# Classes
{cls_lines}

# Predicates
{pred_lines}

# Sample triples
{sample_lines}

# Important notes
- This is a LOCAL RDF graph about the atomic bomb / Manhattan Project.
- Use ONLY prefixes and properties visible above.
- NEVER use external namespaces such as wd:, wdt:, wikidata.org, dbpedia.org.
- Typical local classes: schema1:Person, schema1:Organization, schema1:Place, schema1:Date.
- Typical local properties: schema1:meet_with, schema1:approve_on, schema1:organize_at, schema1:research_at.
""".strip()
