import random

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from faker import Faker

from ..marks import USERNAME_PREFIX, bot_email, bot_password, bots

User = get_user_model()


def make_users(count: int, fake: Faker) -> list:
    """`count` new bots with a verified email, so they can also sign in
    through the real login form. The shared password is hashed once."""
    start = bots().count()
    password = make_password(bot_password())
    users = []
    for i in range(start, start + count):
        username = f"{USERNAME_PREFIX}{i:05d}"
        users.append(User(
            username=username,
            email=bot_email(username),
            name=fake.name(),
            password=password,
            bio=fake.sentence(nb_words=12),
            location=fake.city(),
            avatar=f"https://i.pravatar.cc/150?u={username}",
            is_private=random.random() < 0.15,
            is_active=True,
        ))
    created = User.objects.bulk_create(users, batch_size=500)
    EmailAddress.objects.bulk_create(
        [EmailAddress(user=u, email=u.email, verified=True, primary=True) for u in created],
        batch_size=500, ignore_conflicts=True,
    )
    return created
