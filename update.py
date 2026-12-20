import json
import os
import random
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

API_URL = "https://zenquotes.io/api/random"

DATA_FILE = Path("site/data/quotes.json")

SRI_LANKA = ZoneInfo("Asia/Colombo")


def next_update_date(history):
    """Use the saved schedule, with a one-day gap for older entries."""
    if not history:
        return date.min
    latest = max(history, key=lambda item: item["date"])
    if "next_update" in latest:
        return date.fromisoformat(latest["next_update"])
    return date.fromisoformat(latest["date"]) + timedelta(days=2)


def has_commit_today(now):
    """Check GitHub-visible commit contributions since local midnight."""
    token = os.environ.get("GH_TOKEN")
    username = os.environ.get("GH_USERNAME")
    if not token or not username:
        raise RuntimeError("GH_TOKEN and GH_USERNAME are required to check activity.")

    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
        }
      }
    }
    """
    payload = {
        "query": query,
        "variables": {
            "login": username,
            "from": now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(),
            "to": now.isoformat(),
        },
    }
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "DailyDevJournal/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub activity check failed; no quote will be added.")
    count = result["data"]["user"]["contributionsCollection"]["totalCommitContributions"]
    if type(count) is not int or count < 0:
        raise ValueError("Invalid GitHub contribution count")
    return count > 0


def fetch_quote():
    """Fetch a random quote from ZenQuotes."""

    request = urllib.request.Request(
        API_URL,
        headers={
            "User-Agent": "DailyDevJournal/1.0"
        }
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    if not isinstance(data, list) or not data:
        raise ValueError("Invalid API response")

    quote = data[0].get("q", "").strip()
    author = data[0].get("a", "").strip()

    if not quote or not author:
        raise ValueError("Quote or author is missing")

    return {
        "quote": quote,
        "author": author
    }


def load_history():
    """Load existing quote history."""

    if not DATA_FILE.exists():
        return []

    with DATA_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_history(history):
    """Save quote history."""

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(history, file, indent=2, ensure_ascii=False)


def main():
    now = datetime.now(SRI_LANKA)
    today = now.date().isoformat()

    history = load_history()

    # Avoid multiple entries on the same day.
    if any(item["date"] == today for item in history):
        print("Today's quote already exists.")
        return

    due = next_update_date(history)
    if now.date() < due:
        print(f"Taking a break. Next eligible date: {due}")
        return

    if has_commit_today(now):
        print("GitHub commits already exist today. Checking again tomorrow.")
        return

    quote = fetch_quote()

    entry = {
        "date": today,
        "quote": quote["quote"],
        "author": quote["author"],
        "next_update": (now.date() + timedelta(days=random.randint(1, 3) + 1)).isoformat(),
    }

    history.append(entry)

    history.sort(key=lambda item: item["date"], reverse=True)

    save_history(history)

    print(f"Successfully saved quote for {today}")
    print(quote["quote"])
    print(f"Author: {quote['author']}")


if __name__ == "__main__":
    main()
