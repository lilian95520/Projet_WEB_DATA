"""
Prepare KGE data: filter triples and split into train/valid/test.

Reads  : kg_artifacts/initial_kb.ttl
         kg_artifacts/expanded.nt
Writes : data/kge/all_triples.tsv
         data/kge/train.txt
         data/kge/valid.txt
         data/kge/test.txt

Returns the three TriplesFactory objects for downstream training.

Usage:
    python -m src.kge.prepare_kge_data
"""
from collections import Counter
from pathlib import Path

import pandas as pd
from rdflib import Graph, URIRef
from pykeen.triples import TriplesFactory

BASE_DIR = Path(__file__).resolve().parents[2]
KG_DIR = BASE_DIR / "kg_artifacts"
KGE_DIR = BASE_DIR / "data" / "kge"

INITIAL_FILE = KG_DIR / "initial_kb.ttl"
EXPANDED_FILE = KG_DIR / "expanded.nt"
ALL_TRIPLES_FILE = KGE_DIR / "all_triples.tsv"
TRAIN_FILE = KGE_DIR / "train.txt"
VALID_FILE = KGE_DIR / "valid.txt"
TEST_FILE = KGE_DIR / "test.txt"

MIN_REL_FREQ = 5  # drop predicates appearing fewer than this many times
SPLIT_RATIOS = [0.8, 0.1, 0.1]
RANDOM_SEED = 42


def _load_combined_graph() -> Graph:
    initial_g = Graph()
    initial_g.parse(str(INITIAL_FILE), format="turtle")
    expanded_g = Graph()
    expanded_g.parse(str(EXPANDED_FILE), format="nt")
    combined = Graph()
    combined += initial_g
    combined += expanded_g
    print(f"Combined graph: {len(combined)} triples")
    return combined


def prepare_kge_data(
    all_triples_path: Path = ALL_TRIPLES_FILE,
    train_path: Path = TRAIN_FILE,
    valid_path: Path = VALID_FILE,
    test_path: Path = TEST_FILE,
    min_rel_freq: int = MIN_REL_FREQ,
) -> tuple[TriplesFactory, TriplesFactory, TriplesFactory]:
    """
    Filter URI-only triples, apply minimum relation frequency,
    split and save. Returns (train_tf, valid_tf, test_tf).
    """
    g = _load_combined_graph()

    # Count predicate occurrences across URI-only triples
    pred_counts = Counter(
        str(p) for s, p, o in g
        if isinstance(s, URIRef) and isinstance(p, URIRef) and isinstance(o, URIRef)
    )
    allowed = {p for p, c in pred_counts.items() if c >= min_rel_freq}

    kge_triples = [
        (str(s), str(p), str(o))
        for s, p, o in g
        if isinstance(s, URIRef) and isinstance(p, URIRef) and isinstance(o, URIRef)
        and str(p) in allowed
    ]

    df = pd.DataFrame(kge_triples, columns=["head", "relation", "tail"]).drop_duplicates()
    print(f"KGE triples: {len(df)}  |  relations: {df['relation'].nunique()}")

    KGE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(all_triples_path, sep="\t", header=False, index=False)
    print(f"Saved: {all_triples_path}")

    # Build PyKEEN factory and split
    tf = TriplesFactory.from_labeled_triples(df.astype(str).values)
    train_tf, test_tf, valid_tf = tf.split(
        ratios=SPLIT_RATIOS, random_state=RANDOM_SEED, method="cleanup"
    )

    pd.DataFrame(train_tf.triples, columns=["head", "relation", "tail"]).to_csv(
        train_path, sep="\t", header=False, index=False
    )
    pd.DataFrame(valid_tf.triples, columns=["head", "relation", "tail"]).to_csv(
        valid_path, sep="\t", header=False, index=False
    )
    pd.DataFrame(test_tf.triples, columns=["head", "relation", "tail"]).to_csv(
        test_path, sep="\t", header=False, index=False
    )

    print(f"Train: {train_tf.num_triples}  Valid: {valid_tf.num_triples}  Test: {test_tf.num_triples}")
    return train_tf, valid_tf, test_tf


if __name__ == "__main__":
    prepare_kge_data()
