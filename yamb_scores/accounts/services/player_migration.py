"""Data steps for the shared-004b part 2 migrations: point games at the shared player and back.

Used only by the migrations, with their historical models (`apps`). Kept free of model imports
so the migrations keep working as the models change later.
"""
from accounts.services.players import normalise


def _person_id(apps, old_record):
    """The shared player for an old per-game record; linked by name if it never was."""
    if old_record.person_id is None:
        Person = apps.get_model('accounts', 'Player')
        clean = normalise(old_record.name)
        person = Person.objects.filter(name__iexact=clean).first() or Person.objects.create(name=clean)
        old_record.person = person
        old_record.save(update_fields=['person'])
    return old_record.person_id


def _old_record_id(apps, old_model, person_id):
    """The old per-game record for a shared player; created if the player is newer than part 2."""
    record = old_model.objects.filter(person_id=person_id).order_by('pk').first()
    if record is not None:
        return record.pk
    person = apps.get_model('accounts', 'Player').objects.get(pk=person_id)
    same_name = old_model.objects.filter(name__iexact=person.name)
    record = same_name.filter(person__isnull=True).order_by('pk').first()
    if record is not None:  # an unlinked old record with this name: it's theirs
        record.person = person
        record.save(update_fields=['person'])
        return record.pk
    # The name is taken by someone else's old record (e.g. after a rename): never share it.
    name = person.name if not same_name.exists() else f'{person.name} ({person.pk})'
    return old_model.objects.create(name=name, person=person).pk


def forward(app_label, model_name, fields):
    """fields: (old field, new field) pairs. Copies each old player's shared player to the new field."""
    def run(apps, schema_editor):
        model = apps.get_model(app_label, model_name)
        for row in model.objects.all():
            for old, new in fields:
                setattr(row, f'{new}_id', _person_id(apps, getattr(row, old)))
            row.save(update_fields=[new for _, new in fields])
    return run


def backward(app_label, model_name, old_model_name, fields):
    """The reverse of `forward`: copies the shared player back to the old per-game record."""
    def run(apps, schema_editor):
        model = apps.get_model(app_label, model_name)
        old_model = apps.get_model(app_label, old_model_name)
        for row in model.objects.all():
            for old, new in fields:
                setattr(row, f'{old}_id', _old_record_id(apps, old_model, getattr(row, f'{new}_id')))
            row.save(update_fields=[old for old, _ in fields])
    return run
