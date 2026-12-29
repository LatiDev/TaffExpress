from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand

from outreach.services.imports import import_companies


class Command(BaseCommand):
    help = "Create or update companies from a CSV file."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("path", type=Path)

    def handle(self, *args: Any, **options: Any) -> None:
        with options["path"].open(encoding="utf-8-sig", newline="") as file:
            self.stdout.write(str(import_companies(file)))
