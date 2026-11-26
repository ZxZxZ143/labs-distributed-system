"""Part C3 write probe. Run manually; stop with Ctrl+C for the final summary."""
from collections import Counter
from datetime import datetime, timezone
import json
import time

import requests

URL = "http://127.0.0.1:8080/records"


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def main():
    successful = failed = 0
    status_counts = Counter()
    transport_errors = Counter()
    try:
        while True:
            started_at = timestamp()
            started = time.perf_counter()
            row = {"type": "request", "started_at": started_at}
            try:
                with requests.post(
                    URL, json={"text": "probe"}, timeout=6, allow_redirects=False
                ) as response:
                    row["response_at"] = timestamp()
                    row["latency_ms"] = round((time.perf_counter() - started) * 1000, 3)
                    row["status"] = response.status_code
                    row["served_by"] = None
                    try:
                        body = response.json()
                        if isinstance(body, dict):
                            row["served_by"] = body.get("served_by")
                    except ValueError:
                        pass  # nginx or another upstream may return a non-JSON error.
                    status_counts[str(response.status_code)] += 1
                    if response.status_code == 201:
                        successful += 1
                    else:
                        failed += 1
            except requests.RequestException as error:
                row.update({
                    "response_at": timestamp(),  # Error completion time; no HTTP response.
                    "latency_ms": round((time.perf_counter() - started) * 1000, 3),
                    "status": None,
                    "served_by": None,
                    "error": type(error).__name__,
                    "detail": str(error),
                })
                failed += 1
                transport_errors[type(error).__name__] += 1
            print(json.dumps(row), flush=True)
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Probe stopped by Ctrl+C.", flush=True)
    finally:
        print(json.dumps({
            "type": "summary",
            "timestamp": timestamp(),
            "successful_requests": successful,
            "failed_requests": failed,
            "http_status_counts": dict(sorted(status_counts.items())),
            "http_errors_by_status": {
                status: count for status, count in sorted(status_counts.items())
                if status != "201"
            },
            "transport_errors": dict(sorted(transport_errors.items())),
        }), flush=True)


if __name__ == "__main__":
    main()
