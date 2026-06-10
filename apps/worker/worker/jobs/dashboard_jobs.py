from __future__ import annotations


def rebuild_dashboard_job(payload: dict) -> dict:
    return {"status": "DASHBOARD_REBUILD_STUB", "organization_id": payload.get("organization_id"), "outbound_sent": False}

