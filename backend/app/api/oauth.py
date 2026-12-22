"""Consent to MCP clients and management of connected apps, for the browser session only.

An MCP token can never grant or revoke access: these routes accept nothing but the cookie.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_session
from ..mcp_server import oauth
from ..mcp_server.scopes import OFFLINE_ACCESS, SCOPE_DESCRIPTIONS
from ..schemas import CurrentUser, OAuthDecision
from ..security import require_admin
from ..services.errors import ServiceError

router = APIRouter(prefix="/api/oauth")


@router.get("/authorization")
def get_authorization(
    request: str,
    _current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    pending = oauth.load_authorization_request(session, request)
    client = pending.client
    return {
        "name": client.client_name or client.client_id,
        "uri": str(client.client_uri) if client.client_uri else None,
        "redirectTarget": oauth.redirect_target(pending.redirect_uri),
        "access": [SCOPE_DESCRIPTIONS[scope] for scope in pending.scopes],
    }


@router.post("/authorization")
def decide_authorization(
    body: OAuthDecision,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    pending = oauth.load_authorization_request(session, body.request)
    if body.accept:
        return {"redirectUrl": oauth.approve_authorization(session, current_user.subject, pending)}
    return {"redirectUrl": oauth.deny_authorization(pending)}


@router.get("/apps")
def get_connected_apps(
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    return {
        "mcpUrl": oauth.mcp_resource_url(),
        "apps": [
            {
                "clientId": app.client_id,
                "name": app.name,
                "uri": app.uri,
                "access": [SCOPE_DESCRIPTIONS[scope] for scope in app.scopes if scope != OFFLINE_ACCESS],
                "authorizedAt": app.authorized_at.isoformat(),
            }
            for app in oauth.list_connected_apps(session, current_user.subject)
        ],
    }


@router.delete("/apps/{client_id}")
def revoke_connected_app(
    client_id: str,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    if not oauth.revoke_connected_app(session, current_user.subject, client_id):
        raise ServiceError(404, "This app is no longer connected")
    return {"ok": True}
