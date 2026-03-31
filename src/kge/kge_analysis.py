"""
KGE embedding analysis: t-SNE visualisation and nearest-neighbour inspection.

TODO: These functions are stubs. Implement after training models.

Usage:
    python -m src.kge.kge_analysis
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------
# Embedding loaders
# ---------------------------------------------------------------------------

def load_embeddings(pipeline_result):
    """
    Extract the entity-embedding matrix from a PyKEEN PipelineResult.

    Returns
    -------
    entity_to_idx : dict  {label: int}
    embeddings    : numpy.ndarray  shape (n_entities, dim)
    """
    # TODO: use pipeline_result.model.entity_representations[0]().detach().numpy()
    raise NotImplementedError("load_embeddings not yet implemented")


# ---------------------------------------------------------------------------
# Visualisation
# ---------------------------------------------------------------------------

def plot_tsne(embeddings, labels, *, perplexity: int = 30, n_iter: int = 1000):
    """
    Reduce embeddings with t-SNE and display a scatter plot.

    Parameters
    ----------
    embeddings : numpy.ndarray  (n, dim)
    labels     : list[str]
    """
    # TODO: from sklearn.manifold import TSNE
    # TODO: import matplotlib.pyplot as plt
    raise NotImplementedError("plot_tsne not yet implemented")


# ---------------------------------------------------------------------------
# Nearest neighbours
# ---------------------------------------------------------------------------

def nearest_neighbors(entity_name: str, entity_to_idx: dict, embeddings, k: int = 5):
    """
    Return the k nearest entities (cosine similarity) to *entity_name*.

    Returns list of (entity_label, similarity) tuples.
    """
    # TODO: from sklearn.metrics.pairwise import cosine_similarity
    raise NotImplementedError("nearest_neighbors not yet implemented")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Example skeleton — fill in after training
    # from .train_kge import train_all
    # results = train_all()
    # best_result = results["TransE"]  # or whichever scored highest
    # entity_to_idx, embeddings = load_embeddings(best_result)
    # plot_tsne(embeddings, list(entity_to_idx.keys()))
    # print(nearest_neighbors("Robert_Oppenheimer", entity_to_idx, embeddings))
    print("kge_analysis: nothing to run yet — implement the stubs above first.")
