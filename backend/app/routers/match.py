from fastapi import APIRouter

from .. import db
from ..matcher import analyze
from ..schemas import MatchRequest, MatchResponse

router = APIRouter(prefix="/api", tags=["match"])


def _jd_title(jd: str) -> str:
    first = next((ln.strip() for ln in jd.splitlines() if ln.strip()), "Untitled role")
    return first[:80]


@router.post("/match", response_model=MatchResponse)
async def match(req: MatchRequest) -> MatchResponse:
    result = await analyze(req.resume_text, req.jd_text)
    # Persist every analysis (database + CRUD demo).
    new_id = db.create(
        score=result["score"],
        verdict=result["verdict"],
        jd_title=_jd_title(req.jd_text),
        payload=result,
    )
    return MatchResponse(id=new_id, **result)
