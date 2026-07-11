"""Filesystem access layer: the vault is a plain directory of Markdown
files plus a small append-only ledger, so every part of it is human
readable with no database involved.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator, Optional

from vault.entities import ENTITY_DIRS, EntityFile, EntityRef

LEDGER_FILENAME = "_ledger.jsonl"
TODAY_FILENAME = "Today.md"


class VaultStore:
    """All reads/writes to a single vault directory go through here."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    # -- structure -------------------------------------------------

    def ensure_dirs(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        for subdir in ENTITY_DIRS.values():
            (self.root / subdir).mkdir(parents=True, exist_ok=True)

    # -- entities ----------------------------------------------------

    def entity_path(self, ref: EntityRef) -> Path:
        return self.root / ref.relative_path

    def read_entity(self, ref: EntityRef) -> Optional[EntityFile]:
        path = self.entity_path(ref)
        if not path.exists():
            return None
        return EntityFile.from_markdown(ref, path.read_text(encoding="utf-8"))

    def write_entity(self, entity: EntityFile) -> None:
        path = self.entity_path(entity.ref)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(entity.to_markdown(), encoding="utf-8")

    def all_entity_refs(self) -> Iterator[EntityRef]:
        for entity_type, subdir in ENTITY_DIRS.items():
            folder = self.root / subdir
            if not folder.exists():
                continue
            for path in sorted(folder.glob("*.md")):
                # Recover the display name from the file's own heading
                # rather than the slug, so spacing/casing survives.
                first_line = path.read_text(encoding="utf-8").splitlines()[0]
                name = first_line.lstrip("#").strip() if first_line.startswith("#") else path.stem
                yield EntityRef(entity_type, name)

    # -- ledger (append-only ingest history, used to rebuild Today.md) --

    def append_ledger(self, record: dict) -> None:
        path = self.root / LEDGER_FILENAME
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")

    def read_ledger(self) -> list:
        path = self.root / LEDGER_FILENAME
        if not path.exists():
            return []
        records = []
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records

    # -- Today.md ------------------------------------------------------

    def write_today(self, content: str) -> None:
        (self.root / TODAY_FILENAME).write_text(content, encoding="utf-8")

    def read_today(self) -> str:
        path = self.root / TODAY_FILENAME
        return path.read_text(encoding="utf-8") if path.exists() else ""
