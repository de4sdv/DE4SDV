#!/usr/bin/env python3
"""Ensure PostgreSQL foreign-key indexes for the pinned SysML v2 API schema.

Upstream Systems-Modeling/SysML-v2-API-Services creates tables via Hibernate
``hbm2ddl`` with thousands of foreign-key constraints and no PostgreSQL indexes
on those columns (PostgreSQL does not index foreign keys automatically).

When reading back element pages, Hibernate hydrates element collections
(``*_ownedrelationship``, ``*_ownedrelatedelement``, ``dependency_*``, etc.)
using ``WHERE class_id = $1``, causing millions of full sequential scans across
populated collection join tables and across the version tables
(``workingdataversion``, ``dataversion``).

This helper inspects PostgreSQL system catalogs read-only and idempotently
creates missing B-tree indexes (using ``CREATE INDEX CONCURRENTLY IF NOT EXISTS``
by default) for:

1. Core version-table foreign-key columns (always ensured when the tables exist,
   even before the first commit populates them):
   - ``workingdataversion(dataversion_id)``
   - ``workingdataversion(source_key)``
   - ``dataversion(identity_id)``
   - ``dataversion(payloadid)``
2. Every populated ``public`` table (``pg_relation_size(oid) > 0``) carrying a
   Hibernate collection join column ``class_id`` with no valid leading index.

No schema semantics, table definitions, or stored rows are modified; Hibernate
``hbm2ddl.auto=update`` preserves user-created PostgreSQL indexes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Sequence

#: Core version-table foreign keys that are queried across every commit and
#: pagination read-back; indexed proactively once Hibernate creates the schema.
CORE_VERSION_INDEX_TARGETS: tuple[tuple[str, str], ...] = (
    ("workingdataversion", "dataversion_id"),
    ("workingdataversion", "source_key"),
    ("dataversion", "identity_id"),
    ("dataversion", "payloadid"),
)

_SAFE_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_INDEX_PREFIX = "idx_de4sdv_fk_"
_MAX_PG_IDENT_BYTES = 63

#: Read-only catalog query returning tab-separated rows:
#:   table_name \t column_name \t reason \t invalid_index_name
#: Uses ``pg_relation_size(c.oid) > 0`` for ``class_id`` tables so freshly
#: committed tables are detected immediately without waiting for autovacuum
#: stats flushes. ``pg_index.indkey`` is 0-indexed (``int2vector``), so
#: ``indkey[0]`` is the leading indexed column.
DISCOVERY_SQL = """\
WITH core_targets(table_name, column_name) AS (
  VALUES
    ('workingdataversion', 'dataversion_id'),
    ('workingdataversion', 'source_key'),
    ('dataversion', 'identity_id'),
    ('dataversion', 'payloadid')
),
candidate_columns AS (
  SELECT
    c.oid AS relid,
    c.relname AS table_name,
    a.attnum,
    a.attname AS column_name,
    'core' AS reason
  FROM core_targets ct
  JOIN pg_namespace n ON n.nspname = 'public'
  JOIN pg_class c
    ON c.relnamespace = n.oid AND c.relkind = 'r' AND c.relname = ct.table_name
  JOIN pg_attribute a
    ON a.attrelid = c.oid
   AND a.attname = ct.column_name
   AND a.attnum > 0
   AND NOT a.attisdropped
  UNION ALL
  SELECT
    c.oid AS relid,
    c.relname AS table_name,
    a.attnum,
    a.attname AS column_name,
    'class_id' AS reason
  FROM pg_namespace n
  JOIN pg_class c ON c.relnamespace = n.oid AND c.relkind = 'r'
  JOIN pg_attribute a
    ON a.attrelid = c.oid
   AND a.attname = 'class_id'
   AND a.attnum > 0
   AND NOT a.attisdropped
  WHERE pg_relation_size(c.oid) > 0
)
SELECT
  cc.table_name,
  cc.column_name,
  cc.reason,
  COALESCE(
    (
      SELECT ic.relname
      FROM pg_index i
      JOIN pg_class ic ON ic.oid = i.indexrelid
      WHERE i.indrelid = cc.relid
        AND NOT i.indisvalid
        AND ic.relname LIKE 'idx_de4sdv_fk_%'
        AND i.indkey[0] = cc.attnum
      ORDER BY ic.relname
      LIMIT 1
    ),
    ''
  ) AS invalid_index_name
