
import json
import re
from functools import lru_cache
from pathlib import Path


TAXONOMY_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "taxonomy.json"
)

# Characters that must not be treated as token boundaries.
BOUNDARY_CHARS = r"A-Za-z0-9_+#."


@lru_cache(maxsize=1)
def load_taxonomy() -> dict:
    """Load the canonical skill taxonomy from JSON."""
    with TAXONOMY_PATH.open("r", encoding="utf-8") as file:
        taxonomy = json.load(file)

    if not isinstance(taxonomy, dict):
        raise ValueError("Taxonomy must be a JSON object.")

    return taxonomy


@lru_cache(maxsize=1)
def compile_skill_patterns():
    """Compile safe, case-insensitive regex patterns for all aliases."""
    patterns = []

    for canonical, aliases in load_taxonomy().items():
        if not isinstance(aliases, list):
            raise ValueError(
                f"Aliases for '{canonical}' must be a list."
            )

        # Include canonical name for direct canonical-name matching.
        all_aliases = set(aliases)
        all_aliases.add(canonical)

        for alias in all_aliases:
            if not isinstance(alias, str) or not alias.strip():
                continue

            pattern = (
                rf"(?<![{BOUNDARY_CHARS}])"
                rf"{re.escape(alias.strip())}"
                rf"(?![{BOUNDARY_CHARS}])"
            )

            patterns.append(
                (
                    canonical,
                    alias.strip(),
                    re.compile(pattern, re.IGNORECASE),
                )
            )

    return patterns


def extract_skills(text: str) -> dict:
    """
    Extract canonical skills and matched raw aliases from text.

    Returns:
        {
            "canonical_skills": [...],
            "matched_aliases": [...]
        }
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if not text.strip():
        return {
            "canonical_skills": [],
            "matched_aliases": [],
        }

    canonical_skills = set()
    matched_aliases = set()

    for canonical, alias, pattern in compile_skill_patterns():
        if pattern.search(text):
            canonical_skills.add(canonical)
            matched_aliases.add(alias)

    return {
        "canonical_skills": sorted(canonical_skills),
        "matched_aliases": sorted(
            matched_aliases,
            key=str.lower,
        ),
    }

