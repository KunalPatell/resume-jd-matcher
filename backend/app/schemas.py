from __future__ import annotations

from pydantic import BaseModel, Field


class MatchRequest(BaseModel):
    resume_text: str = Field(min_length=1, max_length=40000)
    jd_text: str = Field(min_length=1, max_length=40000)


class MatchResponse(BaseModel):
    id: int | None = None
    score: int = Field(ge=0, le=100, description="Overall match %")
    verdict: str
    matched_skills: list[str]
    missing_skills: list[str]
    suggestions: list[str]
    summary: str
    provider: str


class HistoryItem(BaseModel):
    id: int
    created_at: str
    score: int
    verdict: str
    jd_title: str


class HistoryDetail(HistoryItem):
    payload: dict


class CoverLetterRequest(BaseModel):
    resume_text: str = Field(min_length=1, max_length=40000)
    jd_text: str = Field(min_length=1, max_length=40000)


class CoverLetterResponse(BaseModel):
    cover_letter: str
    provider: str


class ExtractResponse(BaseModel):
    text: str
    chars: int
