#!/usr/bin/env python3
"""Refresh the publication list in the organization profile from GitHub Pages."""

from datetime import date
from html import escape
import json
from pathlib import Path
import re
from urllib.request import urlopen


CATALOGUE = "https://msca-dn-digital-finance.github.io/Publications/"
PROFILE = Path(__file__).resolve().parents[1] / "profile" / "README.md"
START = "<!-- recent-publications:start -->"
END = "<!-- recent-publications:end -->"
TYPES = {
    "journal-article": "Journal article",
    "conference-paper": "Conference paper",
    "preprint": "Preprint",
    "book-chapter": "Book chapter",
    "other": "Research output",
}


def recent_publications(records):
    if not records:
        raise ValueError("The publication catalogue is empty")

    dated_records = []
    for record in records:
        record_id = record["id"]
        title = " ".join(record["title"].split())
        if not title or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", record_id):
            raise ValueError(f"Invalid publication record {record_id!r}")

        published = record.get("publication_date") or record["year"]
        if not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", published):
            raise ValueError(f"Invalid publication date for {record_id}")
        sort_date = date.fromisoformat((published + "-01-01")[:10])
        label = TYPES[record["type"]]
        link_text = re.sub(r"([\\`*_[\]~])", r"\\\1", escape(title, quote=False))
        link = f"{CATALOGUE}#paper-{record_id}"
        line = f"- [{link_text}]({link}) · {label} · {published}"
        dated_records.append((sort_date, title.casefold(), record_id, line))

    dated_records.sort(key=lambda entry: (-entry[0].toordinal(), entry[1], entry[2]))
    return "\n".join(entry[3] for entry in dated_records[:5])


def update_profile(profile, publications):
    if profile.count(START) != 1 or profile.count(END) != 1 or profile.index(START) > profile.index(END):
        raise ValueError("Expected one pair of publication markers in the profile")

    before, _, after_start = profile.partition(START)
    _, _, after = after_start.partition(END)
    return f"{before}{START}\n\n{publications}\n\n{END}{after}"


if __name__ == "__main__":
    with urlopen(CATALOGUE + "data/research.json", timeout=30) as response:
        catalogue = json.load(response)
    existing = PROFILE.read_text(encoding="utf-8")
    updated = update_profile(existing, recent_publications(catalogue["publications"]))
    if updated != existing:
        PROFILE.write_text(updated, encoding="utf-8")
