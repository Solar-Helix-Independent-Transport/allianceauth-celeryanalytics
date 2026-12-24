"""Read the global error limits and backoffs other apps keep in Redis.

Key names come from AA's Redis key reference (docs/development/tech_docu/redis_keys.md).
Per-group/per-character rate-limit buckets are deliberately not covered.
"""
import logging
from typing import TypedDict

from django.core.cache import cache
from django.utils.translation import gettext as _

from allianceauth.utils.cache import get_redis_client

from . import app_settings

logger = logging.getLogger(__name__)

# Written by allianceauth.services.modules.discord via the raw redis client.
DISCORD_GLOBAL_BACKOFF_UNTIL = "DISCORD_GLOBAL_BACKOFF_UNTIL"
DISCORD_GLOBAL_RATE_LIMIT_REMAINING = "DISCORD_GLOBAL_RATE_LIMIT_REMAINING"
# Written by django-esi via the Django cache (so it carries KEY_PREFIX/VERSION).
ESI_ERROR_LIMIT_RESET = "esi_error_limit_reset"


class GlobalLimit(TypedDict):
    name: str
    key: str
    active: bool
    limited: bool
    value: str | None
    expires_in: float | None  # seconds


def _decode(value: bytes | str | None) -> str | None:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return value


def _raw_limit(key: str) -> tuple[str | None, float | None]:
    """Value and remaining TTL (s) of a key written through the raw client."""
    redis = get_redis_client()
    pttl = redis.pttl(key)
    if pttl == -2:  # missing
        return None, None
    value = _decode(redis.get(key))
    # -1 means no expiry, which these keys should never have
    return value, (pttl / 1000 if pttl >= 0 else None)


def discord_global_backoff() -> GlobalLimit:
    value, expires_in = _raw_limit(DISCORD_GLOBAL_BACKOFF_UNTIL)
    active = value is not None
    return {
        "name": _("Discord global backoff"),
        "key": DISCORD_GLOBAL_BACKOFF_UNTIL,
        "active": active,
        "limited": active,
        "value": value,
        "expires_in": expires_in,
    }


def discord_global_rate_limit() -> GlobalLimit:
    value, expires_in = _raw_limit(DISCORD_GLOBAL_RATE_LIMIT_REMAINING)
    try:
        # the client DECRs past 0 once the window is exhausted
        limited = value is not None and int(value) < 0
    except ValueError:
        limited = False
    return {
        "name": _("Discord global rate limit remaining"),
        "key": DISCORD_GLOBAL_RATE_LIMIT_REMAINING,
        "active": value is not None,
        "limited": limited,
        "value": value,
        "expires_in": expires_in,
    }


def esi_error_limit() -> GlobalLimit:
    value = cache.get(ESI_ERROR_LIMIT_RESET)
    expires_in = None
    if value is not None and hasattr(cache, "ttl"):  # django-redis only
        ttl = cache.ttl(ESI_ERROR_LIMIT_RESET)
        expires_in = float(ttl) if ttl else None
    active = value is not None
    return {
        "name": _("ESI error limit"),
        "key": ESI_ERROR_LIMIT_RESET,
        "active": active,
        "limited": active,
        "value": None if value is None else str(value),
        "expires_in": expires_in,
    }


LIMIT_READERS = (esi_error_limit,)
DISCORD_LIMIT_READERS = (discord_global_backoff, discord_global_rate_limit)


def get_global_limits() -> list[GlobalLimit]:
    readers = LIMIT_READERS
    if app_settings.discord_installed():
        readers += DISCORD_LIMIT_READERS
    out = []
    for reader in readers:
        try:
            out.append(reader())
        except Exception as e:  # a redis hiccup on one key shouldn't break the page
            logger.exception(e)
    return out
