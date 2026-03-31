# Knowledge Graph Construction and Reasoning over the Manhattan Project

> University project — Web Mining & Semantics  
> March 2026

End-to-end pipeline from raw Wikipedia text to a queryable RDF knowledge graph with KGE embeddings and a local RAG system.

---

## Project Overview

| Stage | Module | Notebook | Output |
|-------|--------|----------|--------|
| 1 — Web crawling & NER | `src/crawl/`, `src/ie/` | `notebook/1_data.ipynb` | `data/crawler_output.jsonl`, `data/extracted_knowledge.csv`, `data/entity_relations_v2.csv` |
| 2 — KB construction | `src/kg/` | `notebook/2_kb_construction.ipynb` | `kg_artifacts/initial_kb.ttl`, `kg_artifacts/ontology.ttl` |
| 3 — Entity linking & expansion | `src/kg/` | `notebook/3_Kb_entity_linking.ipynb` | `kg_artifacts/alignment.ttl`, `kg_artifacts/expanded.nt` |
| 4 — KGE (TransE / ComplEx) | `src/kge/` | `notebook/4_KGE.ipynb` | `data/kge/`, `data/kge/kge_results.csv` |
| 5 — RAG over RDF | `src/rag/` | `notebook/5_RAG.ipynb` | Live Q&A via Ollama + SPARQL |

---

## Repository Structure

```
.
├── notebook/                        # Jupyter notebooks (run in order 1 → 5)
│   ├── 1_data.ipynb                 # Crawling, NER, relation extraction
│   ├── 2_kb_construction.ipynb      # RDF KB + OWL ontology
│   ├── 3_Kb_entity_linking.ipynb    # Wikidata alignment + graph expansion
│   ├── 4_KGE.ipynb                  # TransE and ComplEx training & evaluation
│   └── 5_RAG.ipynb                  # RAG pipeline (rule-based + LLM SPARQL)
│
├── src/                             # Modular Python source (mirrors notebook pipeline)
│   ├── crawl/
│   │   ├── __init__.py
│   │   ├── crawl_and_clean.py       # SEED_URLS, crawl_url(), crawl_all()
│   │   └── utils.py                 # clean_text(), is_useful_page()
│   │
│   ├── ie/                          # Information extraction
│   │   ├── __init__.py
│   │   ├── extract_entities.py      # spaCy NER → extracted_knowledge.csv
│   │   ├── extract_relations.py     # Dependency-based relations → entity_relations_v2.csv
│   │   └── normalize_entities.py    # Shared URI / type helpers (TYPE_MAP, make_uri_fragment…)
│   │
│   ├── kg/                          # Knowledge graph construction
│   │   ├── __init__.py
│   │   ├── build_kb.py              # RDF KB builder → initial_kb.ttl
│   │   ├── build_ontology.py        # OWL ontology → ontology.ttl
│   │   ├── entity_linking.py        # Wikidata alignment → entity_mapping.csv + alignment.ttl
│   │   ├── predicate_alignment.py   # Predicate mapping skeleton (CANDIDATE_MAPPINGS)
│   │   ├── expand_kb.py             # One-hop Wikidata expansion → expanded.nt
│   │   └── kb_statistics.py         # Triple / entity counts → kb_statistics.json
│   │
│   ├── kge/                         # Knowledge graph embeddings
│   │   ├── __init__.py
│   │   ├── prepare_kge_data.py      # PyKEEN TriplesFactory, 80/10/10 split
│   │   ├── train_kge.py             # TransE + ComplEx training (dim=200, epochs=100)
│   │   ├── evaluate_kge.py          # Metrics extraction → kge_results.csv
│   │   └── kge_analysis.py          # t-SNE / nearest-neighbour stubs (TODO)
│   │
│   ├── rag/                         # Retrieval-Augmented Generation
│   │   ├── __init__.py
│   │   ├── rag_local_kb.py          # load_graph(), build_schema_summary(), prefix helpers
│   │   ├── rag_pipeline.py          # generate_sparql(), run_sparql(), repair_sparql(),
│   │   │                            #   rule_based_sparql(), answer_with_sparql_rag(),
│   │   │                            #   answer_no_rag(), pretty_print_result()
│   │   └── rag_eval.py              # EVAL_QUESTIONS, run_evaluation() → rag_comparison.csv
│   │
│   └── reason/                      # OWL-RL / SWRL reasoning
│       ├── __init__.py
│       └── swrl_reasoning.py        # load_ontology(), apply_swrl_rules(), define_symmetry_rule()
│
├── data/
│   ├── crawler_output.jsonl         # Raw crawled pages (10 Wikipedia articles)
│   ├── extracted_knowledge.csv      # NER entity mentions (15 829 rows)
│   ├── entity_relations_v2.csv      # Extracted relation triples (431 rows)
│   ├── entity_mapping.csv           # Wikidata alignment results
│   ├── rag_comparison.csv           # Baseline vs RAG evaluation output
│   └── kge/
│       ├── all_triples.tsv          # Full KGE dataset (12 697 triples)
│       ├── train.txt                # Train split (12 144 triples)
│       ├── valid.txt                # Validation split (286 triples)
│       ├── test.txt                 # Test split (267 triples)
│       └── kge_results.csv          # TransE / ComplEx metrics
│
├── kg_artifacts/
│   ├── initial_kb.ttl               # Local RDF KB (21 221 triples)
│   ├── ontology.ttl                 # OWL ontology (classes + properties)
│   ├── alignment.ttl                # owl:sameAs alignment to Wikidata (159 links)
│   ├── expanded.nt                  # KB + Wikidata one-hop expansion (33 098 triples)
│   └── kb_statistics.json           # Triple / entity counts per KB version
│
├── final_report.pdf                 # Full academic report
├── requirements.txt                 # Pinned Python dependencies
└── README.md                        # This file
```

