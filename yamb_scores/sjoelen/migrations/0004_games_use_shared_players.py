# shared-004b part 2: Sjoelen scores point at the shared player (accounts.Player).
# Reversible: going back copies each shared player to its old SjoelenPlayer record (kept until part 4).
import django.db.models.deletion
from django.db import migrations, models

from accounts.services.player_migration import backward, forward

PERSON = 'accounts.player'


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_player'),
        ('sjoelen', '0003_sjoelenplayer_person'),
    ]

    operations = [
        migrations.AddField(
            model_name='sjoelenscore', name='new_player',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=PERSON),
        ),
        # Nullable first, so that going back can re-add the column before filling it.
        migrations.AlterField(
            model_name='sjoelenscore', name='player',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='scores', to='sjoelen.sjoelenplayer'),
        ),
        migrations.RunPython(
            forward('sjoelen', 'SjoelenScore', [('player', 'new_player')]),
            backward('sjoelen', 'SjoelenScore', 'SjoelenPlayer', [('player', 'new_player')]),
        ),
        migrations.RemoveField(model_name='sjoelenscore', name='player'),
        migrations.RenameField(model_name='sjoelenscore', old_name='new_player', new_name='player'),
        migrations.AlterField(
            model_name='sjoelenscore', name='player',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='sjoelen_scores', to=PERSON),
        ),
    ]