FROM candidate_columns cc
WHERE NOT EXISTS (
  SELECT 1
  FROM pg_index i
  WHERE i.indrelid = cc.relid
    AND i.indisvalid
    AND i.indkey[0] = cc.attnum
)
ORDER BY cc.reason, cc.table_name, cc.column_name;
"""


@dataclass(frozen=True)
class IndexTarget:
    table: str
    column: str
    reason: str
    invalid_index_name: str = ""


SqlRunner = Callable[[str], str]


def validate_identifier(name: str, *, kind: str = "identifier") -> str:
    """Refuse anything outside plain PostgreSQL snake/ASCII identifiers."""
    if not isinstance(name, str) or not _SAFE_IDENT.fullmatch(name):
        raise ValueError(f"unsafe PostgreSQL {kind}: {name!r}")
    return name


def index_name_for(table: str, column: str) -> str:
    """Deterministic, collision-resistant index name within PG's 63-byte limit."""
    validate_identifier(table, kind="table")
    validate_identifier(column, kind="column")
    digest = hashlib.sha256(f"{table}:{column}".encode("utf-8")).hexdigest()[:16]
    name = f"{_INDEX_PREFIX}{digest}"
    assert len(name.encode("utf-8")) <= _MAX_PG_IDENT_BYTES
    return name


def parse_discovery_output(stdout: str) -> list[IndexTarget]:
    """Parse tab-separated ``psql -At -F '\\t'`` discovery output."""
    targets: list[IndexTarget] = []
    seen: set[tuple[str, str]] = set()
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = raw_line.split("\t")
        if len(parts) < 3:
            raise ValueError(f"malformed discovery row: {raw_line!r}")
        table = validate_identifier(parts[0].strip(), kind="table")
        column = validate_identifier(parts[1].strip(), kind="column")
        reason = parts[2].strip()
        invalid_name = parts[3].strip() if len(parts) >= 4 else ""
        if invalid_name:
            validate_identifier(invalid_name, kind="index")
            if not invalid_name.startswith(_INDEX_PREFIX):
                raise ValueError(f"refusing to drop non-DE4SDV index: {invalid_name!r}")
        key = (table, column)
        if key in seen:
            continue
        seen.add(key)
        targets.append(
            IndexTarget(
                table=table,
                column=column,
                reason=reason,
                invalid_index_name=invalid_name,
            )
        )
    return targets


def build_index_statements(
    targets: Sequence[IndexTarget],
    *,
    concurrently: bool = True,
) -> list[str]:
    """Build autocommit DDL + ANALYZE statements for every missing FK index."""
    mode = "CONCURRENTLY " if concurrently else ""
    statements: list[str] = []
    tables_to_analyze: list[str] = []
    seen_tables: set[str] = set()
    for target in targets:
        table = validate_identifier(target.table, kind="table")
        column = validate_identifier(target.column, kind="column")
        idx_name = index_name_for(table, column)
        if target.invalid_index_name:
            drop_name = validate_identifier(target.invalid_index_name, kind="index")
            if not drop_name.startswith(_INDEX_PREFIX):
                raise ValueError(f"refusing to drop non-DE4SDV index: {drop_name!r}")
            statements.append(f'DROP INDEX {mode}IF EXISTS "public"."{drop_name}";')
        statements.append(
            f'CREATE INDEX {mode}IF NOT EXISTS "{idx_name}" '
            f'ON "public"."{table}" ("{column}");'
        )
        if table not in seen_tables:
            seen_tables.add(table)
            tables_to_analyze.append(table)
    for table in tables_to_analyze:
        statements.append(f'ANALYZE "public"."{table}";')
    return statements


def make_tcp_psql_runner(
    *,
    host: str,
    port: int,
    user: str,
    dbname: str,
    env: Mapping[str, str] | None = None,
) -> SqlRunner:
    """Execute one SQL statement per invocation via local ``psql``."""
    base_cmd = [
        "psql",
        "-v",
        "ON_ERROR_STOP=1",
        "-X",
        "-q",
        "-A",
        "-t",
        "-F",
        "\t",
        "-h",
        host,
        "-p",
        str(port),
        "-U",
        user,
        "-d",
        dbname,
    ]
    run_env = dict(os.environ if env is None else env)

    def _run(sql: str) -> str:
        proc = subprocess.run(
            [*base_cmd, "-c", sql],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            env=run_env,
            check=True,
        )
        return proc.stdout

    return _run


