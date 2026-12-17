import os
import sqlite3

from pathlib import Path
from datetime import datetime
from contextlib import closing


os.umask(0o077)

ROOT = Path(__file__).resolve().parent.parent

database = ROOT / "db.sqlite3"

backup_folder = ROOT / "backups"

backup_folder.mkdir(
    exist_ok=True,
    mode=0o700
)

if not database.is_file():
    raise FileNotFoundError(str(database))

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup_file = backup_folder / (
    f"attendance_{timestamp}.sqlite3"
)

with closing(
    sqlite3.connect(
        database.as_uri() + "?mode=ro",
        uri=True
    )
) as source:

    with closing(
        sqlite3.connect(backup_file)
    ) as destination:

        source.backup(destination)

        result = destination.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if result[0] != "ok":
            raise RuntimeError(
                "Backup integrity check failed."
            )

print(f"Verified backup created: {backup_file}")