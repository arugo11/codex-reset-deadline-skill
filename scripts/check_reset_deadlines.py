#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


API_URL = "https://chatgpt.com/backend-api/wham/rate-limit-reset-credits"
DEFAULT_AUTH_PATH = Path.home() / ".codex" / "auth.json"


@dataclass(frozen=True)
class CreditSummary:
    index: int
    status: str
    granted_at: str
    expires_at: str
    time_left: str


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def format_timestamp(value: str | None, tz: ZoneInfo) -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        return "not set"
    return parsed.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S %Z")


def format_time_left(value: str | None) -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        return "unknown"

    delta = parsed - datetime.now(timezone.utc)
    seconds = int(delta.total_seconds())
    if seconds < 0:
        return "expired"

    days, remainder = divmod(seconds, 86_400)
    hours, remainder = divmod(remainder, 3_600)
    minutes = remainder // 60
    return f"{days}d {hours}h {minutes}m"


def load_tokens(auth_path: Path) -> dict[str, str]:
    if not auth_path.exists():
        raise RuntimeError(f"Codex auth file not found: {auth_path}")

    try:
        auth = json.loads(auth_path.read_text())
        tokens = auth["tokens"]
        access_token = tokens["access_token"]
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Codex auth file is not in the expected format: {auth_path}") from exc

    result = {"access_token": access_token}
    account_id = tokens.get("account_id")
    if account_id:
        result["account_id"] = account_id
    return result


def fetch_payload(tokens: dict[str, str]) -> dict:
    headers = {
        "Authorization": f"Bearer {tokens['access_token']}",
        "OpenAI-Beta": "codex-1",
        "originator": "Codex Desktop",
    }
    if tokens.get("account_id"):
        headers["ChatGPT-Account-ID"] = tokens["account_id"]

    request = urllib.request.Request(API_URL, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Reset-credit request failed with HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Reset-credit request failed: {exc.reason}") from exc


def summarize(payload: dict, tz: ZoneInfo) -> tuple[int, list[CreditSummary]]:
    credits = payload.get("credits") or []
    available_count = int(payload.get("available_count") or 0)
    summaries = [
        CreditSummary(
            index=index,
            status=str(credit.get("status", "unknown")),
            granted_at=format_timestamp(credit.get("granted_at"), tz),
            expires_at=format_timestamp(credit.get("expires_at"), tz),
            time_left=format_time_left(credit.get("expires_at")),
        )
        for index, credit in enumerate(credits, start=1)
    ]
    return available_count, summaries


def print_text(available_count: int, summaries: list[CreditSummary]) -> None:
    print(f"available_count: {available_count}")
    if not summaries:
        print("credits: none")
        return

    for item in summaries:
        print(f"credit_{item.index}:")
        print(f"  status: {item.status}")
        print(f"  granted_at: {item.granted_at}")
        print(f"  expires_at: {item.expires_at}")
        print(f"  time_left: {item.time_left}")


def print_json(available_count: int, summaries: list[CreditSummary]) -> None:
    print(
        json.dumps(
            {
                "available_count": available_count,
                "credits": [item.__dict__ for item in summaries],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print Codex banked reset deadlines without exposing sensitive identifiers."
    )
    parser.add_argument("--auth-path", type=Path, default=DEFAULT_AUTH_PATH)
    parser.add_argument("--timezone", default="Asia/Tokyo")
    parser.add_argument("--json", action="store_true", help="Emit sanitized JSON.")
    args = parser.parse_args()

    try:
        tz = ZoneInfo(args.timezone)
    except ZoneInfoNotFoundError:
        print(f"Unknown timezone: {args.timezone}", file=sys.stderr)
        return 2

    try:
        tokens = load_tokens(args.auth_path)
        payload = fetch_payload(tokens)
        available_count, summaries = summarize(payload, tz)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        print_json(available_count, summaries)
    else:
        print_text(available_count, summaries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
