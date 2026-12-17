import random
from datetime import timedelta

from django.utils import timezone
from faker import Faker

from apps.posts.models import Post, PostKind, PostStats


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
                reply_policy="members" if club else "everyone",
                content=fake.paragraph(nb_sentences=random.randint(1, 5)),
                created_at=now - timedelta(minutes=random.randint(0, days * 24 * 60)),
            ))
    posts = Post.objects.bulk_create(rows, batch_size=1000)
    PostStats.objects.bulk_create([PostStats(post=p) for p in posts], batch_size=1000)
    return posts


def make_replies(users: list, posts: list[Post], per_user: tuple[int, int], fake: Faker) -> list[Post]:
    """Replies to posts; about a third answer an earlier reply in the same
    thread. Written in bulk (no reply-policy checks, no notices), so it is
    history, not live traffic."""
    now = timezone.now()
    made: list[Post] = []
    by_root: dict = {}
    for u in users:
        for root in random.sample(posts, min(len(posts), random.randint(*per_user))):
            earlier = by_root.get(root.pk) or []
            parent = random.choice(earlier) if earlier and random.random() < 0.35 else root
            at = max(parent.created_at, now - timedelta(days=1)) + timedelta(minutes=random.randint(1, 600))
            reply = Post(
                author=u, kind=PostKind.REPLY, reply_to=parent, root=root,
                depth=parent.depth + 1, club_id=root.club_id, reply_policy=root.reply_policy,
                content=fake.sentence(nb_words=random.randint(3, 18)), created_at=min(at, now),
            )
            made.append(reply)
            by_root.setdefault(root.pk, []).append(reply)
    # Parents must exist before their children: save level by level.
    for depth in sorted({r.depth for r in made}):
        Post.objects.bulk_create([r for r in made if r.depth == depth], batch_size=1000)
    PostStats.objects.bulk_create([PostStats(post=r) for r in made], batch_size=1000)
    return made


def make_reposts(users: list, posts: list[Post], per_user: tuple[int, int], fake: Faker) -> int:
    """Reposts and quotes of public personal posts (club posts stay in clubs)."""
    shareable = [p for p in posts if not p.club_id and p.author and not p.author.is_private]
    if not shareable:
        return 0
    now = timezone.now()
    rows = []
    for u in users:
        for target in random.sample(shareable, min(len(shareable), random.randint(*per_user))):
            if target.author_id == u.pk:
                continue
            at = min(now, target.created_at + timedelta(minutes=random.randint(1, 2000)))
            if random.random() < 0.7:
                rows.append(Post(author=u, kind=PostKind.REPOST, repost_of=target, created_at=at))
            else:
                rows.append(Post(author=u, kind=PostKind.QUOTE, quote_of=target, created_at=at,
                                 content=fake.sentence(nb_words=random.randint(4, 16))))
    made = Post.objects.bulk_create(rows, batch_size=1000)
    PostStats.objects.bulk_create([PostStats(post_id=p.pk) for p in made], batch_size=1000)
    return len(made)
