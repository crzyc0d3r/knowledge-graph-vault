#!/usr/bin/env python3
"""Command-line entry point for the knowledge graph vault demo.

    python cli.py init  --vault-dir ./demo_vault
    python cli.py demo  --vault-dir ./demo_vault
    python cli.py today --vault-dir ./demo_vault --days 14
    python cli.py brief --vault-dir ./demo_vault --who "Sarah Chen"
    python cli.py show  --vault-dir ./demo_vault --who "Sarah Chen"
"""
from __future__ import annotations

import argparse
import json
import sys

from query.brief import build_brief
from sources.mock_sources import sample_records
from vault.entities import EntityRef, EntityType
from vault.ingest import SourceRecord, ingest_all, ingest_record
from vault.store import VaultStore
from vault.today import rebuild_today

ENTITY_TYPE_CHOICES = {t.name.lower(): t for t in EntityType}


def cmd_init(args: argparse.Namespace) -> None:
    store = VaultStore(args.vault_dir)
    store.ensure_dirs()
    print(f"Initialized empty vault at {args.vault_dir}")


def cmd_demo(args: argparse.Namespace) -> None:
    store = VaultStore(args.vault_dir)
    records = sample_records()
    ingest_all(store, records)
    rebuild_today(store, days=args.days)
    print(f"Ingested {len(records)} mock records into {args.vault_dir}")
    print(f"Rebuilt Today.md ({args.days}-day window). Try:")
    print(f'  python cli.py brief --vault-dir {args.vault_dir} --who "Sarah Chen"')


def cmd_ingest(args: argparse.Namespace) -> None:
    store = VaultStore(args.vault_dir)
    store.ensure_dirs()
    with open(args.file, encoding="utf-8") as fh:
        raw_records = json.load(fh)
    records = [SourceRecord(**r) for r in raw_records]
    for record in records:
        ingest_record(store, record)
    rebuild_today(store, days=args.days)
    print(f"Ingested {len(records)} record(s) from {args.file} into {args.vault_dir}")


def cmd_today(args: argparse.Namespace) -> None:
    store = VaultStore(args.vault_dir)
    print(rebuild_today(store, days=args.days))


def cmd_brief(args: argparse.Namespace) -> None:
    store = VaultStore(args.vault_dir)
    entity_type = ENTITY_TYPE_CHOICES[args.type]
    print(build_brief(store, args.who, entity_type))


def cmd_show(args: argparse.Namespace) -> None:
    store = VaultStore(args.vault_dir)
    entity_type = ENTITY_TYPE_CHOICES[args.type]
    entity = store.read_entity(EntityRef(entity_type, args.who))
    if entity is None:
        print(f"No entity found for {entity_type.value}:{args.who}", file=sys.stderr)
        raise SystemExit(1)
    print(entity.to_markdown())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--vault-dir", default="./demo_vault", help="Path to the vault directory")

    p_init = sub.add_parser("init", help="Create an empty vault")
    add_common(p_init)
    p_init.set_defaults(func=cmd_init)

    p_demo = sub.add_parser("demo", help="Ingest built-in mock records and rebuild Today.md")
    add_common(p_demo)
    p_demo.add_argument("--days", type=int, default=14, help="Today.md window, in days")
    p_demo.set_defaults(func=cmd_demo)

    p_ingest = sub.add_parser("ingest", help="Ingest records from a JSON file")
    add_common(p_ingest)
    p_ingest.add_argument("--file", required=True, help="JSON file: a list of SourceRecord objects")
    p_ingest.add_argument("--days", type=int, default=14, help="Today.md window, in days")
    p_ingest.set_defaults(func=cmd_ingest)

    p_today = sub.add_parser("today", help="Rebuild and print Today.md")
    add_common(p_today)
    p_today.add_argument("--days", type=int, default=14)
    p_today.set_defaults(func=cmd_today)

    p_brief = sub.add_parser("brief", help="Compile a brief for one entity")
    add_common(p_brief)
    p_brief.add_argument("--who", required=True)
    p_brief.add_argument("--type", choices=sorted(ENTITY_TYPE_CHOICES), default="person")
    p_brief.set_defaults(func=cmd_brief)

    p_show = sub.add_parser("show", help="Print an entity's raw Markdown file")
    add_common(p_show)
    p_show.add_argument("--who", required=True)
    p_show.add_argument("--type", choices=sorted(ENTITY_TYPE_CHOICES), default="person")
    p_show.set_defaults(func=cmd_show)

    return parser


def main(argv: list | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
