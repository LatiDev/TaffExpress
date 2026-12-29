from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand

from outreach.services.imports import import_applications


class Command(BaseCommand):
    help = "Import the applications already sent, from a CSV export of the former database."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("path", type=Path)

    def handle(self, *args: Any, **options: Any) -> None:
        with options["path"].open(encoding="utf-8-sig", newline="") as file:
            self.stdout.write(str(import_applications(file)))
