from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand

from companies.services import import_companies


class Command(BaseCommand):
    help = "Replace all companies with the content of a CSV file."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("path", type=Path)

    def handle(self, *args: Any, **options: Any) -> None:
        with options["path"].open(encoding="utf-8-sig", newline="") as file:
            report = import_companies(file)

        self.stdout.write(self.style.SUCCESS(str(report)))
