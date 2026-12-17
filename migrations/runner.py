"""Aplicador de migraciones versionadas e idempotentes."""

import importlib.util
import pathlib
from datetime import datetime, timezone


def _migration_files():
    base = pathlib.Path(__file__).parent
    return sorted(base.glob("[0-9][0-9][0-9]_*.py"))


def _load_migration(path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(
        f"migrations._loaded.{path.stem}", path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def list_migrations() -> list[dict]:
    migrations = []
    for path in _migration_files():
        module = _load_migration(path)
        migrations.append(
            {
                "version": module.VERSION,
                "description": module.DESCRIPTION,
                "up": module.up,
                "down": getattr(module, "down", None),
            }
        )
    return migrations


def pending_migrations(db) -> list[dict]:
    applied = {doc["version"] for doc in db.schema_migrations.find({}, {"version": 1})}
    return [m for m in list_migrations() if m["version"] not in applied]


def apply_all(db, logger) -> None:
    migrations = list_migrations()
    if not migrations:
        logger.info("No hay migraciones registradas")
        return

    applied = {doc["version"] for doc in db.schema_migrations.find({}, {"version": 1})}
    for m in migrations:
        if m["version"] in applied:
            logger.info("Migración %s ya aplicada", m["version"])
            continue
        logger.info("Aplicando migración %s: %s", m["version"], m["description"])
        m["up"](db, logger)
        db.schema_migrations.insert_one(
            {
                "version": m["version"],
                "description": m["description"],
                "applied_at": datetime.now(timezone.utc),
            }
        )
        logger.info("Migración %s aplicada", m["version"])