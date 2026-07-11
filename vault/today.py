"""Builds Today.md: a rolling, pre-compiled digest of recent activity.

The point of this file is that an agent (or a person) reading the vault
should never have to re-scan every entity file to find out what's
recent -- Today.md is a materialized view, rebuilt from the append-only
ledger, that answers "what happened lately" in one read.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from vault.entities import EntityType
from vault.store import VaultStore

DEFAULT_WINDOW_DAYS = 7


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def rebuild_today(store: VaultStore, days: int = DEFAULT_WINDOW_DAYS, as_of: date | None = None) -> str:
    as_of = as_of or date.today()
    cutoff = as_of - timedelta(days=days)

    records = [r for r in store.read_ledger() if _parse_date(r["date"]) >= cutoff]
    records.sort(key=lambda r: r["date"], reverse=True)

    lines = [f"# Today ({as_of.isoformat()})", "", f"_Rolling {days}-day digest, rebuilt from the ledger._", ""]

    if not records:
        lines.append("_No activity in this window yet._")
    else:
        current_day = None
        for record in records:
            if record["date"] != current_day:
                current_day = record["date"]
                lines.append(f"## {current_day}")
            entity_links = ", ".join(
                f"[[{e['name']}]]" for e in record["entities"] if e["type"] in (EntityType.PERSON.value, EntityType.PROJECT.value)
            ) or ", ".join(f"[[{e['name']}]]" for e in record["entities"])
            lines.append(f"- ({record['type']}) {record['summary']} -- {entity_links}")
            for item in record.get("action_items", []):
                lines.append(f"  - [ ] {item}")

    content = "\n".join(lines) + "\n"
    store.write_today(content)
    return content
