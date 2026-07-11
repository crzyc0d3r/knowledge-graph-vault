from vault.entities import EntityRef, EntityType
from vault.ingest import SourceRecord, ingest_record
from vault.store import VaultStore


def _store(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()
    return store


def test_ingest_creates_entities_and_symmetric_backlinks(tmp_path):
    store = _store(tmp_path)
    record = SourceRecord(
        id="cal-001",
        type="calendar_event",
        date="2026-06-01",
        summary="Intro call.",
        people=["Sarah Chen"],
        organizations=["Acme Ventures"],
        projects=["Series B"],
    )
    ingest_record(store, record)

    sarah = store.read_entity(EntityRef(EntityType.PERSON, "Sarah Chen"))
    acme = store.read_entity(EntityRef(EntityType.ORGANIZATION, "Acme Ventures"))
    series_b = store.read_entity(EntityRef(EntityType.PROJECT, "Series B"))

    assert sarah is not None and acme is not None and series_b is not None
    assert EntityRef(EntityType.ORGANIZATION, "Acme Ventures") in sarah.backlinks
    assert EntityRef(EntityType.PROJECT, "Series B") in sarah.backlinks
    assert EntityRef(EntityType.PERSON, "Sarah Chen") in acme.backlinks
    assert EntityRef(EntityType.PERSON, "Sarah Chen") in series_b.backlinks


def test_second_mention_extends_the_same_file_not_a_new_one(tmp_path):
    store = _store(tmp_path)
    first = SourceRecord(
        id="cal-001", type="calendar_event", date="2026-06-01",
        summary="Intro call.", people=["Sarah Chen"],
    )
    second = SourceRecord(
        id="email-002", type="email", date="2026-06-05",
        summary="Follow-up email.", people=["Sarah Chen"],
    )
    ingest_record(store, first)
    ingest_record(store, second)

    ref = EntityRef(EntityType.PERSON, "Sarah Chen")
    entity = store.read_entity(ref)

    assert entity.created == "2026-06-01"  # first-seen date preserved
    assert len(entity.log) == 2
    assert {e.record_id for e in entity.log} == {"cal-001", "email-002"}
    # exactly one file on disk for this person, not two
    assert len(list((tmp_path / "vault" / "People").glob("*.md"))) == 1


def test_reingesting_same_record_is_idempotent(tmp_path):
    store = _store(tmp_path)
    record = SourceRecord(
        id="cal-001", type="calendar_event", date="2026-06-01",
        summary="Intro call.", people=["Sarah Chen"],
    )
    ingest_record(store, record)
    ingest_record(store, record)

    entity = store.read_entity(EntityRef(EntityType.PERSON, "Sarah Chen"))
    assert len(entity.log) == 1


def test_meta_first_known_value_wins(tmp_path):
    store = _store(tmp_path)
    first = SourceRecord(
        id="cal-001", type="calendar_event", date="2026-06-01",
        summary="Intro.", people=["Sarah Chen"],
        meta={"Sarah Chen": {"role": "VP Partnerships"}},
    )
    second = SourceRecord(
        id="email-002", type="email", date="2026-06-05",
        summary="Follow up.", people=["Sarah Chen"],
        meta={"Sarah Chen": {"role": "Someone Else's Guess"}},
    )
    ingest_record(store, first)
    ingest_record(store, second)

    entity = store.read_entity(EntityRef(EntityType.PERSON, "Sarah Chen"))
    assert entity.meta["role"] == "VP Partnerships"
