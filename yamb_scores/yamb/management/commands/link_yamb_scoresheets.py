"""Link old Yamb scoresheets to their recorded games, and clean up what goes wrong (yamb-002).

Without --apply nothing changes: it shows what it found and what it would do.

    python manage.py link_yamb_scoresheets                     # dry run: the report
    python manage.py link_yamb_scoresheets --apply             # link the certain matches
    python manage.py link_yamb_scoresheets --apply --link 12:40 --record 15 --delete-game 41
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from yamb.models import Game, YambGame
from yamb.services import old_scoresheets as old
from yamb.services.recorded_games import sync_recorded_game

SECTIONS = [
    (old.CERTAIN, 'Certain matches (linked with --apply)'),
    (old.SEVERAL_EXACT, 'More than one recorded game fits: choose one with --link, remove the others with --delete-game'),
    (old.PART_OF_GAME, 'Already on the leaderboard, but the sheet covers only some of the players: '
                       'connect them with --link (no score changes)'),
    (old.DIFFERENT_SCORE, 'Recorded with a different score, probably before the sheet was edited: '
                          '--link updates the recorded score to the sheet'),
    (old.NOT_RECORDED, 'Never recorded: add them to the leaderboard with --record'),
]


def pair(value):
    try:
        yamb_id, game_id = (int(part) for part in value.split(':'))
    except ValueError:
        raise CommandError(f'--link needs SCORESHEET_GAME:RECORDED_GAME, like 12:40 (got "{value}")')
    return yamb_id, game_id


class Command(BaseCommand):
    help = 'Link old Yamb scoresheet games to their recorded games; dry run unless --apply.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Make the changes (default: dry run).')
        parser.add_argument('--link', action='append', default=[], type=pair, metavar='SHEET:GAME',
                            help='Link scoresheet game SHEET to recorded game GAME.')
        parser.add_argument('--record', action='append', default=[], type=int, metavar='SHEET',
                            help='Record scoresheet game SHEET on the leaderboard.')
        parser.add_argument('--delete-game', action='append', default=[], type=int, metavar='GAME',
                            help='Delete recorded game GAME (only one not linked to a scoresheet).')

    def handle(self, *args, **options):
        apply = options['apply']
        findings = old.find_unlinked()
        self.report(findings)
        links, records, deletes = self.check_choices(options, findings)

        verb = '' if apply else 'Would '
        with transaction.atomic():
            chosen_sheets = {y.pk for y, _ in links} | {y.pk for y in records}
            used_games = {g.pk for _, g in links} | {g.pk for g in deletes}
            for finding in findings:
                game = finding.exact[0] if finding.kind == old.CERTAIN else None
                if game and finding.yamb_game.pk not in chosen_sheets and game.pk not in used_games:
                    links.append((finding.yamb_game, game))
            for yamb_game, game in links:
                self.say(f'{verb}link {old.describe_yamb_game(yamb_game)} to {old.describe_game(game)}')
                if apply:
                    yamb_game.recorded_game, yamb_game.auto_record = game, True
                    yamb_game.save(update_fields=['recorded_game', 'auto_record'])
                    sync_recorded_game(yamb_game)  # the sheet's scores win
            for yamb_game in records:
                self.say(f'{verb}record {old.describe_yamb_game(yamb_game)} on the leaderboard')
                if apply:
                    yamb_game.auto_record = True
                    yamb_game.save(update_fields=['auto_record'])
                    sync_recorded_game(yamb_game)
                    # A new recorded game is dated now; this one was played when the sheet was made.
                    Game.objects.filter(pk=yamb_game.recorded_game_id).update(played_at=yamb_game.created_at)
            for game in deletes:
                self.say(f'{verb}delete {old.describe_game(game)}')
                if apply:
                    game.delete()

        if apply:
            self.say('Done.')
        else:
            self.say('Dry run: nothing changed. Run again with --apply to make these changes.')

    def say(self, text=''):
        self.stdout.write(text)

    def report(self, findings):
        incomplete = [f for f in findings if f.kind == old.INCOMPLETE]
        for kind, title in SECTIONS:
            group = [f for f in findings if f.kind == kind]
            if not group:
                continue
            self.say(f'\n{title}: {len(group)}')
            if kind == old.CERTAIN:
                continue  # each one is listed below as "link …"
            for finding in group:
                self.say(f'  {old.describe_yamb_game(finding.yamb_game)}')
                for game in finding.exact:
                    self.say(f'    same scores:      {old.describe_game(game)}')
                for game in finding.partial:
                    self.say(f'    same scores, more players: {old.describe_game(game)}')
                for game in finding.others:
                    self.say(f'    different scores: {old.describe_game(game)}')
        if incomplete:
            ids = ', '.join(f'#{f.yamb_game.pk}' for f in incomplete)
            self.say(f'\nNot complete, so nothing to record yet: {ids}')
        if not findings:
            self.say('Every scoresheet game is linked to its recorded game.')
        self.say()

    def check_choices(self, options, findings):
        """Look up the owner's choices and refuse unsafe ones before changing anything."""
        links, records, deletes = [], [], []
        for yamb_id, game_id in options['link']:
            yamb_game, game = self.unlinked_yamb_game(yamb_id), self.free_game(game_id)
            sheet_scores = dict(yamb_game.yamb_scoresheets.values_list('player_id', 'final_score'))
            game_scores = old.scores_of(game)
            # A game with more players than the sheet is fine only if the sheet's scores are in it.
            if sheet_scores.keys() != game_scores.keys() and not sheet_scores.items() <= game_scores.items():
                raise CommandError(f'--link {yamb_id}:{game_id}: the players or scores do not match.')
            links.append((yamb_game, game))
        for yamb_id in options['record']:
            yamb_game = self.unlinked_yamb_game(yamb_id)
            if yamb_game.yamb_scoresheets.filter(final_score__isnull=True).exists():
                raise CommandError(f'--record {yamb_id}: a sheet in this game is not complete.')
            kind = next(f.kind for f in findings if f.yamb_game.pk == yamb_id)
            if kind != old.NOT_RECORDED:
                raise CommandError(f'--record {yamb_id}: this game looks recorded already; '
                                   'use --link to link it to its recorded game instead.')
            records.append(yamb_game)
        linked_ids = {game.pk for _, game in links}
        for game_id in options['delete_game']:
            if game_id in linked_ids:
                raise CommandError(f'--delete-game {game_id}: that game is also being linked.')
            deletes.append(self.free_game(game_id))
        chosen = [y.pk for y, _ in links] + [y.pk for y in records]
        if len(chosen) != len(set(chosen)):
            raise CommandError('A scoresheet game was chosen twice.')
        if len(linked_ids) != len(links):
            raise CommandError('A recorded game was chosen for two scoresheet games.')
        return links, records, deletes

    def unlinked_yamb_game(self, pk):
        yamb_game = YambGame.objects.filter(pk=pk).first()
        if yamb_game is None:
            raise CommandError(f'There is no scoresheet game #{pk}.')
        if yamb_game.recorded_game_id:
            raise CommandError(f'Scoresheet game #{pk} is already linked.')
        return yamb_game

    def free_game(self, pk):
        game = Game.objects.filter(pk=pk).first()
        if game is None:
            raise CommandError(f'There is no recorded game #{pk}.')
        if YambGame.objects.filter(recorded_game=game).exists():
            raise CommandError(f'Recorded game #{pk} belongs to a scoresheet; delete the scoresheet instead.')
        return game
