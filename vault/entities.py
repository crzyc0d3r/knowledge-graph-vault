"""Entity model: the People / Organizations / Projects / Topics that the
vault tracks, plus the on-disk Markdown representation of each one.

An entity is never overwritten -- it is loaded, extended in memory, and
written back. That is the core structural difference between this vault
and a plain wiki: the same node accumulates history instead of a new page
being generated each time the entity comes up again.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class EntityType(str, Enum):
    PERSON = "Person"
    ORGANIZATION = "Organization"
    PROJECT = "Project"
    TOPIC = "Topic"


# Directory each entity type is stored under, relative to the vault root.
ENTITY_DIRS = {
    EntityType.PERSON: "People",
    EntityType.ORGANIZATION: "Organizations",
    EntityType.PROJECT: "Projects",
    EntityType.TOPIC: "Topics",
}


def slugify(name: str) -> str:
    """Turn an entity name into a filesystem-safe, stable file stem."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip()).strip("-").lower()
    return slug or "entity"


@dataclass(frozen=True)
class EntityRef:
    """A lightweight pointer to an entity: just enough to find its file."""

    type: EntityType
    name: str

    @property
    def slug(self) -> str:
        return slugify(self.name)

    @property
    def relative_path(self) -> str:
        return f"{ENTITY_DIRS[self.type]}/{self.slug}.md"

    @property
    def wikilink(self) -> str:
        return f"[[{self.name}]]"

    def __str__(self) -> str:  # pragma: no cover - convenience only
        return f"{self.type.value}:{self.name}"


@dataclass
class LogEntry:
    """One dated line in an entity's history.

    `record_id` ties the line back to the source record that produced it,
    which is what lets Today.md later de-duplicate multiple entities that
    were all touched by the same underlying event.
    """

    date: str  # ISO date, e.g. "2026-01-04"
    record_id: str
    source_type: str  # "email" | "calendar_event" | "meeting_transcript"
    text: str


@dataclass
class EntityFile:
    """In-memory model of one entity's Markdown file."""

    ref: EntityRef
    created: str  # ISO date the entity was first seen
    meta: dict = field(default_factory=dict)  # e.g. {"role": ..., "org": ...}
    backlinks: set = field(default_factory=set)  # set[EntityRef]
    log: list = field(default_factory=list)  # list[LogEntry]

    def add_log_entry(self, entry: LogEntry) -> None:
        # Ingesting the same record twice (e.g. a re-run) must not duplicate
        # the log line -- that is what keeps re-ingestion idempotent.
        if any(e.record_id == entry.record_id for e in self.log):
            return
        self.log.append(entry)
        self.log.sort(key=lambda e: e.date)

    def add_backlink(self, other: EntityRef) -> None:
        self.backlinks.add(other)

    def merge_meta(self, new_meta: dict) -> None:
        """Fill in blanks only -- first-known value for a field wins, so an
        earlier, more specific fact isn't clobbered by a vaguer later one.
        """
        for key, value in new_meta.items():
            if value and not self.meta.get(key):
                self.meta[key] = value

    def recent_log(self, limit: Optional[int] = None) -> list:
        entries = sorted(self.log, key=lambda e: e.date, reverse=True)
        return entries[:limit] if limit else entries

    # -- Markdown (de)serialization -----------------------------------

    def to_markdown(self) -> str:
        lines = [f"# {self.ref.name}", f"*{self.ref.type.value}*", ""]
        lines.append(f"**First Seen:** {self.created}")
        for key, value in sorted(self.meta.items()):
            lines.append(f"**{key.replace('_', ' ').title()}:** {value}")
        lines.append("")
        lines.append("## Backlinks")
        if self.backlinks:
            for ref in sorted(self.backlinks, key=lambda r: (r.type.value, r.name)):
                lines.append(f"- {ref.wikilink} ({ref.type.value})")
        else:
            lines.append("_(none yet)_")
        lines.append("")
        lines.append("## Log")
        if self.log:
            for entry in sorted(self.log, key=lambda e: e.date):
                lines.append(f"- {entry.date} ({entry.source_type}) [{entry.record_id}]: {entry.text}")
        else:
            lines.append("_(no history yet)_")
        lines.append("")
        return "\n".join(lines)

    @classmethod
    def from_markdown(cls, ref: EntityRef, text: str) -> "EntityFile":
        created = ""
        meta: dict = {}
        backlinks: set = set()
        log: list = []
        section = None

        meta_line_re = re.compile(r"^\*\*(.+?):\*\*\s*(.*)$")
        backlink_re = re.compile(r"^-\s*\[\[(.+?)\]\]\s*\((.+?)\)\s*$")
        log_re = re.compile(r"^-\s*(\S+)\s*\((\w+)\)\s*\[(.+?)\]:\s*(.*)$")

        for raw_line in text.splitlines():
            line = raw_line.rstrip()
            if line.startswith("## Backlinks"):
                section = "backlinks"
                continue
            if line.startswith("## Log"):
                section = "log"
                continue

            meta_match = meta_line_re.match(line)
            if meta_match:
                label, value = meta_match.groups()
                if label == "First Seen":
                    created = value
                else:
                    meta[label.lower().replace(" ", "_")] = value
                continue

            if section == "backlinks":
                bl_match = backlink_re.match(line)
                if bl_match:
                    name, type_value = bl_match.groups()
                    backlinks.add(EntityRef(EntityType(type_value), name))
            elif section == "log":
                log_match = log_re.match(line)
                if log_match:
                    date, source_type, record_id, text_value = log_match.groups()
                    log.append(LogEntry(date, record_id, source_type, text_value))

        return cls(ref=ref, created=created or "unknown", meta=meta, backlinks=backlinks, log=log)
