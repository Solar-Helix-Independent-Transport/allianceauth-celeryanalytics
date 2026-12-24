# Django
from django.contrib.auth.models import User

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils


def create_user_with_main(username: str, character_id: int, superuser: bool = False) -> User:
    """AA wraps url_hook urls in ``main_character_required``, so every test
    user that should reach a view needs a main character."""
    user = AuthUtils.create_user(username)
    if superuser:
        user.is_superuser = True
        user.is_staff = True
        user.save()
    AuthUtils.add_main_character_2(user, username, character_id)
    user.refresh_from_db()
    return user
