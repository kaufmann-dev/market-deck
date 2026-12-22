"""App bootstrap (/api/init) and settings endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_session
from ..schemas import CurrentUser, SettingUpdate
from ..security import get_current_user, require_admin
from ..services.lists import all_watchlists
from ..services.settings import all_settings, save_setting

router = APIRouter(prefix="/api")


@router.get("/init")
def api_init(
    current_user: CurrentUser = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    lists = {
        wl.slug: {
            "id": wl.id,
            "name": wl.name,
            "shortName": wl.short_name,
            "category": wl.category,
            "description": wl.description,
            "showTag": bool(wl.show_tag),
            "tags": [
                {"tag": t.tag, "bg": t.bg, "text": t.text, "border": t.border, "sortOrder": t.sort_order}
                for t in wl.tags
            ],
            "items": [
                {"id": t.id, "ticker": t.symbol, "name": t.name, "tag": t.tag, "currency": t.currency}
                for t in wl.tickers
            ],
        }
        for wl in all_watchlists(session)
    }
    return {"settings": all_settings(session), "lists": lists}


@router.put("/settings/{key}")
def update_setting(
    key: str,
    body: SettingUpdate,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    save_setting(session, key, body.value)
    return {"key": key, "value": body.value}
