"""
market_calendar.py
──────────────────
S3 (approved 2026-12-25): skip the daily pull on market holidays and weekends.
The logs had stale rows for 2026-06-19, 07-03, 09-07 and 11-26 (each repeating
the prior day), which shifted every "N trading days later" calculation.

Prints holiday=true/false and writes it to $GITHUB_OUTPUT for gex_daily.yml.
NYSE full-day closures; extend the table each December. A year missing from
the table is treated as open (with a warning) so the pull never silently stops.
"""
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

NYSE_CLOSED = {
    2026: ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
           "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"],
    2027: ["2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
           "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"],
}


def is_closed(day):
    if day.weekday() >= 5:
        return True, "weekend"
    table = NYSE_CLOSED.get(day.year)
    if table is None:
        print(f"  WARNING: no NYSE holiday table for {day.year}; treating {day} as open. Extend market_calendar.py.")
        return False, ""
    return (day.isoformat() in table), "NYSE holiday"


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    day = datetime.fromisoformat(arg).date() if arg else datetime.now(ZoneInfo("America/New_York")).date()
    closed, why = is_closed(day)
    print(f"  {day}: {'closed (' + why + ')' if closed else 'open'}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"holiday={'true' if closed else 'false'}\n")


if __name__ == "__main__":
    main()
