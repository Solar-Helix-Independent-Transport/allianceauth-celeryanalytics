from django.apps import apps
from django.conf import settings

CA_RESULT_MAX_LEN = getattr(settings, "CA_RESULT_MAX_LEN", -1)
CA_HOUSEKEEPING_DB_BACKLOG = getattr(settings, "CA_HOUSEKEEPING_DB_BACKLOG", 14)
CA_LOG_SUCCESS_TO_DB = getattr(settings, "CA_LOG_SUCCESS_TO_DB", True)
CA_LOG_FAILURE_TO_DB = getattr(settings, "CA_LOG_FAILURE_TO_DB", True)


def discord_installed() -> bool:
    """Either discord service writes the DISCORD_GLOBAL_* redis keys."""
    return (
        apps.is_installed("allianceauth.services.modules.discord")
        or apps.is_installed("aadiscordmultiverse")
    )
