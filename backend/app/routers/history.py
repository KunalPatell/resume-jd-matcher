from fastapi import APIRouter, HTTPException

from .. import db
from ..schemas import HistoryDetail, HistoryItem

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[HistoryItem])
async def list_history() -> list[HistoryItem]:
    return [HistoryItem(**row) for row in db.list_all()]


@router.get("/{item_id}", response_model=HistoryDetail)
async def get_history(item_id: int) -> HistoryDetail:
    row = db.get(item_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return HistoryDetail(**row)


@router.delete("/{item_id}")
async def delete_history(item_id: int) -> dict:
    if not db.delete(item_id):
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True, "deleted": item_id}
