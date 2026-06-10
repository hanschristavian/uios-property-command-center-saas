from __future__ import annotations


def run_match_job(payload: dict) -> dict:
    return {"status": "MATCH_JOB_STUB", "buyer_request_id": payload.get("buyer_request_id"), "outbound_sent": False}

