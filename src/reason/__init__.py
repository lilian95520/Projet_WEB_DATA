"""
src/reason — SWRL / OWL-RL reasoning over the knowledge graph.

Exports:
    load_ontology, apply_swrl_rules
"""
from .swrl_reasoning import load_ontology, apply_swrl_rules

__all__ = ["load_ontology", "apply_swrl_rules"]
