"""
Management command: `python manage.py psychiatrist_cron`

Daily pattern-signal collection + warning scan for every paired child.
Weekly report generation on the configured day (default Monday).
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from gamification.models import Pairing
from psychiatrist import analyzer


class Command(BaseCommand):
    help = 'Run the AI Psychiatrist daily collection + weekly report generation.'

    def add_arguments(self, parser):
        parser.add_argument('--force-report', action='store_true',
                            help='Generate a weekly report regardless of weekday.')
        parser.add_argument('--child-id', default=None,
                            help='Only run for one child.')

    def handle(self, *args, **opts):
        now = timezone.now()
        today = now.date()
        force = opts['force_report']

        children = Pairing.objects.values_list('child_id', flat=True).distinct()
        if opts['child_id']:
            children = [opts['child_id']]

        # Daily signal collection + warning scan ----------------------------
        scanned = warnings_created = 0
        for child_id in children:
            analyzer.collect_daily_signals(child_id, today)
            new_warnings = analyzer.scan_for_warnings(child_id)
            warnings_created += len(new_warnings)
            scanned += 1
        self.stdout.write(self.style.SUCCESS(
            f'[psychiatrist_cron] daily: scanned={scanned} new_warnings={warnings_created}'
        ))

        # Weekly report -----------------------------------------------------
        weekly_day = getattr(settings, 'PSYCHIATRIST_WEEKLY_DAY', 0)  # 0=Monday
        if force or now.weekday() == weekly_day:
            generated = 0
            week_end = today - timedelta(days=1)
            week_start = week_end - timedelta(days=6)
            for child_id in children:
                analyzer.generate_weekly_report(child_id, week_start, week_end)
                generated += 1
            self.stdout.write(self.style.SUCCESS(
                f'[psychiatrist_cron] weekly: generated={generated} '
                f'(week={week_start}..{week_end})'
            ))
