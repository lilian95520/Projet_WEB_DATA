"""
SWRL / OWL-RL reasoning over the Manhattan Project knowledge graph.

TODO: owlrl must be installed (`pip install owlrl`) and the ontology must
      contain valid OWL axioms for inference to produce new triples.

Usage:
    python -m src.reason.swrl_reasoning
"""
from pathlib import Path

from rdflib import Graph

BASE_DIR = Path(__file__).resolve().parents[2]
KG_DIR   = BASE_DIR / "kg_artifacts"

ONTOLOGY_FILE = KG_DIR / "ontology.ttl"
KB_FILE       = KG_DIR / "initial_kb.ttl"
OUTPUT_FILE   = KG_DIR / "reasoned_kb.ttl"


# ---------------------------------------------------------------------------
# Graph loading
# ---------------------------------------------------------------------------

def load_ontology(kb_path: Path = KB_FILE, ontology_path: Path = ONTOLOGY_FILE) -> Graph:
    """
    Load the KB and the schema ontology into a single merged rdflib Graph.
    """
    g = Graph()
    g.parse(str(kb_path),       format="turtle")
    g.parse(str(ontology_path), format="turtle")
    print(f"[+] Merged graph: {len(g)} triples")
    return g


# ---------------------------------------------------------------------------
# Reasoning
# ---------------------------------------------------------------------------

def apply_swrl_rules(g: Graph, output_path: Path = OUTPUT_FILE) -> Graph:
    """
    Apply OWL-RL inference rules to *g* using the owlrl library.

    TODO: Install owlrl (`pip install owlrl`) before using this function.
          The ontology at kg_artifacts/ontology.ttl must contain OWL axioms
          (e.g. owl:inverseOf, owl:TransitiveProperty, rdfs:domain / range)
          for inference to produce new triples.

    Returns the expanded Graph.
    """
    try:
        import owlrl
    except ImportError as exc:
        raise ImportError(
            "owlrl is not installed. Run: pip install owlrl"
        ) from exc

    before = len(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    after = len(g)
    print(f"[+] Reasoning complete — inferred {after - before} new triples (total: {after})")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(str(output_path), format="turtle")
    print(f"[+] Reasoned KB saved: {output_path}")
    return g


# ---------------------------------------------------------------------------
# Custom symmetry rule (SWRL-style, applied manually)
# ---------------------------------------------------------------------------

def define_symmetry_rule(g: Graph, predicate_uri: str) -> int:
    """
    Make *predicate_uri* symmetric: for every (s, p, o) add (o, p, s).

    TODO: replace with proper SWRL/owlrl owl:SymmetricProperty declaration
          in the ontology if owlrl is available.

    Returns the number of new triples added.
    """
    from rdflib import URIRef
    pred = URIRef(predicate_uri)
    new_triples = [
        (o, pred, s)
        for s, p, o in g
        if p == pred and isinstance(o, URIRef)
    ]
    added = 0
    for triple in new_triples:
        if triple not in g:
            g.add(triple)
            added += 1
    print(f"[+] Symmetry rule for <{predicate_uri}>: {added} new triples")
    return added


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    g = load_ontology()
    g = apply_swrl_rules(g)
