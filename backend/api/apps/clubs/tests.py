"""Club tests.

    python manage.py test apps.clubs
"""
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounts.models import User
from apps.clubs.models import Club


class ClubSlugTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "a-Long-pass-123")

    def club(self, name: str) -> Club:
        return Club.objects.create(name=name, owner=self.owner)

    def test_slug_is_built_from_the_name(self):
        self.assertEqual(self.club("Chess Society").slug, "local-chess-society")

    def test_same_name_gets_a_numbered_slug(self):
        slugs = [self.club("Chess").slug for _ in range(3)]
        self.assertEqual(slugs, ["local-chess", "local-chess-2", "local-chess-3"])

    def test_rename_rebuilds_the_slug_and_frees_the_old_one(self):
        chess = self.club("Chess")
        chess.name, chess.slug = "Go", ""
        chess.save()
        self.assertEqual(chess.slug, "local-go")
        self.assertEqual(self.club("Chess").slug, "local-chess")

    def test_saving_again_keeps_the_slug(self):
        chess = self.club("Chess")
        chess.about = "Weekly games"
        chess.save()
        chess.refresh_from_db()
        self.assertEqual(chess.slug, "local-chess")

    def test_database_rejects_a_duplicate_slug(self):
        self.club("Chess")
        other = self.club("Draughts")
        other.slug = "local-chess"
        with self.assertRaises(IntegrityError), transaction.atomic():
            other.save()

    def test_symbols_only_name_falls_back(self):
        self.assertEqual(self.club("!!!").slug, "local-club")
