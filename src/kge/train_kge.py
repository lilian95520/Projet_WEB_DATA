"""
Train TransE and ComplEx models using PyKEEN.

Expects  : train/valid/test TriplesFactory objects (from prepare_kge_data)
Returns  : dict of {model_name: PipelineResult}

Usage:
    python -m src.kge.train_kge
"""
from pathlib import Path

from pykeen.pipeline import pipeline
from pykeen.triples import TriplesFactory

from .prepare_kge_data import prepare_kge_data

EMBEDDING_DIM = 200
NUM_EPOCHS = 100
BATCH_SIZE = 256
LR = 1e-3
RANDOM_SEED = 42

MODELS = ["TransE", "ComplEx"]


def train_model(
    model_name: str,
    train_tf: TriplesFactory,
    valid_tf: TriplesFactory,
    test_tf: TriplesFactory,
):
    """Train a single PyKEEN model and return the PipelineResult."""
    print(f"\n[Training {model_name}]")
    result = pipeline(
        model=model_name,
        training=train_tf,
        validation=valid_tf,
        testing=test_tf,
        optimizer="Adam",
        optimizer_kwargs={"lr": LR},
        training_kwargs={"num_epochs": NUM_EPOCHS, "batch_size": BATCH_SIZE},
        model_kwargs={"embedding_dim": EMBEDDING_DIM},
        random_seed=RANDOM_SEED,
    )
    return result


def train_all(
    train_tf: TriplesFactory = None,
    valid_tf: TriplesFactory = None,
    test_tf: TriplesFactory = None,
    models: list[str] = MODELS,
) -> dict:
    """
    Train all listed models. If no TriplesFactory objects are supplied,
    prepare_kge_data() is called automatically.
    Returns a dict {model_name: PipelineResult}.
    """
    if train_tf is None:
        train_tf, valid_tf, test_tf = prepare_kge_data()

    results = {}
    for name in models:
        results[name] = train_model(name, train_tf, valid_tf, test_tf)

    return results


if __name__ == "__main__":
    train_all()
