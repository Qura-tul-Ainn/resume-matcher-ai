
import argparse
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


OUTPUT_DIR = Path("data/synthetic")
START_DATE = date(2026, 7, 1)
END_DATE = date(2026, 12, 31)

CITIES = [
    "Lahore", "Karachi", "Islamabad", "Rawalpindi",
    "Faisalabad", "Multan", "Peshawar", "Quetta",
]

SKILL_VARIANTS = {
    "Python": ["Python", "python ", "PYTHON"],
    "SQL": ["SQL", "sql ", "Sql"],
    "FastAPI": ["FastAPI", "fastapi", "Fast API"],
    "Node.js": ["Node.js", "NodeJS", "node.js "],
    "React": ["React", "react ", "REACT"],
    "Machine Learning": ["Machine Learning", "machine learning", "ML"],
    "Pandas": ["Pandas", "pandas ", "PANDAS"],
    "Docker": ["Docker", "docker ", "DOCKER"],
    "Git": ["Git", "git ", "GIT"],
    "Java": ["Java", "java ", "JAVA"],
}

JOB_TEMPLATES = [
    ("Python Developer", ["Python", "SQL"], ["FastAPI", "Docker"]),
    ("Backend Developer", ["Python", "FastAPI"], ["Docker", "Git"]),
    ("Frontend Developer", ["JavaScript", "React"], ["Git", "Node.js"]),
    ("Data Analyst", ["Python", "SQL"], ["Pandas", "Machine Learning"]),
    ("Machine Learning Engineer", ["Python", "Machine Learning"], ["Pandas", "Docker"]),
    ("Full Stack Developer", ["React", "Node.js"], ["Python", "SQL"]),
]


def random_date(rng):
    days = (END_DATE - START_DATE).days
    return START_DATE + timedelta(days=rng.randint(0, days))


def generate_candidates(rng, count=300):
    candidates = []
    canonical_skills = list(SKILL_VARIANTS)

    for i in range(count):
        years_exp = rng.choices(
            [0, 1, 2, 3, 5, 7, 10],
            weights=[25, 20, 18, 15, 10, 7, 5],
        )[0]

        skill_count = rng.randint(0, 6)
        selected = rng.sample(
            canonical_skills,
            min(skill_count, len(canonical_skills)),
        )

        raw_skills = [
            rng.choice(SKILL_VARIANTS[skill])
            for skill in selected
        ]

        if i == 0:
            years_exp = 0
            raw_skills = []

        resume_text = (
            "Fresh graduate seeking an entry-level opportunity."
            if years_exp == 0
            else (
                f"Professional with {years_exp} years of experience. "
                f"Skills include {', '.join(raw_skills)}."
            )
        )

        candidates.append({
            "candidate_id": f"CAND-{i + 1:04d}",
            "city": rng.choice(CITIES),
            "years_exp": years_exp,
            "raw_skills": raw_skills,
            "resume_text": resume_text,
        })

    return candidates


def generate_jobs(rng, count=60):
    jobs = []

    for i in range(count):
        title, required, preferred = rng.choice(JOB_TEMPLATES)

        jobs.append({
            "job_id": f"JOB-{i + 1:04d}",
            "title": title,
            "required_skills": required.copy(),
            "preferred_skills": preferred.copy(),
            "created_at": datetime.combine(
                random_date(rng),
                datetime.min.time(),
                tzinfo=timezone.utc,
            ).isoformat(),
        })

    return jobs


def generate_outcomes(rng, candidates, jobs, count=1200):
    all_pairs = [
        (candidate["candidate_id"], job["job_id"])
        for candidate in candidates
        for job in jobs
    ]

    selected_pairs = rng.sample(all_pairs, count)
    outcomes = []

    for candidate_id, job_id in selected_pairs:
        outcomes.append({
            "candidate_id": candidate_id,
            "job_id": job_id,
            "applied_at": datetime.combine(
                random_date(rng),
                datetime.min.time(),
                tzinfo=timezone.utc,
            ).isoformat(),
            "shortlisted": rng.choices([0, 1], weights=[70, 30])[0],
        })

    return outcomes


def write_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            line = json.dumps(
                record,
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
            )
            file.write(line + "\n")


def generate_dataset(seed=42, output_dir=OUTPUT_DIR):
    rng = random.Random(seed)

    candidates = generate_candidates(rng)
    jobs = generate_jobs(rng)
    outcomes = generate_outcomes(rng, candidates, jobs)

    output_dir = Path(output_dir)

    write_jsonl(output_dir / "candidates.jsonl", candidates)
    write_jsonl(output_dir / "jobs.jsonl", jobs)
    write_jsonl(output_dir / "outcomes.jsonl", outcomes)

    return candidates, jobs, outcomes


def main():
    parser = argparse.ArgumentParser(
        description="Generate reproducible synthetic resume matching data."
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR))
    args = parser.parse_args()

    candidates, jobs, outcomes = generate_dataset(
        seed=args.seed,
        output_dir=args.output_dir,
    )

    print(f"Generated candidates: {len(candidates)}")
    print(f"Generated jobs: {len(jobs)}")
    print(f"Generated outcomes: {len(outcomes)}")
    print(f"Output directory: {args.output_dir}")


if __name__ == "__main__":
    main()