---

## Quick Start

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd Projet_WEB_DATA
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Install and start Ollama (for RAG only)

```bash
# Install from https://ollama.com/download
ollama serve          # keep running in a separate terminal
ollama pull llama3.2:1b
```

### 3a. Run via Jupyter notebooks (interactive)

Open Jupyter Lab or VS Code and execute **in order**:

```
notebook/1_data.ipynb
notebook/2_kb_construction.ipynb
notebook/3_Kb_entity_linking.ipynb
notebook/4_KGE.ipynb
notebook/5_RAG.ipynb
```

> Each notebook reads artifacts produced by the previous one. Do not skip steps unless the files already exist.

### 3b. Run via the modular `src/` pipeline (scripted)

All modules can be run from the project root with `python -m`:

```bash
# 1 — Crawl Wikipedia and extract text
python -m src.crawl.crawl_and_clean

# 2 — Extract entities and relations
python -m src.ie.extract_entities
python -m src.ie.extract_relations

# 3 — Build the RDF knowledge base and ontology
python -m src.kg.build_kb
python -m src.kg.build_ontology

# 4 — Link entities to Wikidata and expand the graph
python -m src.kg.entity_linking
python -m src.kg.expand_kb
python -m src.kg.kb_statistics

# 5 — Train and evaluate KGE models
python -m src.kge.evaluate_kge     # calls prepare + train internally

# 6 — Run RAG evaluation
python -m src.rag.rag_eval

# 7 — OWL-RL reasoning (requires: pip install owlrl)
python -m src.reason.swrl_reasoning
```

---

## Key Results

| Metric | Value |
|--------|-------|
| Wikipedia articles crawled | 10 |
| NER entity mentions | 15 829 |
| Relation triples extracted | 431 |
| Initial KB triples | 21 221 |
| Combined KB triples (after expansion) | 33 098 |
| Wikidata alignments accepted | 159 / 200 |
| KGE — TransE MRR | 0.130 |
| KGE — TransE Hits@10 | 0.298 |
| KGE — ComplEx MRR | 0.004 |

---

## Environment

- Python 3.14
- spaCy `en_core_web_sm`
- rdflib 7.x
- PyKEEN 1.x
- Ollama local server with `llama3.2:1b`

See `requirements.txt` for the full pinned dependency list.

---

## Domain

The Manhattan Project and atomic bomb history (10 Wikipedia seed articles):
`Manhattan_Project`, `J._Robert_Oppenheimer`, `Trinity_(nuclear_test)`,
`Atomic_bombings_of_Hiroshima_and_Nagasaki`, `Little_Boy`, `Fat_Man`,
`Leslie_Groves`, `Los_Alamos_National_Laboratory`,
`History_of_nuclear_weapons`, `Nuclear_weapon_design`

---

## Notes

- Notebook 5 requires `ollama serve` to be running before execution.
- The Wikidata SPARQL expansion (notebook 3) makes live HTTP requests to `query.wikidata.org`; a stable internet connection is required.
- `kg_artifacts/` and `data/` are committed so the pipeline can be inspected without re-running all steps from scratch.
