"""
Entity normalization utilities shared across the ie and kg modules.

- make_uri_fragment : canonical URI slug from a raw entity string
- clean_text        : whitespace normalizer
- is_valid_entity   : simple quality filter
"""
import re
from urllib.parse import quote

TYPE_MAP = {
    "PERSON": "Person",
    "ORG": "Organization",
    "GPE": "Place",
    "DATE": "Date",
}


def clean_text(text: str) -> str:
    """Collapse whitespace."""
    return " ".join(str(text).strip().split())


def make_uri_fragment(text: str) -> str:
    """
    Convert an entity string into a percent-encoded URI fragment.
    E.g. 'J. Robert Oppenheimer' -> 'J._Robert_Oppenheimer'
    """
    text = clean_text(text)
    text = text.replace('"', "").replace("'", "")
    text = re.sub(r"[^\w\s-]", "_", text)
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"_+", "_", text)
    return quote(text.strip("_"), safe="_")


def is_valid_entity(text: str) -> bool:
    """Reject empty strings, very short tokens, or non-alphanumeric garbage."""
    text = str(text).strip()
    if len(text) < 3:
        return False
    return bool(re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9\s\-\.\(\)&,']+", text))


def map_type(ner_label: str) -> str:
    """Convert a spaCy NER label to a local ontology class name."""
    return TYPE_MAP.get(str(ner_label).strip(), "Thing")
