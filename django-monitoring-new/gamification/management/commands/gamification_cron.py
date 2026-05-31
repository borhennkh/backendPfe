"""
Management command: `python manage.py gamification_cron`

Runs the daily scheduler suite (spec Section 4). Intended to be wired into
the host OS cron at 02:00 UTC, or invoked manually for tests.

Usage:
  python manage.py gamification_cron
  python manage.py gamification_cron --job sync_day
"""

import json

from django.core.management.base import BaseCommand

from gamification import scheduler


JOB_MAP = {
    'sync_day': scheduler.evaluate_sync_day_streak,
    'vault_reminders': scheduler.evaluate_family_vault_reminders,
    'streak_warnings': scheduler.evaluate_streak_warnings,
    'streak_breaks': scheduler.evaluate_streak_breaks,
    'parent_nudge': scheduler.notify_parent_nudge,
    'kindness_chain': scheduler.evaluate_kindness_chain,
    'all': scheduler.run_all,
}


class Command(BaseCommand):
    help = 'Run gamification scheduler jobs (spec Section 4).'

    def add_arguments(self, parser):
        parser.add_argument('--job', default='all', choices=list(JOB_MAP.keys()))

    def handle(self, *args, **options):
        job_name = options['job']
        result = JOB_MAP[job_name]()
        self.stdout.write(self.style.SUCCESS(
            f'[gamification_cron] {job_name} → {json.dumps(result, default=str)}'
        ))
