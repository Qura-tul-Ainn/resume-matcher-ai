"""FastAPI microservice for explainable resume matching."""

from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.matcher.ranking.hybrid_matcher import hybrid_match, _load_config
from src.matcher.taxonomy.normalizer import (
    compile_skill_patterns,
    extract_skills,
    load_taxonomy,
)


MODEL_VERSION = "hybrid-v1.0"


class MatchRequest(BaseModel):
    """Validated request body for resume matching."""

    model_config = ConfigDict(extra="forbid")

    candidate_resume: str = Field(min_length=1)
    candidate_years_exp: float = Field(ge=0, le=60)
    job_title: str = Field(min_length=1, max_length=200)
    required_skills: list[str] = Field(default_factory=list, max_length=100)
    preferred_skills: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("candidate_resume")
    @classmethod
    def validate_resume_size(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("candidate_resume cannot be empty")
        if len(value.encode("utf-8")) > 50 * 1024:
            raise ValueError("candidate_resume must not exceed 50 KB")
        return value

    @field_validator("job_title")
    @classmethod
    def validate_job_title(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("job_title cannot be empty")
        return value.strip()

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def validate_skill_names(cls, skills: list[str]) -> list[str]:
        cleaned = []
        for skill in skills:
            skill = skill.strip()
            if not skill:
                raise ValueError("Skill names cannot be empty")
            if len(skill) > 100:
                raise ValueError("Skill names cannot exceed 100 characters")
            cleaned.append(skill)
        return cleaned

    @model_validator(mode="after")
    def validate_total_skills(self):
        total = len(self.required_skills) + len(self.preferred_skills)
        if total > 100:
            raise ValueError("Combined required and preferred skills cannot exceed 100")
        return self


class MatchResponse(BaseModel):
    score: float
    matched_required: list[str]
    missing_required: list[str]
    model_version: str
    latency_ms: float
    request_id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load reusable matching resources once when the service starts."""

    taxonomy = load_taxonomy()
    patterns = compile_skill_patterns()
    ranking_config = _load_config()

    app.state.taxonomy = taxonomy
    app.state.skill_patterns = patterns
    app.state.skill_extractor = extract_skills
    app.state.ranking_config = ranking_config
    app.state.model_version = MODEL_VERSION

    yield


app = FastAPI(
    title="Resume Matcher API",
    description="Explainable hybrid resume-to-job matching microservice.",
    version=MODEL_VERSION,
    lifespan=lifespan,
)


@app.get("/healthz")
def healthz(request: Request):
    return {
        "status": "ok",
        "model_version": request.app.state.model_version,
    }


@app.post("/api/v1/match", response_model=MatchResponse)
def match_resume(payload: MatchRequest, request: Request):
    start_time = perf_counter()

    # Extract canonical skills using the taxonomy loaded at startup.
    extracted = request.app.state.skill_extractor(payload.candidate_resume)
    candidate_skills = extracted["canonical_skills"]

    # Normalize job skills using the same canonical taxonomy.
    required = request.app.state.skill_extractor(
        " ".join(payload.required_skills)
    )["canonical_skills"]

    preferred = request.app.state.skill_extractor(
        " ".join(payload.preferred_skills)
    )["canonical_skills"]

    # Preserve explicitly supplied skills that are not in the taxonomy.
    # This allows matching custom skills as well.
    required = sorted(set(required) | {
        skill.strip().lower() for skill in payload.required_skills
    })
    preferred = sorted(set(preferred) | {
        skill.strip().lower() for skill in payload.preferred_skills
    })

    candidate = {
        "skills": candidate_skills,
        "resume_text": payload.candidate_resume,
        "experience_years": payload.candidate_years_exp,
    }

    job = {
        "mandatory_skills": required,
        "preferred_skills": preferred,
        "description": payload.job_title,
        # The supplied API contract has no required-experience field.
        # Zero means no experience requirement is applied.
        "required_experience_years": 0,
    }

    result = hybrid_match(
        candidate,
        job,
        config=request.app.state.ranking_config,
    )

    latency_ms = (perf_counter() - start_time) * 1000

    return MatchResponse(
        score=round(result["score"], 1),
        matched_required=result["matched_required_skills"],
        missing_required=result["missing_required_skills"],
        model_version=request.app.state.model_version,
        latency_ms=round(latency_ms, 2),
        request_id=f"req_{uuid4().hex[:6]}",
    )
