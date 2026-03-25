#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "google-auth>=2.0.0",
#   "google-auth-oauthlib>=1.0.0",
#   "google-auth-httplib2>=0.2.0",
#   "google-api-python-client>=2.0.0",
# ]
# ///
"""
fetch_calendar.py — Fetch tomorrow's Google Calendar events for OpenClaw meeting-prep skill.

First-time setup:
    ./fetch_calendar.py --setup

Normal usage (called by OpenClaw agent):
    ./fetch_calendar.py
    ./fetch_calendar.py --days 2         # look 2 days ahead instead of 1
    ./fetch_calendar.py --date 2026-03-26  # specific date
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
SKILL_DIR = Path(__file__).parent.parent          # ~/.openclaw/workspace/skills/meeting-prep
TOKEN_FILE = SKILL_DIR / "token.json"
CREDS_FILE = SKILL_DIR / "credentials.json"


def get_credentials_from_env() -> dict:
    """Build a client_secret dict from environment variables."""
    client_id = os.environ.get("GOOGLE_CLIENT_ID", "")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        return {}
    return {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }


def load_credentials() -> Credentials | None:
    """Load saved OAuth token if it exists."""
    if TOKEN_FILE.exists():
        return Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    return None


def save_credentials(creds: Credentials) -> None:
    TOKEN_FILE.write_text(creds.to_json())


def build_flow() -> "InstalledAppFlow":
    """Build OAuth flow from credentials file or env vars."""
    if CREDS_FILE.exists():
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_FILE), SCOPES)
    else:
        env_creds = get_credentials_from_env()
        if not env_creds:
            print(json.dumps({
                "error": "no_credentials",
                "message": (
                    "No Google credentials found. Either:\n"
                    "  1. Place credentials.json in the skill directory, OR\n"
                    "  2. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in openclaw.json\n\n"
                    "Get credentials at: https://console.cloud.google.com/apis/credentials"
                )
            }))
            sys.exit(1)
        flow = InstalledAppFlow.from_client_config(env_creds, SCOPES)

    # Use OOB redirect so user gets a code to paste back — no local server needed
    flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
    return flow


def authenticate(setup_mode: bool = False, auth_code: str = "") -> Credentials:
    """Return valid credentials, refreshing or re-authorizing as needed."""
    creds = load_credentials()

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            save_credentials(creds)
            return creds
        except Exception:
            pass  # fall through to re-auth

    VERIFIER_FILE = TOKEN_FILE.parent / "code_verifier.txt"

    # If an auth code was passed in, exchange it for a token
    if auth_code:
        flow = build_flow()
        code_verifier = VERIFIER_FILE.read_text().strip() if VERIFIER_FILE.exists() else None
        flow.fetch_token(code=auth_code, code_verifier=code_verifier)
        if VERIFIER_FILE.exists():
            VERIFIER_FILE.unlink()
        save_credentials(flow.credentials)
        print(json.dumps({"status": "authenticated", "message": "✅ Google Calendar authenticated successfully!"}))
        sys.exit(0)

    # Not authenticated — generate auth URL with PKCE
    import secrets as _secrets
    import hashlib, base64
    code_verifier = _secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).rstrip(b"=").decode()
    VERIFIER_FILE.write_text(code_verifier)

    flow = build_flow()
    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        code_challenge=code_challenge,
        code_challenge_method="S256",
    )
    print(json.dumps({
        "error": "not_authenticated",
        "auth_url": auth_url,
        "message": (
            f"👉 Open this URL in your browser:\n{auth_url}\n\n"
            "After approving, Google will show you a code.\n"
            "Paste it back and I will complete authentication."
        )
    }))
    sys.exit(1)


def fetch_events(target_date: datetime.date) -> list[dict]:
    """Fetch all calendar events for a given date."""
    creds = authenticate()
    service = build("calendar", "v3", credentials=creds)

    # Build RFC3339 time bounds for the full target day (local timezone)
    local_tz = datetime.now().astimezone().tzinfo
    day_start = datetime.combine(target_date, datetime.min.time(), tzinfo=local_tz)
    day_end = day_start + timedelta(days=1)

    events_result = service.events().list(
        calendarId="primary",
        timeMin=day_start.isoformat(),
        timeMax=day_end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=20,
    ).execute()

    raw_events = events_result.get("items", [])

    events = []
    for e in raw_events:
        start = e.get("start", {})
        end = e.get("end", {})

        # Handle all-day vs timed events
        start_time = start.get("dateTime") or start.get("date", "")
        end_time = end.get("dateTime") or end.get("date", "")

        attendees = [
            {
                "name": a.get("displayName", ""),
                "email": a.get("email", ""),
                "organizer": a.get("organizer", False),
                "self": a.get("self", False),
            }
            for a in e.get("attendees", [])
        ]

        events.append({
            "id": e.get("id", ""),
            "title": e.get("summary", "(No title)"),
            "start": start_time,
            "end": end_time,
            "description": e.get("description", ""),
            "location": e.get("location", ""),
            "meet_link": e.get("hangoutLink", ""),
            "attendees": attendees,
            "attendee_count": len(attendees),
            "organizer": e.get("organizer", {}).get("email", ""),
            "status": e.get("status", "confirmed"),
            "all_day": "date" in start and "dateTime" not in start,
        })

    return events


def main():
    parser = argparse.ArgumentParser(description="Fetch Google Calendar events for meeting prep")
    parser.add_argument("--setup", action="store_true", help="Print Google OAuth URL (no browser needed)")
    parser.add_argument("--auth-code", type=str, default="", help="Exchange auth code for token after OAuth")
    parser.add_argument("--days", type=int, default=1, help="Days from today to look ahead (default: 1 = tomorrow)")
    parser.add_argument("--date", type=str, default="", help="Specific date to fetch (YYYY-MM-DD)")
    args = parser.parse_args()

    if args.setup:
        authenticate(setup_mode=True)
        return

    if args.auth_code:
        authenticate(auth_code=args.auth_code)
        return

    # Determine target date
    if args.date:
        try:
            target_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            print(json.dumps({"error": "invalid_date", "message": f"Invalid date format: {args.date}. Use YYYY-MM-DD."}))
            sys.exit(1)
    else:
        target_date = (datetime.now() + timedelta(days=args.days)).date()

    try:
        events = fetch_events(target_date)
        output = {
            "date": target_date.isoformat(),
            "day_label": "tomorrow" if args.days == 1 and not args.date else target_date.strftime("%A, %B %d"),
            "event_count": len(events),
            "events": events,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))

    except Exception as e:
        print(json.dumps({
            "error": "fetch_failed",
            "message": str(e),
        }))
        sys.exit(1)


if __name__ == "__main__":
    main()