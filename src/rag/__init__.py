"""
src/rag — RAG pipeline over a local RDF knowledge graph.

Exports:
    load_graph, build_schema_summary
    generate_sparql, run_sparql, answer_with_sparql_rag, answer_no_rag
    pretty_print_result, run_evaluation
"""
from .rag_local_kb import load_graph, build_schema_summary, get_prefix_block
from .rag_pipeline import (
    ask_local_llm,
    generate_sparql,
    run_sparql,
    repair_sparql,
    rule_based_sparql,
    answer_with_sparql_rag,
    answer_no_rag,
    pretty_print_result,
    shorten_cell,
)
from .rag_eval import EVAL_QUESTIONS, run_evaluation

__all__ = [
    "load_graph",
    "build_schema_summary",
    "get_prefix_block",
    "ask_local_llm",
    "generate_sparql",
    "run_sparql",
    "repair_sparql",
    "rule_based_sparql",
    "answer_with_sparql_rag",
    "answer_no_rag",
    "pretty_print_result",
    "shorten_cell",
    "EVAL_QUESTIONS",
    "run_evaluation",
]
