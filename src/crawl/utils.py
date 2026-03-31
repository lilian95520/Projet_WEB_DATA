"""
Utility helpers for the crawl module.
"""
import re


def clean_text(text: str) -> str:
    """Collapse whitespace and strip surrounding spaces."""
    return " ".join(text.strip().split())


def is_useful_page(text: str, min_words: int = 500) -> bool:
    """Return True if the extracted text is long enough to be useful."""
    return text is not None and len(text.split()) >= min_words
