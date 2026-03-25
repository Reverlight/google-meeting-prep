---
name: meeting_prep
description: Fetches tomorrow's Google Calendar events and prepares a meeting briefing with attendees, agenda, and prep suggestions. Use when the user asks about tomorrow's meetings, daily prep, calendar briefing, or says things like "prepare me for tomorrow", "what do I have tomorrow", "meeting prep", "briefing for today".
---

# Meeting Prep

IMPORTANT: Use only the exec tool. Never use sessions or sub-agents.

## Procedure

1. Call exec with command: `{baseDir}/scripts/fetch_calendar.py`
2. If auth error, call exec with: `{baseDir}/scripts/fetch_calendar.py --setup`
3. Parse the JSON output and for each meeting output:
   - Time & title
   - Attendees
   - 2-3 prep suggestions
4. If no events: "No meetings tomorrow 🎉"

## Preferences

After briefing ask: "Save your preferences for next time? (yes/no)"

If yes, write to `{baseDir}/user_preferences.json`:
```json
{ "detail_level": "detailed", "format": "bullets", "tone": "professional", "extra_notes": "" }
```

