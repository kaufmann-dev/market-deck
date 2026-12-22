"""Settings shared by every account."""
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from ..models import Setting

BASE_CURRENCY = "GLOBAL_BASE_CURRENCY"
DEFAULT_BASE_CURRENCY = "EUR"


def all_settings(session: Session) -> dict[str, str]:
    return {row.key: row.value for row in session.scalars(select(Setting))}


def get_base_currency(session: Session) -> str:
    setting = session.get(Setting, BASE_CURRENCY)
    return setting.value if setting else DEFAULT_BASE_CURRENCY


def save_setting(session: Session, key: str, value: str) -> None:
    stmt = pg_insert(Setting).values(key=key, value=value)
    session.execute(
        stmt.on_conflict_do_update(index_elements=["key"], set_={"value": stmt.excluded.value})
    )
    session.commit()
