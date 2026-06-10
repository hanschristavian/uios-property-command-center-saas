from __future__ import annotations


def process_waba_inbound_job(payload: dict) -> dict:
    return {"status": "WABA_INBOUND_STAGED", "message_id": payload.get("message_id"), "outbound_sent": False}

