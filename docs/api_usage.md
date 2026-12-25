# Resume Matcher API

Explainable hybrid resume-to-job matching microservice.

## Run locally
python -m uvicorn src.matcher.api.main:app --reload

## Swagger UI
http://127.0.0.1:8000/docs

## Health check
curl http://127.0.0.1:8000/healthz

## Match a resume
POST http://127.0.0.1:8000/api/v1/match

Request fields:
- candidate_resume
- candidate_years_exp
- job_title
- required_skills
- preferred_skills

## Response fields
- score
- matched_required
- missing_required
- model_version
- latency_ms
- request_id

## Validation limits
- Resume: maximum 50 KB
- Job title: maximum 200 characters
- Skill name: maximum 100 characters
- Combined skills: maximum 100
- Experience: 0 to 60 years

Invalid request data returns HTTP 422.
