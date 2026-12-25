
"""Explainable hybrid resume-to-job ranking."""

import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "ranking.yaml"


def _load_config(config_path=None):
    """Load JSON or YAML configuration."""
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    content = path.read_text(encoding="utf-8-sig")

    if path.suffix.lower() == ".json":
        return json.loads(content)

    # Minimal YAML parser for this project's simple nested numeric config.
    config = {}
    current_section = None

    for line in content.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue

        if not line.startswith("-") and line.endswith(":"):
            current_section = line[:-1].strip()
            config[current_section] = {}
            continue

        if ":" not in line or current_section is None:
            raise ValueError(f"Invalid configuration line: {line}")

        key, value = line.split(":", 1)
        config[current_section][key.strip()] = float(value.strip())

    return config


def _validate_coverage(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise TypeError(f"{name} must be numeric")
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0.0 and 1.0")
    return float(value)


def _experience_alignment(candidate_years, required_years):
    """Return alignment from 0.0 to 1.0."""
    if candidate_years < 0 or required_years < 0:
        raise ValueError("Experience years cannot be negative")

    if required_years == 0:
        return 1.0

    return min(candidate_years / required_years, 1.0)


def _text_similarity(resume_text, job_text):
    """Calculate TF-IDF cosine similarity in the range 0.0–1.0."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0

    vectorizer = TfidfVectorizer(sublinear_tf=True)
    matrix = vectorizer.fit_transform([resume_text, job_text])

    return float(cosine_similarity(matrix[0:1], matrix[1:2])[0, 0])


def _normalize_skills(skills):
    """Normalize skills into unique lowercase sets."""
    return {str(skill).strip().lower() for skill in skills if str(skill).strip()}


def hybrid_match(
    candidate,
    job,
    config_path=None,
    *,
    config=None,
):
    """
    Rank one candidate against one job.

    candidate keys:
        skills, resume_text, experience_years

    job keys:
        mandatory_skills, preferred_skills,
        description, required_experience_years
    """
    if config is None:
        config = _load_config(config_path)
    weights = config["weights"]
    guardrails = config["guardrails"]
    maximum = config["scoring"]["maximum_score"]

    expected_weights = {
        "mandatory_skill_coverage",
        "preferred_skill_coverage",
        "text_similarity_cosine",
        "experience_alignment",
    }

    if set(weights) != expected_weights:
        raise ValueError("Configuration must define exactly four scoring weights")

    if any(not 0 <= weight <= 1 for weight in weights.values()):
        raise ValueError("Weights must be between 0 and 1")

    if abs(sum(weights.values()) - 1.0) > 1e-9:
        raise ValueError("Scoring weights must sum to 1.0")

    candidate_skills = _normalize_skills(candidate.get("skills", []))
    mandatory = _normalize_skills(job.get("mandatory_skills", []))
    preferred = _normalize_skills(job.get("preferred_skills", []))

    matched_required = sorted(candidate_skills & mandatory)
    missing_required = sorted(mandatory - candidate_skills)
    matched_preferred = sorted(candidate_skills & preferred)

    mandatory_coverage = (
        len(matched_required) / len(mandatory) if mandatory else 1.0
    )
    preferred_coverage = (
        len(matched_preferred) / len(preferred) if preferred else 1.0
    )

    mandatory_coverage = _validate_coverage(
        mandatory_coverage, "mandatory coverage"
    )
    preferred_coverage = _validate_coverage(
        preferred_coverage, "preferred coverage"
    )

    resume_text = str(candidate.get("resume_text", ""))
    job_text = str(job.get("description", ""))

    similarity = _text_similarity(resume_text, job_text)

    candidate_years = float(candidate.get("experience_years", 0))
    required_years = float(job.get("required_experience_years", 0))
    experience = _experience_alignment(candidate_years, required_years)

    components = {
        "mandatory_skill_coverage": mandatory_coverage * 100,
        "preferred_skill_coverage": preferred_coverage * 100,
        "text_similarity_cosine": similarity * 100,
        "experience_alignment": experience * 100,
    }

    raw_score = sum(
        (components[name] / 100) * weights[name] * maximum
        for name in weights
    )

    final_score = min(raw_score, maximum)

    threshold = guardrails["mandatory_coverage_threshold"]
    cap = guardrails["maximum_score_below_threshold"]

    if mandatory_coverage < threshold:
        final_score = min(final_score, cap)

    return {
        "score": round(final_score, 4),
        "matched_required_skills": matched_required,
        "missing_required_skills": missing_required,
        "matched_preferred_skills": matched_preferred,
        "component_breakdown": {
            name: round(value, 4)
            for name, value in components.items()
        },
    }


# Alias for callers that prefer the more descriptive name.
rank_candidate = hybrid_match
