# shared-004b part 2: Squash matches point at the shared player (accounts.Player).
# Reversible: going back copies each shared player to its old SquashPlayer record (kept until part 4).
import django.db.models.deletion
from django.db import migrations, models

from accounts.services.player_migration import backward, forward

PERSON = 'accounts.player'
FIELDS = [('player_1', 'new_player_1'), ('player_2', 'new_player_2')]


def new_field():
    return models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=PERSON)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_player'),
        ('squash', '0006_squashplayer_person'),
    ]

    operations = [
        migrations.AddField(model_name='squashmatch', name='new_player_1', field=new_field()),
        migrations.AddField(model_name='squashmatch', name='new_player_2', field=new_field()),
        # Nullable first, so that going back can re-add the columns before filling them.
        migrations.AlterField(
            model_name='squashmatch', name='player_1',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='squash_matches_as_p1', to='squash.squashplayer'),
        ),
        migrations.AlterField(
            model_name='squashmatch', name='player_2',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='squash_matches_as_p2', to='squash.squashplayer'),
        ),
        migrations.RunPython(
            forward('squash', 'SquashMatch', FIELDS),
            backward('squash', 'SquashMatch', 'SquashPlayer', FIELDS),
        ),
        migrations.RemoveField(model_name='squashmatch', name='player_1'),
        migrations.RemoveField(model_name='squashmatch', name='player_2'),
        migrations.RenameField(model_name='squashmatch', old_name='new_player_1', new_name='player_1'),
        migrations.RenameField(model_name='squashmatch', old_name='new_player_2', new_name='player_2'),
        migrations.AlterField(
            model_name='squashmatch', name='player_1',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='squash_matches_as_p1', to=PERSON),
        ),
        migrations.AlterField(
            model_name='squashmatch', name='player_2',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='squash_matches_as_p2', to=PERSON),
        ),
    ]
