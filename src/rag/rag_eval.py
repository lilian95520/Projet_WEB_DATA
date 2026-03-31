"""
RAG evaluation: run a fixed question set against both Baseline and SPARQL-RAG,
then save the comparison to CSV.

Writes: data/rag_comparison.csv

Usage:
    python -m src.rag.rag_eval
"""
from pathlib import Path

import pandas as pd

from .rag_local_kb import load_graph, build_schema_summary, GRAPH_FILE
from .rag_pipeline import answer_no_rag, answer_with_sparql_rag, MODEL

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_FILE = BASE_DIR / "data" / "rag_comparison.csv"

EVAL_QUESTIONS = [
    "Which persons are in the graph?",
    "Which organizations are in the graph?",
    "Which places are in the graph?",
    "Who met with whom?",
    "Who met Oppenheimer?",
]


def run_evaluation(
    graph_file: Path = GRAPH_FILE,
    questions: list = EVAL_QUESTIONS,
    model: str = MODEL,
    output_path: Path = OUTPUT_FILE,
) -> pd.DataFrame:
    """
    For each question, run answer_no_rag and answer_with_sparql_rag,
    collect results into a DataFrame, display it, and save to CSV.
    """
    g = load_graph(graph_file)
    schema_summary = build_schema_summary(g)

    rows = []
    for q in questions:
        print(f"\nProcessing: {q}")

        # Baseline (LLM only, no graph)
        try:
            baseline_answer = answer_no_rag(q, model=model)
        except Exception as e:
            baseline_answer = f"ERROR: {e}"

        # SPARQL-RAG
        try:
            rag_result   = answer_with_sparql_rag(g, schema_summary, q, model=model)
            rag_error    = rag_result.get("error")
            rag_mode     = rag_result.get("mode")
            rag_query    = rag_result.get("query")
            rag_repaired = rag_result.get("repaired")
            rag_num_rows = len(rag_result.get("rows", []))
            rag_preview  = str(rag_result.get("rows", [])[:3])
        except Exception as e:
            rag_error    = str(e)
            rag_mode     = "failed"
            rag_query    = ""
            rag_repaired = False
            rag_num_rows = 0
            rag_preview  = "[]"

        rows.append({
            "question":        q,
            "baseline_answer": baseline_answer[:300],
            "rag_mode":        rag_mode,
            "rag_repaired":    rag_repaired,
            "rag_num_rows":    rag_num_rows,
            "rag_preview":     rag_preview,
            "rag_query":       rag_query,
            "rag_error":       rag_error,
        })

    df = pd.DataFrame(rows)

    print("\n=== RAG Evaluation Results ===")
    for _, row in df.iterrows():
        print(f"\nQ: {row['question']}")
        print(f"  mode={row['rag_mode']}  rows={row['rag_num_rows']}  repaired={row['rag_repaired']}")
        print(f"  preview: {row['rag_preview']}")
        print(f"  error: {row['rag_error']}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"\nResults saved: {output_path}")
    return df


if __name__ == "__main__":
    run_evaluation()
