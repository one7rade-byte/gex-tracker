"""
suggestions.py
──────────────
Open suggestions for Simon, shown in the daily report (email, which the GEX
review channel reads) and in Telegram.

Source: suggestions.json, a list of items:
  {"id", "added", "title", "why", "evidence", "checked", "status"}
status: "awaiting_ok" (shown daily), "approved", "declined", "done" (hidden).

Telegram: the main TELEGRAM_CHAT_ID is the public "one7rade Market Daily"
channel, and suggestions are personal portfolio/rule items, so they are sent
ONLY to TELEGRAM_PRIVATE_CHAT_ID (a private chat with the bot) when that
secret is set. They are never added to the public summary.
"""
import json
import os

PATH = "suggestions.json"


def open_items():
    try:
        with open(PATH, encoding="utf-8") as fh:
            items = json.load(fh)
    except (FileNotFoundError, ValueError):
        return []
    return [s for s in items if s.get("status") == "awaiting_ok"]


def email_section():
    items = open_items()
    if not items:
        return ""
    out = ["", "|", f"|  SUGGESTIONS AWAITING YOUR OK ({len(items)})"]
    for s in items:
        out.append(f"|  [{s['id']}] {s['title']}")
        out.append(f"|      Why: {s['why']}")
        out.append(f"|      Evidence: {s['evidence']}")
        out.append(f"|      Checked: {s['checked']}")
    out.append("|  Reply in Claude to approve or decline; nothing changes until you do.")
    return "\n".join(out)


def telegram_text():
    items = open_items()
    if not items:
        return ""
    lines = [f"*Suggestions awaiting your OK ({len(items)})*"]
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
    return send_fn(text, chat)
