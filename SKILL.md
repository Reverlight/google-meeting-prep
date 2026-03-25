---
name: meeting_prep
description: Fetches tomorrow's Google Calendar events and prepares a meeting briefing with attendees, agenda, and prep suggestions. Use when the user asks about tomorrow's meetings, daily prep, calendar briefing, or says things like "prepare me for tomorrow", "what do I have tomorrow", "meeting prep", "briefing for today".
---

# Meeting Prep

IMPORTANT: Use only the exec tool. Never use sessions or sub-agents.

## Procedure

1. Call exec with command: `/home/dashrs/.openclaw/workspace/skills/meeting-prep/scripts/fetch_calendar.py`
2. If output contains `auth_url`:
   - Send the URL to the user: "Please open this link to authenticate with Google Calendar: <auth_url>"
   - Wait for the user to paste back the auth code
   - Call exec with: `/home/dashrs/.openclaw/workspace/skills/meeting-prep/scripts/fetch_calendar.py --auth-code USER_CODE`
3. Parse the JSON output and for each meeting output:
   - Time & title
   - Attendees
   - 2-3 prep suggestions
4. If no events: "No meetings tomorrow 🎉"

## Output Format

Format each meeting as a separate block like this:

---
**[Meeting Title]**
🕐 [Time] · [Attendees]

**Prep:**
- [prep suggestion 1]
- [prep suggestion 2]
- [prep suggestion 3]
---

Rules:
- Never put prep on the same line as the meeting title or time
- Each prep item must be on its own bullet line
- Always add a divider (---) between meetings
- If there is only one attendee or no attendees, skip the attendees line
- Keep prep suggestions short and actionable (max 10 words each)