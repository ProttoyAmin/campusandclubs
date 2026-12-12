import random
from datetime import timedelta

from django.utils import timezone
from faker import Faker

from apps.posts.models import Post


def make_posts(users: list, clubs: list, per_user: tuple[int, int], days: int, fake: Faker) -> list[Post]:
    """Text posts spread over the last `days` days. About 1 in 4 posts by a
    club owner goes into one of their clubs."""
    owned: dict = {}
    for c in clubs:
        owned.setdefault(c.owner_id, []).append(c)
    now = timezone.now()
    rows = []
    for u in users:
        for _ in range(random.randint(*per_user)):
            club = random.choice(owned[u.pk]) if u.pk in owned and random.random() < 0.25 else None
            rows.append(Post(
                author=u,
                club=club,
                post_type="TEXT",
                content=fake.paragraph(nb_sentences=random.randint(1, 5)),
                created_at=now - timedelta(minutes=random.randint(0, days * 24 * 60)),
            ))
    return Post.objects.bulk_create(rows, batch_size=1000)
