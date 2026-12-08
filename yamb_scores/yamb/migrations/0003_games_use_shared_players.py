# shared-004b part 2: Yamb scores and scoresheets point at the shared player (accounts.Player).
# Reversible: going back copies each shared player to its old yamb.Player record (kept until part 4).
import django.db.models.deletion
from django.db import migrations, models

from accounts.services.player_migration import backward, forward


def check_one_scoresheet_per_person(apps, schema_editor):
    """Two old names that became one person can't both have a sheet in the same game."""
    from django.db.models import Count
    sheets = apps.get_model('yamb', 'YambScoresheet').objects
    clashes = sheets.values('game_id', 'new_player__name').annotate(n=Count('id')).filter(n__gt=1)
    if clashes:
        found = ', '.join(f"game #{c['game_id']}: {c['new_player__name']}" for c in clashes)
        raise RuntimeError(
            'Stopped: one person has two scoresheets in the same Yamb game, because two old '
            f'player names were merged into one ({found}). Nothing was changed. Ask Claude to combine them first.'
        )


PERSON = 'accounts.player'


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_player'),
        ('yamb', '0002_player_person'),
    ]

    operations = [
        migrations.AddField(
            model_name='score', name='new_player',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=PERSON),
        ),
        migrations.AddField(
            model_name='yambscoresheet', name='new_player',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=PERSON),
        ),
        # Nullable first, so that going back can re-add the column before filling it.
        migrations.AlterField(
            model_name='score', name='player',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='scores', to='yamb.player'),
        ),
        migrations.AlterField(
            model_name='yambscoresheet', name='player',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='yamb_scoresheets', to='yamb.player'),
        ),
        migrations.RunPython(
            forward('yamb', 'Score', [('player', 'new_player')]),
            backward('yamb', 'Score', 'Player', [('player', 'new_player')]),
        ),
        migrations.RunPython(
            forward('yamb', 'YambScoresheet', [('player', 'new_player')]),
            backward('yamb', 'YambScoresheet', 'Player', [('player', 'new_player')]),
        ),
        migrations.RunPython(check_one_scoresheet_per_person, migrations.RunPython.noop),
        migrations.AlterUniqueTogether(name='yambscoresheet', unique_together=set()),
        migrations.RemoveField(model_name='score', name='player'),
        migrations.RemoveField(model_name='yambscoresheet', name='player'),
        migrations.RenameField(model_name='score', old_name='new_player', new_name='player'),
        migrations.RenameField(model_name='yambscoresheet', old_name='new_player', new_name='player'),
        migrations.AlterField(
            model_name='score', name='player',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='yamb_scores', to=PERSON),
        ),
        migrations.AlterField(
            model_name='yambscoresheet', name='player',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='yamb_scoresheets', to=PERSON),
        ),
        migrations.AlterUniqueTogether(name='yambscoresheet', unique_together={('game', 'player')}),
    ]
