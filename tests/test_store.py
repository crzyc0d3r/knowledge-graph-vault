from vault.entities import EntityFile, EntityRef, EntityType, LogEntry
from vault.store import ENTITY_DIRS, VaultStore


def test_ensure_dirs_creates_all_entity_folders(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()
    for subdir in ENTITY_DIRS.values():
        assert (tmp_path / "vault" / subdir).is_dir()


def test_write_then_read_entity_round_trips(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()

    ref = EntityRef(EntityType.PERSON, "Sarah Chen")
    entity = EntityFile(ref=ref, created="2026-06-01", meta={"role": "VP Partnerships"})
    entity.add_log_entry(LogEntry("2026-06-01", "cal-001", "calendar_event", "Intro call."))
    entity.add_backlink(EntityRef(EntityType.ORGANIZATION, "Acme Ventures"))
    store.write_entity(entity)

    loaded = store.read_entity(ref)
    assert loaded is not None
    assert loaded.created == "2026-06-01"
    assert loaded.meta["role"] == "VP Partnerships"
    assert len(loaded.log) == 1
    assert loaded.log[0].text == "Intro call."
    assert EntityRef(EntityType.ORGANIZATION, "Acme Ventures") in loaded.backlinks


def test_read_entity_missing_returns_none(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()
    assert store.read_entity(EntityRef(EntityType.PERSON, "Nobody")) is None


def test_ledger_append_and_read(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()
    store.append_ledger({"id": "a", "date": "2026-01-01"})
    store.append_ledger({"id": "b", "date": "2026-01-02"})
    records = store.read_ledger()
    assert [r["id"] for r in records] == ["a", "b"]
