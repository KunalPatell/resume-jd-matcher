from fastapi import APIRouter, File, HTTPException, UploadFile

from ..extract import extract_text
from ..schemas import ExtractResponse

router = APIRouter(prefix="/api", tags=["extract"])

MAX_BYTES = 8 * 1024 * 1024  # 8 MB


@router.post("/extract", response_model=ExtractResponse)
async def extract(file: UploadFile = File(...)) -> ExtractResponse:
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 8 MB).")
    try:
        text = extract_text(file.filename or "", data)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Could not read file: {exc}") from exc
    if not text.strip():
        raise HTTPException(status_code=422, detail="No text found in the file.")
    return ExtractResponse(text=text, chars=len(text))
