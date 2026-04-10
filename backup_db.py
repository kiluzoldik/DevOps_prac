from __future__ import annotations

import argparse
import logging
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


logger = logging.getLogger("backup_db")


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create PostgreSQL backup using pg_dump"
    )

    parser.add_argument("--db-name", required=True, help="Database name")
    parser.add_argument("--db-user", required=True, help="Database user")
    parser.add_argument("--db-host", default="127.0.0.1", help="Database host")
    parser.add_argument("--db-port", default="5432", help="Database port")
    parser.add_argument(
        "--output-dir",
        default="/var/backups/myapp/postgres",
        help="Directory where backups will be stored",
    )
    parser.add_argument(
        "--prefix",
        default="db_backup",
        help="Prefix for backup filename",
    )
    parser.add_argument(
        "--pg-password",
        default=os.getenv("PGPASSWORD"),
        help="Database password. If not passed, PGPASSWORD env will be used",
    )

    return parser.parse_args()


def ensure_pg_dump_exists() -> None:
    if shutil.which("pg_dump") is None:
        logger.error("pg_dump not found in PATH")
        raise SystemExit(1)


def ensure_output_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        logger.error("Output path is not a directory: %s", path)
        raise SystemExit(1)


def build_backup_path(output_dir: Path, prefix: str, db_name: str) -> Path:
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"{prefix}_{db_name}_{timestamp}.dump"
    return output_dir / filename


def build_pg_dump_command(
    db_name: str,
    db_user: str,
    db_host: str,
    db_port: str,
    backup_path: Path,
) -> list[str]:
    return [
        "pg_dump",
        "-Fc",
        "-h",
        db_host,
        "-p",
        db_port,
        "-U",
        db_user,
        "-d",
        db_name,
        "-f",
        str(backup_path),
    ]


def run_backup(command: list[str], pg_password: str | None) -> None:
    env = os.environ.copy()

    if pg_password:
        env["PGPASSWORD"] = pg_password

    logger.info("Running backup command")
    logger.info("Command: %s", " ".join(command))

    try:
        result = subprocess.run(
            command,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        logger.error("Backup failed with exit code %s", exc.returncode)

        if exc.stdout:
            logger.error("pg_dump stdout: %s", exc.stdout.strip())

        if exc.stderr:
            logger.error("pg_dump stderr: %s", exc.stderr.strip())

        raise SystemExit(exc.returncode)
    except FileNotFoundError:
        logger.error("pg_dump executable not found")
        raise SystemExit(1)
    else:
        if result.stdout:
            logger.info("pg_dump stdout: %s", result.stdout.strip())

        if result.stderr:
            logger.info("pg_dump stderr: %s", result.stderr.strip())


def validate_backup_file(path: Path) -> None:
    if not path.exists():
        logger.error("Backup file was not created: %s", path)
        raise SystemExit(1)

    if path.stat().st_size == 0:
        logger.error("Backup file is empty: %s", path)
        raise SystemExit(1)

    logger.info("Backup file created successfully: %s", path)
    logger.info("Backup size: %.2f KB", path.stat().st_size / 1024)


def main() -> int:
    setup_logging()
    args = parse_args()

    output_dir = Path(args.output_dir)

    logger.info("Backup process started")
    logger.info(
        "Database=%s host=%s port=%s user=%s output_dir=%s",
        args.db_name,
        args.db_host,
        args.db_port,
        args.db_user,
        output_dir,
    )

    ensure_pg_dump_exists()
    ensure_output_dir(output_dir)

    backup_path = build_backup_path(
        output_dir=output_dir,
        prefix=args.prefix,
        db_name=args.db_name,
    )

    command = build_pg_dump_command(
        db_name=args.db_name,
        db_user=args.db_user,
        db_host=args.db_host,
        db_port=args.db_port,
        backup_path=backup_path,
    )

    run_backup(command, args.pg_password)
    validate_backup_file(backup_path)

    logger.info("Backup process finished successfully")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
