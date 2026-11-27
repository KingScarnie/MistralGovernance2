"""Database backup helper.

For SQLite this produces a consistent online backup using SQLite's backup API.
For other engines print a hint to use the engine-native tool.
"""
import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Create a database backup in the backups directory."

    def add_arguments(self, parser):
        parser.add_argument("--output-dir", default="backups")

    def handle(self, *args, **options):
        engine = settings.DATABASES["default"]["ENGINE"]
        out_dir = Path(options["output_dir"])
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S")

        if engine.endswith("sqlite3"):
            import sqlite3

            source = settings.DATABASES["default"]["NAME"]
            target = out_dir / f"db-{stamp}.sqlite3"
            src = sqlite3.connect(str(source))
            dst = sqlite3.connect(str(target))
            with dst:
                src.backup(dst)
            dst.close()
            src.close()
            self.stdout.write(self.style.SUCCESS(f"Backup written to {target}"))
        else:
            target = out_dir / f"backup-{stamp}.sql"
            self.stdout.write(self.style.WARNING(
                f"Engine {engine} is not handled by this command. "
                f"Use the engine-native tool (e.g. pg_dump) and place the dump in {target.parent}."
            ))
