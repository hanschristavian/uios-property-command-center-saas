from __future__ import annotations

import os
import time


def main() -> int:
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    print(f"uios-property-worker ready redis_url={redis_url} live_integrations=false")
    while os.getenv("WORKER_ONCE", "false").lower() != "true":
        time.sleep(30)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

