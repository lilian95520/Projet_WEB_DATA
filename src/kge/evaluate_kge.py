"""
Evaluate KGE models and save metrics to CSV.

Writes : data/kge/kge_results.csv

Usage:
    python -m src.kge.evaluate_kge
"""
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
KGE_DIR = BASE_DIR / "data" / "kge"
RESULTS_FILE = KGE_DIR / "kge_results.csv"


def extract_metrics(flat_dict: dict, model_name: str) -> dict:
    """Pull the four standard KGE ranking metrics from a PyKEEN flat dict."""
    return {
        "model":   model_name,
        "MRR":     flat_dict.get("both.realistic.inverse_harmonic_mean_rank", float("nan")),
        "Hits@1":  flat_dict.get("both.realistic.hits_at_1",  float("nan")),
        "Hits@3":  flat_dict.get("both.realistic.hits_at_3",  float("nan")),
        "Hits@10": flat_dict.get("both.realistic.hits_at_10", float("nan")),
    }


def evaluate_models(
    pipeline_results: dict,
    output_path: Path = RESULTS_FILE,
) -> pd.DataFrame:
    """
    Collect metrics from a dict of {model_name: PipelineResult},
    display them, and save to CSV.
    Returns the metrics DataFrame.
    """
    rows = [
        extract_metrics(res.metric_results.to_flat_dict(), name)
        for name, res in pipeline_results.items()
    ]
    df = pd.DataFrame(rows)

    print("\n=== KGE Evaluation Results ===")
    print(df.to_string(index=False))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"\nResults saved: {output_path}")

    best = df.sort_values("MRR", ascending=False).iloc[0]
    print(f"Best model by MRR: {best['model']}  (MRR={best['MRR']:.4f})")
    return df


if __name__ == "__main__":
    from .train_kge import train_all
    results = train_all()
    evaluate_models(results)
