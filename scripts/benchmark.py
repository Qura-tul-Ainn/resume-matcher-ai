"""Compare keyword baseline and hybrid ranking on a synthetic evaluation set."""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.matcher.ranking.hybrid_matcher import hybrid_match
from src.matcher.taxonomy.normalizer import extract_skills


DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
EVALUATION_DIR = PROJECT_ROOT / "data" / "evaluation"
GOLDEN_PATH = EVALUATION_DIR / "golden_v1.jsonl"


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def write_jsonl(path, records):
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(json.dumps(record, sort_keys=True) + "\n")


def canonical_skills(raw_skills):
    result = set()
    for skill in raw_skills:
        result.update(extract_skills(str(skill))["canonical_skills"])
    return result


def relevance_grade(candidate, job):
    """Deterministic synthetic relevance rule; not human-labelled."""
    candidate_skills = canonical_skills(candidate["raw_skills"])
    required = canonical_skills(job["required_skills"])
    preferred = canonical_skills(job["preferred_skills"])

    required_coverage = (
        len(candidate_skills & required) / len(required)
        if required else 1.0
    )
    preferred_coverage = (
        len(candidate_skills & preferred) / len(preferred)
        if preferred else 1.0
    )

    if required_coverage == 1.0 and preferred_coverage >= 0.5:
        return 3
    if required_coverage >= 0.75:
        return 2
    if required_coverage >= 0.5:
        return 1
    return 0


def precision_at_5(ranked, relevant_ids):
    top_five = ranked[:5]
    if not top_five:
        return 0.0
    return sum(item["candidate_id"] in relevant_ids for item in top_five) / 5


def ndcg_at_10(ranked, grades):
    import math

    def dcg(items):
        return sum(
            (2 ** grades[item["candidate_id"]] - 1)
            / math.log2(index + 2)
            for index, item in enumerate(items[:10])
        )

    ideal = sorted(
        ranked,
        key=lambda item: grades[item["candidate_id"]],
        reverse=True,
    )
    ideal_dcg = dcg(ideal)
    return dcg(ranked) / ideal_dcg if ideal_dcg else 0.0


def build_evaluation(candidates, jobs):
    candidate_map = {item["candidate_id"]: item for item in candidates}
    records = []

    for job in jobs:
        for candidate in candidates:
            records.append({
                "candidate_id": candidate["candidate_id"],
                "job_id": job["job_id"],
                "relevance": relevance_grade(candidate, job),
            })

    return records, candidate_map


def keyword_score(candidate, job):
    candidate_skills = canonical_skills(candidate["raw_skills"])
    required = canonical_skills(job["required_skills"])
    preferred = canonical_skills(job["preferred_skills"])
    all_job_skills = required | preferred

    if not all_job_skills:
        return 0.0

    return len(candidate_skills & all_job_skills) / len(all_job_skills)


def hybrid_score(candidate, job):
    normalized_candidate = {
        "skills": sorted(canonical_skills(candidate["raw_skills"])),
        "resume_text": candidate["resume_text"],
        "experience_years": candidate["years_exp"],
    }

    normalized_job = {
        "mandatory_skills": sorted(canonical_skills(job["required_skills"])),
        "preferred_skills": sorted(canonical_skills(job["preferred_skills"])),
        "description": job["title"] + " " + " ".join(job["required_skills"] + job["preferred_skills"]),
        "required_experience_years": 1,
    }

    return hybrid_match(normalized_candidate, normalized_job)["score"]


def evaluate_method(jobs, candidates, grades_by_job, scoring_function):
    precisions = []
    ndcgs = []

    for job in jobs:
        job_id = job["job_id"]
        grades = grades_by_job[job_id]

        ranked = [
            {
                "candidate_id": candidate["candidate_id"],
                "score": scoring_function(candidate, job),
            }
            for candidate in candidates
        ]
        ranked.sort(
            key=lambda item: (-item["score"], item["candidate_id"])
        )

        relevant_ids = {
            candidate_id
            for candidate_id, grade in grades.items()
            if grade >= 2
        }

        precisions.append(precision_at_5(ranked, relevant_ids))
        ndcgs.append(ndcg_at_10(ranked, grades))

    return sum(precisions) / len(precisions), sum(ndcgs) / len(ndcgs)


def main():
    candidates = load_jsonl(DATA_DIR / "candidates.jsonl")
    jobs = load_jsonl(DATA_DIR / "jobs.jsonl")

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

    evaluation_records, _ = build_evaluation(candidates, jobs)
    write_jsonl(GOLDEN_PATH, evaluation_records)

    grades_by_job = {}
    for record in evaluation_records:
        grades_by_job.setdefault(record["job_id"], {})[
            record["candidate_id"]
        ] = record["relevance"]

    baseline = evaluate_method(
        jobs, candidates, grades_by_job, keyword_score
    )
    hybrid = evaluate_method(
        jobs, candidates, grades_by_job, hybrid_score
    )

    print("\nSYNTHETIC BENCHMARK — NOT HUMAN-LABELLED")
    print(f"Candidates: {len(candidates)}")
    print(f"Jobs: {len(jobs)}")
    print(f"Evaluation pairs: {len(evaluation_records)}")
    print(f"Saved evaluation set: {GOLDEN_PATH.relative_to(PROJECT_ROOT)}")
    print("\nMethod          Precision@5    NDCG@10")
    print("-" * 45)
    print(f"Keyword         {baseline[0]:.4f}          {baseline[1]:.4f}")
    print(f"Hybrid          {hybrid[0]:.4f}          {hybrid[1]:.4f}")


if __name__ == "__main__":
    main()
