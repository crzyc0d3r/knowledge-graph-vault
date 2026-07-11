"""Turns a raw source record (an email, calendar event, or meeting
transcript) into updates against the entity vault.

This is the piece that makes the vault a knowledge *graph* rather than a
wiki: a single record almost always touches several entities at once
(a person, their org, the project being discussed), and every one of
those entities gets both a new log line *and* a backlink to the others
mentioned alongside it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from vault.entities import EntityFile, EntityRef, EntityType, LogEntry
from vault.store import VaultStore

SOURCE_TYPES = {"email", "calendar_event", "meeting_transcript"}


@dataclass
class SourceRecord:
    """A single normalized event from an upstream source.

    In a real deployment this is what a Gmail/Calendar/meeting-notes
    connector would produce. Here it's a plain dataclass so the ingest
    pipeline can be exercised with no external services at all.
    """

    id: str
    type: str
    date: str  # ISO date, e.g. "2026-01-04"
    summary: str
    people: list = field(default_factory=list)
    organizations: list = field(default_factory=list)
    projects: list = field(default_factory=list)
    topics: list = field(default_factory=list)
    action_items: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)  # per-person meta, e.g. {"Sarah Chen": {"role": "..."}}

    def __post_init__(self) -> None:
        if self.type not in SOURCE_TYPES:
            raise ValueError(f"Unknown source type: {self.type!r} (expected one of {SOURCE_TYPES})")

    def entity_refs(self) -> list:
        refs = []
        refs += [EntityRef(EntityType.PERSON, n) for n in self.people]
        refs += [EntityRef(EntityType.ORGANIZATION, n) for n in self.organizations]
        refs += [EntityRef(EntityType.PROJECT, n) for n in self.projects]
        refs += [EntityRef(EntityType.TOPIC, n) for n in self.topics]
        return refs


def _log_text(record: SourceRecord) -> str:
    text = record.summary
    if record.action_items:
        items = "; ".join(record.action_items)
        text = f"{text} Action items: {items}."
    return text


def ingest_record(store: VaultStore, record: SourceRecord) -> list:
    """Apply one record to the vault. Returns the list of entities touched.

    Re-ingesting the same record id is safe and idempotent: `EntityFile`
    de-dupes log lines by `record_id`, so replaying a source (or ingesting
    a `Today.md` rebuild that reads the ledger back) never produces
    duplicate history.
    """
    refs = record.entity_refs()
    touched = []

    for ref in refs:
        entity = store.read_entity(ref) or EntityFile(ref=ref, created=record.date)
        entity.add_log_entry(LogEntry(record.date, record.id, record.type, _log_text(record)))
        for other in refs:
            if other != ref:
                entity.add_backlink(other)
        if ref.name in record.meta:
            entity.merge_meta(record.meta[ref.name])
        store.write_entity(entity)
        touched.append(ref)

    store.append_ledger(
        {
            "id": record.id,
            "type": record.type,
            "date": record.date,
            "summary": record.summary,
            "action_items": record.action_items,
            "entities": [{"type": r.type.value, "name": r.name} for r in refs],
        }
    )
    return touched


def ingest_all(store: VaultStore, records: list) -> None:
    store.ensure_dirs()
    for record in records:
        ingest_record(store, record)
