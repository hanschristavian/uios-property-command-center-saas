#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from app.db.models import core as models
from app.db.session import SessionLocal


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results" / "auth" / "session_cleanup"


def run_cleanup(*, apply: bool, session_factory=SessionLocal) -> dict[str, object]:
    now = datetime.now(timezone.utc)
    expired_ids: list[str] = []
    disabled_user_ids: list[str] = []
    revoked_for_disabled_ids: list[str] = []
    with session_factory() as db:
        expired = db.scalars(
            select(models.UserSession).where(
                models.UserSession.status == "ACTIVE",
                models.UserSession.expires_at.is_not(None),
                models.UserSession.expires_at <= now,
            )
        ).all()
        expired_ids = [str(row.id) for row in expired]

        disabled_sessions = (
            db.query(models.UserSession)
            .join(models.User, models.User.id == models.UserSession.user_id)
            .filter(
                models.UserSession.status == "ACTIVE",
                (models.User.status != "ACTIVE") | (models.User.auth_status != "ACTIVE"),
            )
            .all()
        )
        disabled_user_ids = sorted({str(row.user_id) for row in disabled_sessions})
        revoked_for_disabled_ids = [str(row.id) for row in disabled_sessions]

        if apply:
            for row in expired:
                row.status = "EXPIRED"
                row.revoked_at = now
                row.revoke_reason = "session_cleanup_expired"
            for row in disabled_sessions:
                row.status = "REVOKED"
                row.revoked_at = now
                row.revoke_reason = "session_cleanup_user_disabled"
            db.commit()

    return {
        "generated_at": now.isoformat(),
        "mode": "apply" if apply else "dry_run",
        "expired_sessions": len(expired_ids),
        "disabled_user_sessions": len(revoked_for_disabled_ids),
        "disabled_users": disabled_user_ids,
        "expired_session_ids": expired_ids,
        "disabled_session_ids": revoked_for_disabled_ids,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Expire stale UIOS SaaS sessions.")
    parser.add_argument("--apply", action="store_true", help="Mutate sessions. Default is dry-run.")
    args = parser.parse_args()
    payload = run_cleanup(apply=args.apply)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    target = RESULTS_DIR / "latest.json"
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
