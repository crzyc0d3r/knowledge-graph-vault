from vault.entities import EntityRef, EntityType
from vault.graph import backlinks_of, neighborhood
from vault.ingest import SourceRecord, ingest_record
from vault.store import VaultStore


def _seeded_store(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()
    ingest_record(
        store,
        SourceRecord(
            id="cal-001", type="calendar_event", date="2026-06-01",
            summary="Intro call.", people=["Sarah Chen"],
            organizations=["Acme Ventures"], projects=["Series B"],
        ),
    )
    ingest_record(
        store,
        SourceRecord(
            id="meet-002", type="meeting_transcript", date="2026-06-18",
            summary="Kickoff meeting.", people=["Sarah Chen", "Marcus Lee"],
            organizations=["Acme Ventures"], projects=["Series B"],
        ),
    )
    return store


def test_backlinks_of_returns_one_hop_neighbors(tmp_path):
    store = _seeded_store(tmp_path)
    refs = backlinks_of(store, EntityRef(EntityType.PERSON, "Sarah Chen"))
    names = {r.name for r in refs}
    assert names == {"Acme Ventures", "Series B", "Marcus Lee"}


def test_backlinks_of_unknown_entity_is_empty(tmp_path):
    store = _seeded_store(tmp_path)
    refs = backlinks_of(store, EntityRef(EntityType.PERSON, "Nobody"))
    assert refs == []


def test_neighborhood_includes_center_and_neighbor_logs(tmp_path):
    store = _seeded_store(tmp_path)
    result = neighborhood(store, EntityRef(EntityType.PERSON, "Sarah Chen"))
    assert result["center"].ref.name == "Sarah Chen"
    neighbor_names = {ref.name for ref, _log in result["neighbors"]}
    assert "Marcus Lee" in neighbor_names
    marcus_log = next(log for ref, log in result["neighbors"] if ref.name == "Marcus Lee")
    assert len(marcus_log) == 1
