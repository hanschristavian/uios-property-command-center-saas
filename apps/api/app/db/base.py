from __future__ import annotations

try:
    from sqlalchemy.orm import DeclarativeBase
except ModuleNotFoundError:  # pragma: no cover - local dependency may be absent before install
    class DeclarativeBase:  # type: ignore[no-redef]
        pass


class Base(DeclarativeBase):
    pass

