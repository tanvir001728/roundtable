"""Load seed.json. Safe to rerun: rows that already exist are left untouched."""

import argparse

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import models as m
from app.config import get_settings
from app.db import SessionLocal
from app.seed_data import Row, read_seed, rows_from_seed


def load(session: Session, seed: Row) -> dict[str, int]:
    added: dict[str, int] = {}
    for model, rows in rows_from_seed(seed).items():
        if rows:
            stmt = insert(model).values(rows).on_conflict_do_nothing()
            inserted = session.execute(stmt.returning(*model.__table__.primary_key.columns)).all()
            added[model.__tablename__] = len(inserted)
    session.commit()
    return added


def reset(session: Session) -> None:
    tables = ", ".join(table.name for table in reversed(m.Base.metadata.sorted_tables))
    session.execute(text(f"TRUNCATE {tables} CASCADE"))
    sequences = session.scalars(
        # Edit versions never restart, so a version seen before a reset can't match a reseeded row.
        text(
            "SELECT sequencename FROM pg_sequences"
            " WHERE schemaname = current_schema() AND sequencename <> 'edit_versions'"
        )
    ).all()
    for seq in sequences:
        session.execute(text(f"ALTER SEQUENCE {seq} RESTART"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Load seed.json into the database.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reset", action="store_true", help="empty every table before loading")
    mode.add_argument("--if-empty", action="store_true", help="do nothing if the database already has data")
    args = parser.parse_args()

    seed = read_seed(get_settings().seed_path)
    with SessionLocal() as session:
        if args.if_empty and session.scalar(select(m.Company.id).limit(1)) is not None:
            print("seed: the database already has data, nothing loaded")
            return
        if args.reset:
            reset(session)
        added = load(session, seed)

    total = sum(added.values())
    detail = ", ".join(f"{table} {count}" for table, count in added.items() if count)
    print(f"seed: added {total} rows" + (f" ({detail})" if detail else ", everything was already there"))


if __name__ == "__main__":
    main()
