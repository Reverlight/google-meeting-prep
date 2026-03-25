# meeting-prep skill

Prepares you for tomorrow's meetings by fetching Google Calendar events and generating an actionable briefing. Learns your preferences over time.

## Requirements

- `uv` — [install here](https://astral.sh/uv) or `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Python deps are handled automatically by `uv` on first run — no manual pip install needed

## Setup

### 1. Get Google Calendar API credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Create a new project (or select existing)
3. Enable the **Google Calendar API**
4. Create **OAuth 2.0 Client ID** → Desktop application
5. Download the JSON — either:
   - Save as `credentials.json` in this skill folder, **OR**
   - Copy the `client_id` and `client_secret` values

### 2. Add credentials to OpenClaw config

In `~/.openclaw/openclaw.json`:

```json
{
  "skills": {
    "entries": {
      "meeting_prep": {
        "enabled": true,
        "env": {
          "GOOGLE_CLIENT_ID": "your-client-id.apps.googleusercontent.com",
          "GOOGLE_CLIENT_SECRET": "your-client-secret"
        }
      }
    }
  }
}
```

### 3. Authenticate once

```bash
~/.openclaw/workspace/skills/meeting-prep/scripts/fetch_calendar.py --setup
```

`uv` installs dependencies automatically on first run, then opens a browser for Google OAuth. Sign in and grant calendar read access. Token saved locally — won't need to repeat this.

### 4. Install the skill

```bash
# Per-agent (workspace only)
cp -r . ~/.openclaw/workspace/skills/meeting-prep

# Shared across all agents
cp -r . ~/.openclaw/skills/meeting-prep
```

Then restart:
```bash
openclaw gateway restart
```

---

## Usage

Just ask OpenClaw:

- "Prepare me for tomorrow's meetings"
- "What's on my calendar tomorrow?"
- "Give me a meeting briefing"
- "Meeting prep for Friday"

---

## User preferences

After your first briefing, OpenClaw asks if you want to save preferences. If yes, it writes `user_preferences.json`. You can also edit it manually:

```json
{
  "detail_level": "detailed",
  "format": "bullets",
  "focus_areas": ["action items", "questions"],
  "tone": "professional",
  "extra_notes": "I'm usually the host, keep intros brief"
}
```

| Field | Options |
|---|---|
| `detail_level` | `brief` / `detailed` / `full` |
| `format` | `bullets` / `prose` |
| `focus_areas` | `action items`, `questions`, `attendee context`, `agenda` |
| `tone` | `professional` / `casual` |
| `extra_notes` | any freeform context |

---

## File structure

```
meeting-prep/
├── SKILL.md                  ← OpenClaw skill definition
├── README.md                 ← this file
├── scripts/
│   └── fetch_calendar.py     ← self-contained script (uv manages deps)
├── credentials.json          ← optional: place OAuth credentials here
├── token.json                ← auto-created after --setup (do not commit)
└── user_preferences.json     ← auto-created after first preference save
```
