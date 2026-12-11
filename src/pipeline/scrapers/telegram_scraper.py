"""
Scrapes message history from PUBLIC Telegram channels using Telethon.

Public channels only - never joins private groups or channels requiring an
invite. Requires TELEGRAM_API_ID and TELEGRAM_API_HASH in .env.

First run will prompt for your phone number + a login code sent to your
Telegram app (one-time only - after that, Telethon saves a session file
locally so you won't be asked again).

Usage:
    python telegram_scraper.py forexbullstrade moneypads
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from telethon.errors import ChannelPrivateError, UsernameNotOccupiedError
from telethon.sync import TelegramClient

sys.path.insert(0, str(Path(__file__).parent))
from _base import make_record, save_records  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

API_ID = os.getenv("TELEGRAM_API_ID")
API_HASH = os.getenv("TELEGRAM_API_HASH")
SOURCE_NAME = "telegram"

if not API_ID or not API_HASH:
    print("ERROR: TELEGRAM_API_ID / TELEGRAM_API_HASH not found in .env")
    print("Check my.telegram.org setup and your .env file.")
    sys.exit(1)


def scrape_channel(client, channel_username: str, limit: int = 200) -> list[dict]:
    records = []
    try:
        entity = client.get_entity(channel_username)
    except (ChannelPrivateError, ValueError):
        print(
            f"  -> Cannot access @{channel_username} (private, or username not found) - skipping"
        )
        return records
    except UsernameNotOccupiedError:
        print(f"  -> @{channel_username} does not exist - skipping")
        return records

    for message in client.iter_messages(entity, limit=limit):
        if not message.text or len(message.text.strip()) < 20:
            continue
        records.append(
            make_record(
                text=message.text,
                source=SOURCE_NAME,
                url=f"https://t.me/{channel_username}/{message.id}",
                meta={"channel": channel_username, "date": str(message.date)},
            )
        )
    return records


def main():
    channels = sys.argv[1:]
    if not channels:
        print(
            "Usage: python telegram_scraper.py CHANNEL_USERNAME [CHANNEL_USERNAME ...]"
        )
        sys.exit(1)

    with TelegramClient("scam_detector_session", API_ID, API_HASH) as client:
        all_records = []
        for i, channel in enumerate(channels):
            print(f"[{SOURCE_NAME}] ({i+1}/{len(channels)}) fetching @{channel}")
            recs = scrape_channel(client, channel)
            print(f"  -> {len(recs)} messages extracted")
            all_records.extend(recs)

        save_records(all_records, SOURCE_NAME)


if __name__ == "__main__":
    main()
