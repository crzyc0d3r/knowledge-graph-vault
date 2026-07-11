"""Backlink traversal over the vault.

The vault has no separate graph database -- the graph *is* the set of
Markdown files and their `## Backlinks` sections. Traversal just means
reading an entity file and following the refs it points at.
"""
from __future__ import annotations

from typing import Optional

from vault.entities import EntityFile, EntityRef
from vault.store import VaultStore


def backlinks_of(store: VaultStore, ref: EntityRef) -> list:
    """Direct (1-hop) neighbors of an entity."""
    entity = store.read_entity(ref)
    if entity is None:
        return []
    return sorted(entity.backlinks, key=lambda r: (r.type.value, r.name))


def neighborhood(store: VaultStore, ref: EntityRef, log_limit: Optional[int] = 3) -> dict:
    """The entity itself plus its 1-hop neighbors, each with recent log
    entries -- exactly the shape a "prep me for my meeting with X" style
    query needs: who X is, what's been happening with them, and what's
    connected.
    """
    center = store.read_entity(ref)
    if center is None:
        return {"center": None, "neighbors": []}

    neighbors = []
    for neighbor_ref in backlinks_of(store, ref):
        neighbor_entity = store.read_entity(neighbor_ref)
        if neighbor_entity is not None:
            neighbors.append((neighbor_ref, neighbor_entity.recent_log(log_limit)))

    return {"center": center, "neighbors": neighbors}
