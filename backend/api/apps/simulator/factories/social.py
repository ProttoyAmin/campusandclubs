import random

from django.contrib.contenttypes.models import ContentType
from faker import Faker

from apps.clubs.models.enums import JoinMethod
from apps.clubs.services.club.club_service import ClubService
from apps.connections.models import Follow, FollowStatus
from apps.interactions.models import Comment, Like
from apps.posts.models import Post


def make_follows(users: list, per_user: tuple[int, int]) -> int:
    """Each bot follows a random handful of others. Some follows of private
    accounts stay pending, like real requests. Written in bulk, so no
    notifications are sent for this history."""
    rows = []
    for u in users:
        for target in random.sample(users, min(len(users), random.randint(*per_user))):
            if target.pk == u.pk:
                continue
            pending = target.is_private and random.random() < 0.5
            rows.append(Follow(follower=u, following=target,
                               status=FollowStatus.PENDING if pending else FollowStatus.ACCEPTED))
    return len(Follow.objects.bulk_create(rows, batch_size=1000, ignore_conflicts=True))


def make_memberships(users: list, clubs: list, per_user: tuple[int, int]) -> int:
    """Bots join clubs through ClubService.admit, so roles and membership
    periods are set up exactly like a real join."""
    count = 0
    for u in users:
        for club in random.sample(clubs, min(len(clubs), random.randint(*per_user))):
            if club.owner_id == u.pk:
                continue
            ClubService(actor=u).admit(club, u, join_method=JoinMethod.SELF)
            count += 1
    return count


def _post_ct():
    return ContentType.objects.get_for_model(Post)


def make_likes(users: list, posts: list[Post], per_user: tuple[int, int]) -> int:
    ct = _post_ct()
    rows = [
        Like(user=u, content_type=ct, object_id=p.pk)
        for u in users
        for p in random.sample(posts, min(len(posts), random.randint(*per_user)))
    ]
    return len(Like.objects.bulk_create(rows, batch_size=2000, ignore_conflicts=True))


def make_comments(users: list, posts: list[Post], per_user: tuple[int, int], fake: Faker) -> int:
    ct = _post_ct()
    rows = [
        Comment(author=u, content_type=ct, object_id=p.pk, content=fake.sentence(nb_words=random.randint(3, 18)))
        for u in users
        for p in random.sample(posts, min(len(posts), random.randint(*per_user)))
    ]
    return len(Comment.objects.bulk_create(rows, batch_size=2000))
