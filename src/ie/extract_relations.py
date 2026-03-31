"""
Dependency-based relation extraction over the crawled corpus.

Reads  : data/crawler_output.jsonl
Writes : data/entity_relations_v2.csv

Usage:
    python -m src.ie.extract_relations
"""
import json
import re
from pathlib import Path

import pandas as pd
import spacy

ALLOWED_LABELS = {"PERSON", "ORG", "GPE", "DATE"}

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CRAWL_FILE = DATA_DIR / "crawler_output.jsonl"
OUTPUT_FILE = DATA_DIR / "entity_relations_v2.csv"


# ── Helpers ───────────────────────────────────────────────────────────────────

def clean_text(text: str) -> str:
    return " ".join(str(text).strip().split())


def is_bad_sentence(text: str) -> bool:
    """Reject very short sentences, table rows, or multi-line fragments."""
    text = text.strip()
    return len(text) < 25 or "|" in text or text.count("\n") > 1


def get_entity_for_token(token, ents):
    """Return the NER span that contains this token, or None."""
    for ent in ents:
        if ent.start <= token.i < ent.end:
            return ent
    return None


def expand_prep_relation(verb) -> str:
    """Append any preposition child to the verb lemma (e.g. work_at)."""
    for child in verb.children:
        if child.dep_ == "prep":
            return f"{verb.lemma_}_{child.lemma_}"
    return verb.lemma_


def extract_relation_from_sentence(sent) -> list[dict]:
    """
    Extract (subject, relation, object) triples from a spaCy Span.
    Both endpoints must be named entities of an allowed type.
    """
    sent_ents = [e for e in sent.ents if e.label_ in ALLOWED_LABELS]
    triples = []

    if len(sent_ents) < 2:
        return triples

    for token in sent:
        # ── Verb-based: subj → verb → obj ──────────────────────────────────
        if token.pos_ in {"VERB", "AUX"}:
            subj = None
            objs = []
            for child in token.children:
                if child.dep_ in {"nsubj", "nsubjpass"}:
                    subj = child
                elif child.dep_ in {"dobj", "attr", "oprd"}:
                    objs.append(child)
                elif child.dep_ == "prep":
                    for gc in child.children:
                        if gc.dep_ == "pobj":
                            objs.append(gc)
                elif child.dep_ == "agent":
                    for gc in child.children:
                        if gc.dep_ == "pobj":
                            objs.append(gc)

            if subj and objs:
                subj_ent = get_entity_for_token(subj, sent_ents)
                for obj in objs:
                    obj_ent = get_entity_for_token(obj, sent_ents)
                    if (
                        subj_ent and obj_ent
                        and subj_ent.text.lower() != obj_ent.text.lower()
                    ):
                        triples.append({
                            "Entity_1": clean_text(subj_ent.text),
                            "Type_1": subj_ent.label_,
                            "Relation": expand_prep_relation(token),
                            "Entity_2": clean_text(obj_ent.text),
                            "Type_2": obj_ent.label_,
                        })

        # ── Possessive "of" noun relations ──────────────────────────────────
        if token.pos_ == "NOUN":
            prep_of = poss = None
            for child in token.children:
                if child.dep_ == "prep" and child.lemma_ == "of":
                    prep_of = child
                elif child.dep_ == "poss":
                    poss = child
            if prep_of and poss:
                poss_ent = get_entity_for_token(poss, sent_ents)
                for gc in prep_of.children:
                    if gc.dep_ == "pobj":
                        obj_ent = get_entity_for_token(gc, sent_ents)
                        if (
                            poss_ent and obj_ent
                            and poss_ent.text.lower() != obj_ent.text.lower()
                        ):
                            triples.append({
                                "Entity_1": clean_text(poss_ent.text),
                                "Type_1": poss_ent.label_,
                                "Relation": f"has_{token.lemma_}_of",
                                "Entity_2": clean_text(obj_ent.text),
                                "Type_2": obj_ent.label_,
                            })

    return triples


# ── Main ──────────────────────────────────────────────────────────────────────

def extract_relations(
    crawl_path: Path = CRAWL_FILE,
    output_path: Path = OUTPUT_FILE,
    model: str = "en_core_web_sm",
) -> pd.DataFrame:
    """
    Run relation extraction on every crawled document and save to CSV.
    DATE-DATE pairs are discarded as semantically useless.
    """
    nlp = spacy.load(model)
    relations = []

    with open(crawl_path, "r", encoding="utf-8") as f:
        for line in f:
            data = json.loads(line)
            doc = nlp(data["text"])
            for sent in doc.sents:
                sent_text = clean_text(sent.text)
                if is_bad_sentence(sent_text):
                    continue
                for triple in extract_relation_from_sentence(sent):
                    triple["Sentence"] = sent_text
                    triple["Source_URL"] = data["url"]
                    relations.append(triple)

    df = pd.DataFrame(relations).drop_duplicates()
    # Remove meaningless date-to-date pairs
    df = df[~((df["Type_1"] == "DATE") & (df["Type_2"] == "DATE"))]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"{len(df)} relations saved to {output_path}")
    return df


if __name__ == "__main__":
    extract_relations()
