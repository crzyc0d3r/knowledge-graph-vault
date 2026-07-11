"""Compiles a "prep me for my meeting with X" style brief.

This is the query-side payoff of the whole design: because ingest already
did the work of linking entities together, answering "what do I need to
know about X" is just reading X's file and one hop of its backlinks --
no re-scanning of raw source data at query time.
"""
from __future__ import annotations

from vault.entities import EntityRef, EntityType
from vault.graph import neighborhood
from vault.store import VaultStore

LOG_LINES_PER_NEIGHBOR = 3
OWN_LOG_LINES = 5


def build_brief(store: VaultStore, name: str, entity_type: EntityType = EntityType.PERSON) -> str:
    ref = EntityRef(entity_type, name)
    result = neighborhood(store, ref, log_limit=LOG_LINES_PER_NEIGHBOR)
    center = result["center"]

    if center is None:
        return f"No entity found for {entity_type.value}:{name}. Has it been ingested yet?"

    lines = [f"# Brief: {center.ref.name}", ""]

    if center.meta:
        for key, value in sorted(center.meta.items()):
            lines.append(f"**{key.replace('_', ' ').title()}:** {value}")
        lines.append("")

    lines.append("## Recent interactions")
    recent = center.recent_log(OWN_LOG_LINES)
    if recent:
        for entry in recent:
            lines.append(f"- {entry.date} ({entry.source_type}): {entry.text}")
    else:
        lines.append("_(no interactions logged yet)_")
    lines.append("")

    open_items = [
        (entry.date, item)
        for entry in center.log
        for item in _extract_action_items(entry.text)
    ]
    lines.append("## Open items")
    if open_items:
        for entry_date, item in open_items:
            lines.append(f"- [ ] {item} (from {entry_date})")
    else:
        lines.append("_(none outstanding)_")
    lines.append("")

    lines.append("## Related")
    if result["neighbors"]:
        for neighbor_ref, neighbor_log in result["neighbors"]:
            lines.append(f"- {neighbor_ref.wikilink} ({neighbor_ref.type.value})")
            for entry in neighbor_log:
                lines.append(f"  - {entry.date}: {entry.text}")
    else:
        lines.append("_(nothing linked yet)_")

    return "\n".join(lines) + "\n"


def _extract_action_items(log_text: str) -> list:
    marker = "Action items:"
    if marker not in log_text:
        return []
    tail = log_text.split(marker, 1)[1].strip()
    tail = tail[:-1] if tail.endswith(".") else tail
    return [item.strip() for item in tail.split(";") if item.strip()]
