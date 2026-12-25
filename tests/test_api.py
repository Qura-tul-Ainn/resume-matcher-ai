from fastapi.testclient import TestClient
import pytest

from src.matcher.api.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def valid_payload():
    return {
        "candidate_resume": (
            "BSCS graduate skilled in Python, SQL, FastAPI and Git. "
            "Built REST APIs and backend applications."
        ),
        "candidate_years_exp": 1.5,
        "job_title": "Junior AI Engineer",
        "required_skills": ["python", "fastapi", "sql", "docker"],
        "preferred_skills": ["pytest", "redis"],
    }


def test_health_check(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model_version": "hybrid-v1.0",
    }


def test_valid_match(client):
    response = client.post(
        "/api/v1/match",
        json=valid_payload(),
    )

    assert response.status_code == 200

    data = response.json()

    assert 0 <= data["score"] <= 100
    assert data["matched_required"] == [
        "fastapi",
        "python",
        "sql",
    ]
    assert data["missing_required"] == ["docker"]
    assert data["model_version"] == "hybrid-v1.0"
    assert data["latency_ms"] >= 0
    assert data["request_id"].startswith("req_")


def test_negative_experience_returns_422(client):
    payload = valid_payload()
    payload["candidate_years_exp"] = -1

    response = client.post("/api/v1/match", json=payload)

    assert response.status_code == 422


def test_extra_field_returns_422(client):
    payload = valid_payload()
    payload["unknown_field"] = "not allowed"

    response = client.post("/api/v1/match", json=payload)

    assert response.status_code == 422


def test_resume_over_50kb_returns_422(client):
    payload = valid_payload()
    payload["candidate_resume"] = "A" * (50 * 1024 + 1)

    response = client.post("/api/v1/match", json=payload)

    assert response.status_code == 422


def test_more_than_100_total_skills_returns_422(client):
    payload = valid_payload()
    payload["required_skills"] = [
        f"required_skill_{i}" for i in range(51)
    ]
    payload["preferred_skills"] = [
        f"preferred_skill_{i}" for i in range(50)
    ]

    response = client.post("/api/v1/match", json=payload)

    assert response.status_code == 422


def test_empty_skill_lists_are_valid(client):
    payload = valid_payload()
    payload["required_skills"] = []
    payload["preferred_skills"] = []

    response = client.post("/api/v1/match", json=payload)

    assert response.status_code == 200
    assert response.json()["matched_required"] == []
    assert response.json()["missing_required"] == []
