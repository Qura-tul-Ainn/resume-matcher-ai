# Resume Matcher AI

An AI-powered Resume Matcher project designed to match candidate profiles with job postings based on skills, experience, and intelligent ranking.

## Project Overview

Resume Matcher AI aims to simplify the recruitment process by matching candidate resumes with relevant job opportunities.

This project is being developed in multiple phases, starting with reproducible synthetic datasets and progressing towards skill normalization, hybrid ranking, fairness guardrails, and FastAPI integration.

## Week 1 – Repository Bootstrap

The first milestone focuses on building a reproducible synthetic dataset generator.

### Dataset Specifications

| Dataset | Records |
|---|---:|
| Candidates | 300 |
| Job Postings | 60 |
| Application Outcomes | 1,200 |

### Key Features

- Seeded synthetic data generation.
- Reproducible outputs using random seed 42.
- Realistic candidate profiles and job descriptions.
- Mixed skill casing and aliases.
- Fresh-graduate and experienced candidate profiles.
- JSONL dataset storage.
- Automated reproducibility tests.

## Project Structure

```text
resume-matcher-ai/
├── src/
│   └── matcher/
│       ├── __init__.py
│       ├── data_gen.py
│       ├── taxonomy/
│       ├── ranking/
│       ├── safety/
│       └── api/
├── tests/
│   └── test_data_gen.py
├── data/
│   └── synthetic/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation

### Step 1: Clone the repository

```bash
git clone https://github.com/Qura-tul-Ainn/resume-matcher-ai.git
cd resume-matcher-ai
```

### Step 2: Create environment and install dependencies

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Step 3: Generate data and run tests

Generate synthetic datasets:

```bash
python -m src.matcher.data_gen --seed 42
```

Run automated tests:

```bash
python -m pytest -v
```

## Generated Datasets

The generator produces:

- `data/synthetic/candidates.jsonl`
- `data/synthetic/jobs.jsonl`
- `data/synthetic/outcomes.jsonl`

## Reproducibility

The project uses a fixed random seed and deterministic JSONL serialization to ensure identical outputs across repeated runs with the same seed.

## Technology Stack

- Python 3.11+
- FastAPI
- Pydantic
- Scikit-learn
- Pytest
- Git and GitHub

## Future Development

- Week 2: Skill taxonomy and normalization.
- Week 3: Hybrid resume-job ranking and FastAPI endpoints.
- Week 4: Fairness evaluation and prompt safety guardrails.

## Project Status

Week 1 – Repository Bootstrap (In Progress)

## Author

Qura-tul-Ain