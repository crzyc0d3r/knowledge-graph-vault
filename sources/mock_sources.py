"""A small, deterministic set of mock emails / calendar events / meeting
transcripts, standing in for real Gmail/Calendar/meeting-notes connectors.

The records are written so a handful of entities recur across weeks --
that's what lets the demo show the vault's key property: the *same*
entity file gets extended over time instead of a new page appearing
each time the name comes up again.
"""
from __future__ import annotations

from vault.ingest import SourceRecord


def sample_records() -> list:
    return [
        SourceRecord(
            id="cal-001",
            type="calendar_event",
            date="2026-06-01",
            summary="Intro call with Sarah Chen (Acme Ventures) about a possible Series B.",
            people=["Sarah Chen"],
            organizations=["Acme Ventures"],
            projects=["Series B"],
            meta={"Sarah Chen": {"role": "VP Partnerships", "org": "Acme Ventures"}},
        ),
        SourceRecord(
            id="email-002",
            type="email",
            date="2026-06-05",
            summary="Sarah Chen sent the standard due-diligence checklist for Series B.",
            people=["Sarah Chen"],
            organizations=["Acme Ventures"],
            projects=["Series B"],
            action_items=["Return completed data-room checklist by 2026-06-12"],
        ),
        SourceRecord(
            id="meet-003",
            type="meeting_transcript",
            date="2026-06-18",
            summary="Series B kickoff meeting; Marcus Lee (Acme Ventures) joined as technical diligence lead.",
            people=["Sarah Chen", "Marcus Lee"],
            organizations=["Acme Ventures"],
            projects=["Series B"],
            topics=["Technical Diligence"],
            meta={"Marcus Lee": {"role": "Principal", "org": "Acme Ventures"}},
        ),
        SourceRecord(
            id="email-004",
            type="email",
            date="2026-06-25",
            summary="Marcus Lee asked follow-up questions about the vault's storage architecture.",
            people=["Marcus Lee"],
            projects=["Series B"],
            topics=["Technical Diligence"],
        ),
        SourceRecord(
            id="cal-005",
            type="calendar_event",
            date="2026-07-02",
            summary="Term sheet review call with Sarah Chen.",
            people=["Sarah Chen"],
            organizations=["Acme Ventures"],
            projects=["Series B"],
            action_items=["Send redlined term sheet back to Acme Ventures"],
        ),
        SourceRecord(
            id="meet-006",
            type="meeting_transcript",
            date="2026-07-06",
            summary="Internal sync on the Second Brain project roadmap for Q3.",
            people=["Priya Nair"],
            projects=["Second Brain"],
            topics=["Roadmap Planning"],
            meta={"Priya Nair": {"role": "Product Lead"}},
        ),
        SourceRecord(
            id="email-007",
            type="email",
            date="2026-07-08",
            summary="Priya Nair shared the Second Brain Q3 roadmap doc for feedback.",
            people=["Priya Nair"],
            projects=["Second Brain"],
            topics=["Roadmap Planning"],
            action_items=["Reply with roadmap feedback by 2026-07-11"],
        ),
        SourceRecord(
            id="cal-008",
            type="calendar_event",
            date="2026-07-10",
            summary="Sarah Chen confirmed Acme Ventures is proceeding to term sheet signature.",
            people=["Sarah Chen"],
            organizations=["Acme Ventures"],
            projects=["Series B"],
        ),
    ]
