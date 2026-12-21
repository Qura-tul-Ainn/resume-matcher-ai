from datetime import date, datetime
from pathlib import Path

from src.matcher.data_gen import generate_dataset


def test_reproducible_output(tmp_path):
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    generate_dataset(seed=42, output_dir=first_dir)
    generate_dataset(seed=42, output_dir=second_dir)

    filenames = [
        "candidates.jsonl",
        "jobs.jsonl",
        "outcomes.jsonl",
    ]

    for filename in filenames:
        first_bytes = (first_dir / filename).read_bytes()
        second_bytes = (second_dir / filename).read_bytes()

        assert first_bytes == second_bytes


def test_dataset_record_counts(tmp_path):
    candidates, jobs, outcomes = generate_dataset(
        seed=42,
        output_dir=tmp_path,
    )

    assert len(candidates) == 300
    assert len(jobs) == 60
    assert len(outcomes) == 1200


def test_required_fields():
    candidates, jobs, outcomes = generate_dataset(seed=42)

    assert set(candidates[0]) == {
        "candidate_id", "city", "years_exp",
        "raw_skills", "resume_text",
    }

    assert set(jobs[0]) == {
        "job_id", "title", "required_skills",
        "preferred_skills", "created_at",
    }

    assert set(outcomes[0]) == {
        "candidate_id", "job_id",
        "applied_at", "shortlisted",
    }


def test_fresh_graduate_and_shortlisted_values():
    candidates, jobs, outcomes = generate_dataset(seed=42)

    assert candidates[0]["years_exp"] == 0
    assert candidates[0]["raw_skills"] == []

    assert all(
        outcome["shortlisted"] in (0, 1)
        for outcome in outcomes
    )


def test_timestamps_span_six_months():
    candidates, jobs, outcomes = generate_dataset(seed=42)

    timestamps = [
        datetime.fromisoformat(job["created_at"]).date()
        for job in jobs
    ]

    timestamps.extend(
        datetime.fromisoformat(outcome["applied_at"]).date()
        for outcome in outcomes
    )

    assert all(
        date(2026, 7, 1) <= timestamp <= date(2026, 12, 31)
        for timestamp in timestamps
    )