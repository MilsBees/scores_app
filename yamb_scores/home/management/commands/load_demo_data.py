from django.core.management.base import BaseCommand, CommandError

from home.services import demo_data


class Command(BaseCommand):
    help = (
        'Fill an EMPTY local database with made-up players and a few months of Yamb, Squash '
        'and Sjoelen games. Refuses when DEBUG is off or when the database already has players or games. '
        'Does not create or change login accounts. See docs/LOCAL_DEMO_DATA.md.'
    )

    def handle(self, *args, **options):
        try:
            counts = demo_data.load()
        except demo_data.Refused as refusal:
            raise CommandError(f'Nothing was changed. {refusal}')
        summary = ', '.join(f'{n} {label.replace("_", " ")}' for label, n in counts.items())
        self.stdout.write(self.style.SUCCESS(f'Demo data loaded: {summary}.'))
        self.stdout.write('No login accounts were created or changed.')
