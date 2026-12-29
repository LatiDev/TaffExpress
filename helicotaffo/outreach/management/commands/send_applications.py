import logging
import random
import time
from argparse import ArgumentParser
from typing import Any

from django.conf import settings
from django.core.mail import mail_admins
from django.core.management.base import BaseCommand

from outreach.services.applications import apply_to_company, check_configuration, pending_companies

MAX_CONSECUTIVE_FAILURES = 3

logger = logging.getLogger("outreach")


class Command(BaseCommand):
    help = "Send a session of applications, spread over time."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--count", type=int)
        parser.add_argument("--session-time", type=int, default=settings.SESSION_TIME)

    def handle(self, *args: Any, **options: Any) -> None:
        check_configuration()
        count = options["count"] or random.randint(settings.MAIL_MIN, settings.MAIL_MAX)
        average_wait = options["session_time"] / count
        sent = 0
        consecutive_failures = 0
        failures: list[str] = []
        logger.info("Sending %s applications in %s mode", count, settings.LAUNCH_MODE)

        for company in list(pending_companies()):
            if sent == count or consecutive_failures == MAX_CONSECUTIVE_FAILURES:
                break

            time.sleep(random.uniform(average_wait * 0.5, average_wait * 1.5))
            try:
                application = apply_to_company(company)
            except Exception as error:
                logger.exception("Application to %s failed", company.number)
                failures.append(f"{company.number}: {error}")
                consecutive_failures += 1
                continue

            logger.info("Application sent to %s", application.recipient)
            sent += 1
            consecutive_failures = 0

        logger.info("%s sent, %s failed", sent, len(failures))
        if failures:
            mail_admins("HelicoTaffo errors", "\n".join(failures))
