from query.brief import build_brief
from vault.entities import EntityType
from vault.ingest import ingest_all
from vault.store import VaultStore
from vault.today import rebuild_today
from sources.mock_sources import sample_records


def _demo_store(tmp_path):
    store = VaultStore(tmp_path / "vault")
    ingest_all(store, sample_records())
    return store


def test_build_brief_includes_role_and_related_entities(tmp_path):
    store = _demo_store(tmp_path)
    brief = build_brief(store, "Sarah Chen", EntityType.PERSON)

    assert "Sarah Chen" in brief
    assert "VP Partnerships" in brief
    assert "[[Acme Ventures]]" in brief
    assert "[[Series B]]" in brief


def test_build_brief_surfaces_open_action_items(tmp_path):
    store = _demo_store(tmp_path)
    brief = build_brief(store, "Sarah Chen", EntityType.PERSON)
    assert "data-room checklist" in brief


def test_build_brief_unknown_entity(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure_dirs()
    brief = build_brief(store, "Nobody", EntityType.PERSON)
    assert "No entity found" in brief


def test_rebuild_today_dedupes_per_record_across_entities(tmp_path):
    from datetime import date

    store = _demo_store(tmp_path)
    content = rebuild_today(store, days=60, as_of=date(2026, 7, 11))
    # The 2026-06-18 meeting touches Sarah Chen, Marcus Lee, Acme Ventures,
    # Series B, and a topic -- but should show up once, not five times.
    assert content.count("technical diligence lead") == 1
