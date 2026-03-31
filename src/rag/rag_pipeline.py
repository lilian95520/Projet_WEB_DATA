"""
Core RAG pipeline: LLM interaction, SPARQL generation, execution, and repair.

Main entry-points:
    answer_with_sparql_rag(g, schema_summary, question) -> dict
    answer_no_rag(question)                             -> str
    pretty_print_result(result)                         -> None
"""
import re
from typing import List, Tuple

import requests
from rdflib import Graph

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:1b"

MAX_REPAIR_ATTEMPTS = 1

LOCAL_SCHEMA_PREFIX = "http://example.org/bombe_atomic/schema/"
FORBIDDEN_NAMESPACES = ["wd:", "wdt:", "wikidata.org", "dbpedia.org"]

CODE_BLOCK_RE = re.compile(r"```(?:sparql)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)

# ---------------------------------------------------------------------------
# LLM communication
# ---------------------------------------------------------------------------

def ask_local_llm(prompt: str, model: str = MODEL) -> str:
    """Send a prompt to the local Ollama chat endpoint and return the response text."""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
    except requests.ConnectionError as e:
        raise RuntimeError(
            "Cannot connect to Ollama. Run `ollama serve` "
            "and ensure the model is installed (`ollama pull <model>`)."
        ) from e
    return response.json().get("message", {}).get("content", "")


# ---------------------------------------------------------------------------
# SPARQL prompt construction
# ---------------------------------------------------------------------------

SPARQL_INSTRUCTIONS = """
You are a SPARQL generator for a LOCAL RDF graph.

STRICT RULES:
- Use ONLY prefixes and IRIs explicitly visible in the SCHEMA SUMMARY.
- NEVER use wd:, wdt:, wikidata.org, dbpedia.org, or any external namespace.
- Query the LOCAL graph only.
- Do NOT invent predicates or classes.
- Return ONLY one SPARQL query inside a ```sparql code block.
- No explanation outside the code block.
""".strip()

SPARQL_EXAMPLES = """\
Question: Who is Oppenheimer?
```sparql
PREFIX schema1: <http://example.org/bombe_atomic/schema/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?entity ?label ?type WHERE {
  ?entity rdfs:label ?label .
  OPTIONAL { ?entity rdf:type ?type . }
  FILTER(LCASE(STR(?label)) = "j. robert oppenheimer")
} LIMIT 10
```

Question: Which persons are in the graph?
```sparql
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX schema1: <http://example.org/bombe_atomic/schema/>
SELECT ?person WHERE { ?person rdf:type schema1:Person . } LIMIT 20
```

Question: Who met with whom?
```sparql
PREFIX schema1: <http://example.org/bombe_atomic/schema/>
SELECT ?p1 ?p2 WHERE { ?p1 schema1:meet_with ?p2 . } LIMIT 20
```\
"""


def make_sparql_prompt(schema_summary: str, question: str) -> str:
    return f"""{SPARQL_INSTRUCTIONS}

SCHEMA SUMMARY:
{schema_summary}

EXAMPLES:
{SPARQL_EXAMPLES}

QUESTION:
{question}

Return only the SPARQL query in a code block.
""".strip()


REPAIR_INSTRUCTIONS = """\
The previous SPARQL query failed to execute on a LOCAL RDF graph.

STRICT RULES:
- Use ONLY prefixes present in the schema summary.
- NEVER use wd:, wdt:, wikidata.org, dbpedia.org or any external namespace.
- Keep the query simple and valid SPARQL 1.1 SELECT.
- Return ONLY one corrected SPARQL query in a ```sparql code block.\
"""


# ---------------------------------------------------------------------------
# SPARQL helpers
# ---------------------------------------------------------------------------

def extract_sparql_from_text(text: str) -> str:
    text = text.strip()
    m = CODE_BLOCK_RE.search(text)
    if m:
        return m.group(1).strip()
    return text.replace("```sparql", "").replace("```", "").strip()


def query_uses_forbidden_namespace(query: str) -> bool:
    q = query.lower()
    return any(token.lower() in q for token in FORBIDDEN_NAMESPACES)


def generate_sparql(question: str, schema_summary: str, model: str = MODEL) -> str:
    raw = ask_local_llm(make_sparql_prompt(schema_summary, question), model=model)
    query = extract_sparql_from_text(raw)
    if query_uses_forbidden_namespace(query):
        raise ValueError("Generated query uses external namespaces instead of the local schema.")
    return query


def run_sparql(g: Graph, query: str) -> Tuple[List[str], List[Tuple[str, ...]]]:
    res = g.query(query)
    vars_ = [str(v) for v in res.vars] if res.vars else []
    rows = [tuple(str(cell) for cell in row) for row in res]
    return vars_, rows


def repair_sparql(
    schema_summary: str,
    question: str,
    bad_query: str,
    error_msg: str,
    model: str = MODEL,
) -> str:
    prompt = f"""{REPAIR_INSTRUCTIONS}

SCHEMA SUMMARY:
{schema_summary}

ORIGINAL QUESTION:
{question}

BAD SPARQL:
{bad_query}

ERROR MESSAGE:
{error_msg}

Return only the corrected SPARQL query in a code block.
"""
    raw = ask_local_llm(prompt, model=model)
    repaired = extract_sparql_from_text(raw)
    if query_uses_forbidden_namespace(repaired):
        raise ValueError("Repaired query still uses external namespaces.")
    return repaired


def rule_based_sparql(question: str) -> str:
    """
    Return a hard-coded SPARQL query for common, predictable questions.
    Raises ValueError if no rule matches.
    """
    q = question.lower().strip()

    if "which persons" in q:
        return (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>\n"
            "PREFIX schema1: <http://example.org/bombe_atomic/schema/>\n"
            "SELECT ?person WHERE { ?person rdf:type schema1:Person . } LIMIT 20"
        )
    if "which organizations" in q:
        return (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>\n"
            "PREFIX schema1: <http://example.org/bombe_atomic/schema/>\n"
            "SELECT ?organization WHERE { ?organization rdf:type schema1:Organization . } LIMIT 20"
        )
    if "which places" in q:
        return (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>\n"
            "PREFIX schema1: <http://example.org/bombe_atomic/schema/>\n"
            "SELECT ?place WHERE { ?place rdf:type schema1:Place . } LIMIT 20"
        )
    if "who met with whom" in q:
        return (
            "PREFIX schema1: <http://example.org/bombe_atomic/schema/>\n"
            "SELECT ?p1 ?p2 WHERE { ?p1 schema1:meet_with ?p2 . } LIMIT 20"
        )
    if "who approved" in q:
        return (
            "PREFIX schema1: <http://example.org/bombe_atomic/schema/>\n"
            "SELECT ?person ?date WHERE { ?person schema1:approve_on ?date . } LIMIT 20"
        )
    if "who is" in q:
        name = q.split("who is")[-1].strip()
        return (
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>\n"
            "PREFIX schema1: <http://example.org/bombe_atomic/schema/>\n"
            f'SELECT ?entity ?label ?type WHERE {{\n'
            f'  ?entity rdfs:label ?label .\n'
            f'  OPTIONAL {{ ?entity rdf:type ?type . }}\n'
            f'  FILTER(LCASE(STR(?label)) = "{name}")\n'
            "} LIMIT 10"
        )

    raise ValueError("No rule-based mapping for this question.")


# ---------------------------------------------------------------------------
# Main RAG entry-point
# ---------------------------------------------------------------------------

def answer_with_sparql_rag(
    g: Graph,
    schema_summary: str,
    question: str,
    model: str = MODEL,
) -> dict:
    """
    Main RAG pipeline.
    Priority: rule_based -> LLM-generated -> LLM-repaired -> failed fallback.
    """
    # 1. Deterministic rule-based query
    try:
        guided = rule_based_sparql(question)
        vars_, rows = run_sparql(g, guided)
        return {"mode": "rule_based", "query": guided, "vars": vars_,
                "rows": rows, "repaired": False, "error": None}
    except Exception:
        pass

    # 2. LLM-generated query
    sparql = ""
    first_error = ""
    try:
        sparql = generate_sparql(question, schema_summary, model=model)
        vars_, rows = run_sparql(g, sparql)
        return {"mode": "llm", "query": sparql, "vars": vars_,
                "rows": rows, "repaired": False, "error": None}
    except Exception as e:
        first_error = str(e)

    # 3. Self-repair
    for _ in range(MAX_REPAIR_ATTEMPTS):
        try:
            repaired = repair_sparql(schema_summary, question, sparql, first_error, model=model)
            vars_, rows = run_sparql(g, repaired)
            return {"mode": "llm_repaired", "query": repaired, "vars": vars_,
                    "rows": rows, "repaired": True, "error": None}
        except Exception as e2:
            first_error = str(e2)

    # 4. All strategies failed
    return {"mode": "failed", "query": sparql, "vars": [],
            "rows": [], "repaired": True, "error": first_error}


def answer_no_rag(question: str, model: str = MODEL) -> str:
    """Baseline: use only the LLM's parametric knowledge (no graph lookup)."""
    prompt = (
        "Provide a detailed and accurate answer to the following question "
        "about the Manhattan Project or atomic bomb history:\n\n" + question
    )
    return ask_local_llm(prompt, model=model)


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def shorten_cell(text: str) -> str:
    """Shorten a URI to its local name fragment, or truncate long literals."""
    if "example.org" in text or "wikidata.org/entity/" in text:
        fragment = text.split("#")[-1] if "#" in text else text.split("/")[-1]
        return fragment[:80]
    return text[:80]


def pretty_print_result(result: dict, max_rows: int = 10) -> None:
    """Print mode, query, and tabular results from answer_with_sparql_rag()."""
    if result.get("error"):
        print("\n[Execution Error]")
        print(result["error"])
    print("\n[Mode]")
    print(result["mode"])
    print("\n[SPARQL Query Used]")
    print(result["query"])
    print("\n[Repaired?]")
    print(result["repaired"])
    rows  = result.get("rows", [])
    vars_ = result.get("vars", [])
    if not rows:
        print("\n[No rows returned]")
        return
    print(f"\n[Results] ({len(rows)} rows)")
    print(" | ".join(vars_))
    for row in rows[:max_rows]:
        print(" | ".join(shorten_cell(cell) for cell in row))
