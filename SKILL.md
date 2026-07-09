---
name: codex-reset-deadline
description: Check Codex banked rate-limit reset credits and expiration deadlines from local Codex Desktop/CLI auth. Use when the user asks to investigate Codex reset期限, reset credits, banked resets, usage-limit reset count, grant dates, expiry dates, or when a Codex reset will expire.
---

# Codex Reset Deadline

## Overview

Report the user's current Codex banked reset count and per-reset expiration deadlines without exposing tokens, account IDs, credit IDs, or raw API payloads.

## Workflow

1. Run the bundled script through `uv`:

```bash
uv run python /Users/argo/.codex/skills/codex-reset-deadline/scripts/check_reset_deadlines.py --timezone Asia/Tokyo
```

2. If the user needs another timezone, pass an IANA timezone with `--timezone`, such as `America/Vancouver` or `UTC`.
3. Summarize the earliest deadline first, then list all available credits with status, grant time, expiry time, and time remaining.
4. Do not print or quote auth tokens, account IDs, credit IDs, request headers, or the full response payload.
5. If the script fails because auth is missing or expired, tell the user to sign in to Codex Desktop/CLI and retry. Do not ask the user to paste tokens.

## Source Handling

- The script uses the currently observed Codex backend endpoint for reset-credit state. Treat it as unsupported/private-looking implementation detail, not a stable public API.
- When explaining product policy, use current official OpenAI sources. See `references/official-sources.md` for the source list and search terms.
- Public OpenAI docs state that banked Codex rate-limit resets are generally usable for 30 days after grant unless the offer says otherwise. Prefer the exact `expires_at` returned by the account-backed reset-credit state when reporting a user's own deadline.

## Output Shape

Prefer concise Japanese output:

```text
現在の banked reset は N 個 available です。
最初の失効期限は YYYY-MM-DD HH:MM:SS JST です。

| reset | status | 付与 | 期限 | 残り |
|---|---|---:|---:|---:|
...
```

Add a short caveat only when useful: the deadline was read from local Codex auth via a read-only request, and sensitive identifiers were not displayed.
