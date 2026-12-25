import pytest

from src.matcher.ranking.hybrid_matcher import hybrid_match


@pytest.fixture
def candidate():
    return {
        "skills": ["python", "sql", "flask", "pytest"],
        "resume_text": (
            "Python developer with SQL experience. "
            "Built REST APIs using Flask and Pytest."
        ),
        "experience_years": 2,
    }


@pytest.fixture
def job():
    return {
        "mandatory_skills": ["python", "fastapi", "sql"],
        "preferred_skills": ["pytest", "docker"],
        "description": (
            "Junior Python FastAPI backend developer. "
            "Requires SQL, Pytest and REST API experience."
        ),
        "required_experience_years": 2,
    }


def test_mandatory_skill_cap(candidate, job):
    candidate["skills"] = ["python"]

    result = hybrid_match(candidate, job)

    assert result["component_breakdown"]["mandatory_skill_coverage"] < 50.0
    assert result["score"] <= 55.0


def test_score_is_between_zero_and_100(candidate, job):
    result = hybrid_match(candidate, job)
    assert 0.0 <= result["score"] <= 100.0


def test_all_components_are_between_zero_and_100(candidate, job):
    result = hybrid_match(candidate, job)

    for value in result["component_breakdown"].values():
        assert 0.0 <= value <= 100.0


def test_matched_and_missing_required_skills(candidate, job):
    result = hybrid_match(candidate, job)

    assert result["matched_required_skills"] == ["python", "sql"]
    assert result["missing_required_skills"] == ["fastapi"]


def test_preferred_skills(candidate, job):
    result = hybrid_match(candidate, job)
    assert result["matched_preferred_skills"] == ["pytest"]


def test_deterministic_scoring(candidate, job):
    first = hybrid_match(candidate, job)
    second = hybrid_match(candidate, job)
    assert first == second


def test_full_mandatory_coverage_has_no_cap(candidate, job):
    candidate["skills"] = ["python", "fastapi", "sql", "pytest"]

    result = hybrid_match(candidate, job)

    assert result["component_breakdown"]["mandatory_skill_coverage"] == 100.0
    assert result["score"] > 55.0


def test_empty_resume_has_zero_text_similarity(candidate, job):
    candidate["resume_text"] = ""

    result = hybrid_match(candidate, job)

    assert result["component_breakdown"]["text_similarity_cosine"] == 0.0


def test_invalid_coverage_configuration_is_rejected(candidate, job, tmp_path):
    config = tmp_path / "bad_config.json"
    config.write_text(
        '{"weights": {'
        '"mandatory_skill_coverage": 0.55,'
        '"preferred_skill_coverage": 0.20,'
        '"text_similarity_cosine": 0.15,'
        '"experience_alignment": 0.10'
        '},'
        '"guardrails": {'
        '"mandatory_coverage_threshold": 0.50,'
        '"maximum_score_below_threshold": 55.0'
        '},'
        '"scoring": {"maximum_score": 100.0}}',
        encoding="utf-8",
    )

    candidate["skills"] = ["python"]

    result = hybrid_match(candidate, job, config_path=config)

    assert result["score"] <= 55.0