def make_compose_psql_runner(
    *,
    compose_file: Path,
    env_file: Path,
    service: str = "postgres",
    repo: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> SqlRunner:
    """Execute one SQL statement inside the compose Postgres container.

    Credentials stay inside the container environment (``$POSTGRES_USER`` and
    ``$POSTGRES_DB``). Stdin is detached (``subprocess.DEVNULL``) so streamed
    SSH scripts cannot be consumed by ``docker compose exec``.
    """
    validate_identifier(service, kind="service")
    run_env = dict(os.environ if env is None else env)
    base_cmd = [
        "docker",
        "compose",
        "-f",
        str(compose_file),
        "--env-file",
        str(env_file),
        "exec",
        "-T",
        service,
        "sh",
        "-c",
        'psql -v ON_ERROR_STOP=1 -X -q -A -t -F "$2" '
        '-U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"',
        "de4sdv-pg-index",
    ]

    def _run(sql: str) -> str:
        proc = subprocess.run(
            [*base_cmd, sql, "\t"],
            cwd=repo,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            env=run_env,
            check=True,
        )
        return proc.stdout

    return _run


def ensure_indexes(
    runner: SqlRunner,
    *,
    concurrently: bool = True,
    dry_run: bool = False,
) -> dict[str, object]:
    """Discover missing SysML API FK indexes and create + ANALYZE them."""
    t0 = time.monotonic()
    raw = runner(DISCOVERY_SQL)
    targets = parse_discovery_output(raw)
    statements = build_index_statements(targets, concurrently=concurrently)
    executed = 0
    if not dry_run:
        for stmt in statements:
            runner(stmt)
            executed += 1
    analyzed_tables = sorted({target.table for target in targets})
    return {
        "discovered_missing": len(targets),
        "core_missing": sum(1 for t in targets if t.reason == "core"),
        "class_id_missing": sum(1 for t in targets if t.reason == "class_id"),
        "invalid_dropped": sum(1 for t in targets if t.invalid_index_name),
        "statements_planned": len(statements),
        "statements_executed": executed,
        "analyzed_tables": len(analyzed_tables),
        "concurrently": concurrently,
        "dry_run": dry_run,
        "elapsed_seconds": round(time.monotonic() - t0, 2),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--host", help="PostgreSQL host for direct TCP psql mode")
    mode.add_argument(
        "--compose-file",
        type=Path,
        help="Docker Compose file path for container exec psql mode",
    )
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--user", default="postgres")
    parser.add_argument("--dbname", default="sysml2")
    parser.add_argument("--compose-env-file", type=Path)
    parser.add_argument("--compose-service", default="postgres")
    parser.add_argument("--repo", type=Path, default=None)
    parser.add_argument(
        "--no-concurrently",
        action="store_true",
        help="Use blocking CREATE INDEX instead of CREATE INDEX CONCURRENTLY",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Discover missing indexes and report planned statements without executing DDL",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON summary to stdout")
    args = parser.parse_args(argv)

    if args.compose_file is not None:
        if args.compose_env_file is None:
            parser.error("--compose-env-file is required with --compose-file")
        runner = make_compose_psql_runner(
            compose_file=args.compose_file,
            env_file=args.compose_env_file,
            service=args.compose_service,
            repo=args.repo,
        )
    else:
        runner = make_tcp_psql_runner(
            host=args.host,
            port=args.port,
            user=args.user,
            dbname=args.dbname,
        )

    summary = ensure_indexes(
        runner,
        concurrently=not args.no_concurrently,
        dry_run=args.dry_run,
    )
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(
            "postgres FK indexes: "
            f"discovered={summary['discovered_missing']} "
            f"(core={summary['core_missing']}, class_id={summary['class_id_missing']}), "
            f"executed={summary['statements_executed']}, "
            f"analyzed={summary['analyzed_tables']}, "
            f"elapsed={summary['elapsed_seconds']}s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
