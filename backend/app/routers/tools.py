"""Document-automation + interview-prep endpoints (LLM with offline fallback)."""
from fastapi import APIRouter

from ..matcher import cover_letter, interview_questions, semantic_score
from ..schemas import CoverLetterRequest, CoverLetterResponse

router = APIRouter(prefix="/api", tags=["tools"])


@router.post("/cover-letter", response_model=CoverLetterResponse)
async def make_cover_letter(req: CoverLetterRequest) -> CoverLetterResponse:
    result = await cover_letter(req.resume_text, req.jd_text)
    return CoverLetterResponse(**result)


@router.post("/interview-questions")
async def make_interview_questions(req: CoverLetterRequest) -> dict:
    return await interview_questions(req.resume_text, req.jd_text)


@router.post("/semantic-score")
async def make_semantic_score(req: CoverLetterRequest) -> dict:
    return await semantic_score(req.resume_text, req.jd_text)
