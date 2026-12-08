from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase

# The last migrations before shared-004b, and the ones it adds.
BEFORE = [('yamb', '0001'), ('squash', '0005'), ('sjoelen', '0002'), ('accounts', '0001')]
AFTER = [('accounts', '0002'), ('yamb', '0002'), ('squash', '0006'), ('sjoelen', '0003')]
# Part 2: the games point at the shared player. Re-applied last so later tests see the current schema.
LATEST = [('yamb', '0003'), ('squash', '0007'), ('sjoelen', '0004')]


def columns(table):
    with connection.cursor() as cursor:
        return [c.name for c in connection.introspection.get_table_description(cursor, table)]


class SharedPlayerMigrationTests(TransactionTestCase):
    def test_migrations_can_be_reversed_and_reapplied_without_losing_players(self):
        from squash.models import SquashPlayer
        SquashPlayer.objects.create(name='Guus')

        for app, target in BEFORE:
            call_command('migrate', app, target, verbosity=0)
        self.assertNotIn('accounts_player', connection.introspection.table_names())
        self.assertNotIn('person_id', columns('squash_squashplayer'))
        with connection.cursor() as cursor:
            cursor.execute('SELECT name FROM squash_squashplayer')
            self.assertEqual(cursor.fetchall(), [('Guus',)])

        for app, target in AFTER + LATEST:
            call_command('migrate', app, target, verbosity=0)
        self.assertIn('person_id', columns('squash_squashplayer'))
        self.assertEqual(SquashPlayer.objects.get().name, 'Guus')
