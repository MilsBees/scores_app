from django.core.management.base import BaseCommand

from accounts.services.merge_players import apply_plan, build_plan, format_report


class Command(BaseCommand):
    help = (
        'Merge the Yamb, Squash and Sjoelen player lists into one shared list. '
        'Without --apply this is a dry run that only prints what would happen.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Really make the changes.')

    def handle(self, *args, **options):
        plan = build_plan()
        self.stdout.write(format_report(plan))
        if not options['apply']:
            self.stdout.write('\nDRY RUN: nothing was changed. Run again with --apply to do it for real.')
            return
        created, linked = apply_plan(plan)
        self.stdout.write(self.style.SUCCESS(
            f'\nDone: created {created} shared player(s), linked {linked} per-game record(s). '
            'No games or scores were changed.'
        ))
