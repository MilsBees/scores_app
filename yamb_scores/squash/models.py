from django.db import models, transaction
from django.db.models import UniqueConstraint
from django.db.models.functions import Lower

from accounts.services.players import link_to_person

from .rules import is_set_finished


class SquashSession(models.Model):
    date_played = models.DateField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_played"]
        verbose_name = "Squash session"
        verbose_name_plural = "Squash sessions"

    def __str__(self):
        return f"Squash Session - {self.date_played}"


class SquashPlayer(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # shared-004b: the shared player this record belongs to. Since part 2 the games point at
    # accounts.Player directly; this old table is kept frozen (only for rolling back) until part 4.
    person = models.ForeignKey(
        'accounts.Player', null=True, blank=True, on_delete=models.PROTECT, related_name='squash_records'
    )

    def save(self, *args, **kwargs):
        with transaction.atomic():  # no orphan shared player if this save fails
            link_to_person(self)
            super().save(*args, **kwargs)

    class Meta:
        constraints = [
            UniqueConstraint(Lower("name"), name="squashplayer_name_ci_unique"),
        ]

    def __str__(self):
        return self.name

class SquashMatch(models.Model):
    class SetType(models.TextChoices):
        ELEVEN = "11", "11-point"
        TWENTY_ONE = "21", "21-point"

    session = models.ForeignKey(
        SquashSession,
        related_name="matches",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    player_1 = models.ForeignKey('accounts.Player', related_name='squash_matches_as_p1', on_delete=models.PROTECT)
    player_2 = models.ForeignKey('accounts.Player', related_name='squash_matches_as_p2', on_delete=models.PROTECT)
    date_played = models.DateField()
    set_type = models.CharField(
        max_length=2,
        choices=SetType.choices,
        default=SetType.ELEVEN,
        help_text="Point target for sets in this match (11 or 21)",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.player_1.name} vs {self.player_2.name} - {self.date_played}"

    class Meta:
        ordering = ['-date_played']
        verbose_name = 'Squash match'
        verbose_name_plural = 'Squash matches'

class SquashSet(models.Model):
    match = models.ForeignKey(SquashMatch, related_name='sets', on_delete=models.CASCADE)
    set_number = models.IntegerField()
    player_1_points = models.IntegerField()
    player_2_points = models.IntegerField()
    is_incomplete = models.BooleanField(
        default=False,
        help_text=(
            "Calculated automatically: true when nobody reached the set's target (11 or 21) "
            "with a 2-point lead, or when the set is marked incomplete by hand."
        ),
    )
    marked_incomplete = models.BooleanField(
        "Marked incomplete by hand",
        default=False,
        help_text="Tick if play stopped before the set was finished. Sets without a winner are detected automatically.",
    )

    class Meta:
        ordering = ['set_number']

    def __str__(self):
        return f"{self.match} - Set {self.set_number}: {self.player_1_points}-{self.player_2_points}"

    def save(self, *args, **kwargs):
        target = int(self.match.set_type)  # "11" -> 11, "21" -> 21
        finished = is_set_finished(self.player_1_points, self.player_2_points, target)
        self.is_incomplete = self.marked_incomplete or not finished
        super().save(*args, **kwargs)

    @property
    def winner_side(self):
        """1 or 2 for the player who won the set; None if the set is incomplete (no winner)."""
        if self.is_incomplete:
            return None
        if self.player_1_points > self.player_2_points:
            return 1
        if self.player_2_points > self.player_1_points:
            return 2
        return None

    @property
    def winner(self):
        side = self.winner_side
        if side == 1:
            return self.match.player_1
        if side == 2:
            return self.match.player_2
        return None
