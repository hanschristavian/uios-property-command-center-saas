from __future__ import annotations


def preview_import_job(payload: dict) -> dict:
    return {"status": "PREVIEW_ONLY", "rows_seen": len(payload.get("rows", [])), "outbound_sent": False}

