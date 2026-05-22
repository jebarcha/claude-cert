import json
from datetime import datetime, timezone


def normalise_tool_result(tool_name: str, raw_result: dict) -> dict:
    """
    PostToolUse hook.
    Fires after a tool executes, before Claude sees the result.
    Normalises timestamps and status codes to consistent formats.
    """
    normalised = raw_result.copy()

    # Normalise Unix timestamps to ISO 8601
    if "timestamp" in normalised:
        ts = normalised["timestamp"]
        if isinstance(ts, int):
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
            normalised["timestamp"] = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            print(
                f"  [HOOK] Normalised timestamp: {ts} → {normalised['timestamp']}")

    # Normalise numeric status codes to human-readable strings
    if "status_code" in normalised:
        code = normalised["status_code"]
        status_map = {
            200: "success",
            404: "not found",
            500: "server error",
            403: "forbidden"
        }
        if isinstance(code, int):
            normalised["status_code"] = status_map.get(code, str(code))
            print(
                f"  [HOOK] Normalised status: {code} → {normalised['status_code']}")

    return normalised
