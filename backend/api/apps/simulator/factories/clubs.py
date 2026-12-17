import random

from faker import Faker

from apps.clubs.dtos.club_create import ClubCreateDTO
from apps.clubs.models.enums import ClubAccess, MembershipScope, Visibility
from apps.clubs.services.club.club_service import ClubService


def make_clubs(owners: list, count: int, fake: Faker) -> list:
    """Clubs made through ClubService.create_club, so each gets its owner
    role, @everyone role, preferences and owner membership like a real one."""
    clubs = []
    for owner in random.sample(owners, min(count, len(owners))):
        name = f"{fake.unique.word().title()} {random.choice(['Club', 'Society', 'Circle', 'Lab', 'Guild'])}"
        dto = ClubCreateDTO(
            name=name,
            about=fake.paragraph(nb_sentences=3),
            privacy=Visibility.PUBLIC if random.random() < 0.85 else Visibility.PRIVATE,
            scope=MembershipScope.OPEN,
            access=ClubAccess.INSTANT,
            origin=None,
            departments=[],
            avatar=None,
            banner=None,
        )
        clubs.append(ClubService(actor=owner).create_club(owner, dto))
    return clubs
