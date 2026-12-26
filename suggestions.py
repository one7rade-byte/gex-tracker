"""
suggestions.py
──────────────
Open suggestions for Simon, shown in the daily report (email, which the GEX
review channel reads) and in Telegram.

Source: suggestions.json, a list of items:
  {"id", "added", "title", "why", "evidence", "checked", "status"}
status: "awaiting_ok" (shown daily), "done" (shown for 7 days as a change),
"todo" (approved work not done yet; shown as a one-line list), "declined" (hidden).

Telegram: the main TELEGRAM_CHAT_ID is the public "one7rade Market Daily"
channel, and suggestions are personal portfolio/rule items, so they are sent
ONLY to TELEGRAM_PRIVATE_CHAT_ID (a private chat with the bot) when that
secret is set. They are never added to the public summary.
"""
import json
import os
from datetime import date, timedelta

PATH = "suggestions.json"


def _all():
    try:
        with open(PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, ValueError):
        return []


def open_items():
    return [s for s in _all() if s.get("status") == "awaiting_ok"]


def recent_changes(days=7):
    cut = (date.today() - timedelta(days=days)).isoformat()
    return [s for s in _all() if s.get("status") == "done" and s.get("done", "") >= cut]


def todo_items():
    return [s for s in _all() if s.get("status") == "todo"]


def email_section():
    items, done, todo = open_items(), recent_changes(), todo_items()
    out = []
    if done:
        out += ["", "|", f"|  CHANGED THIS WEEK ({len(done)})"]
        out += [f"|  [{s['id']}] {s.get('change') or s['title']}" for s in done]
    if todo:
        out += ["|", f"|  NEXT FIXES ({len(todo)}): " + "; ".join(f"[{s['id']}] {s['title']}" for s in todo)]
    if not items:
        return "\n".join(out)
    out += ["", "|", f"|  SUGGESTIONS AWAITING YOUR OK ({len(items)})"]
    for s in items:
        out.append(f"|  [{s['id']}] {s['title']}")
        out.append(f"|      Why: {s['why']}")
        out.append(f"|      Evidence: {s['evidence']}")
        out.append(f"|      Checked: {s['checked']}")
    out.append("|  Reply in Claude to approve or decline; nothing changes until you do.")
    return "\n".join(out)


def telegram_text():
    items, done = open_items(), recent_changes()
    lines = []
    if done:
        lines.append(f"Changed this week ({len(done)})\n" + "\n".join(f"[{s['id']}] {s.get('change') or s['title']}" for s in done))
    if not items:
        return "\n\n".join(lines)
    lines.append(f"Suggestions awaiting your OK ({len(items)})")
    for s in items:
        lines.append(f"[{s['id']}] {s['title']}\nWhy: {s['why']}\nEvidence: {s['evidence']}")
    lines.append("Nothing changes until you approve it.")
    return "\n\n".join(lines)


def send_private(send_fn):
    """send_fn(text, chat_id) -> bool. Sends only to the private chat."""
    chat = os.environ.get("TELEGRAM_PRIVATE_CHAT_ID", "")
    text = telegram_text()
    if not chat or not text:
        print("  (suggestions: no private chat set or nothing open; skipped)")
        return False
    return send_fn(text, chat)  # plain text: item text can hold _ and * characters
