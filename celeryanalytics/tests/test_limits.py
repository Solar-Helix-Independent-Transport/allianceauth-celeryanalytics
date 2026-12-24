# Standard Library
from unittest import mock

# Django
from django.test import TestCase

from celeryanalytics import app_settings, limits

from .utils import create_user_with_main


class FakeRedis:
    """Minimal raw-client stand-in: key -> (value, pttl_ms)."""

    def __init__(self, data=None):
        self.data = data or {}

    def pttl(self, key):
        if key not in self.data:
            return -2
        return self.data[key][1]

    def get(self, key):
        return self.data.get(key, (None, None))[0]


class FakeCache:
    def __init__(self, data=None):
        self.data = data or {}

    def get(self, key, default=None):
        return self.data.get(key, (default, None))[0]

    def ttl(self, key):
        return self.data.get(key, (None, 0))[1]


def _patch(redis_data=None, cache_data=None):
    return (
        mock.patch.object(limits, "get_redis_client", return_value=FakeRedis(redis_data)),
        mock.patch.object(limits, "cache", FakeCache(cache_data)),
    )


@mock.patch.object(app_settings, "discord_installed", return_value=True)
class TestGlobalLimits(TestCase):
    def _get(self, redis_data=None, cache_data=None):
        p_redis, p_cache = _patch(redis_data, cache_data)
        with p_redis, p_cache:
            return {lim["key"]: lim for lim in limits.get_global_limits()}

    def test_all_clear(self, _discord):
        out = self._get()

        self.assertEqual(
            set(out),
            {
                limits.ESI_ERROR_LIMIT_RESET,
                limits.DISCORD_GLOBAL_BACKOFF_UNTIL,
                limits.DISCORD_GLOBAL_RATE_LIMIT_REMAINING,
            },
        )
        for lim in out.values():
            self.assertFalse(lim["active"])
            self.assertFalse(lim["limited"])
            self.assertIsNone(lim["value"])
            self.assertIsNone(lim["expires_in"])

    def test_esi_error_limit_active(self, _discord):
        out = self._get(cache_data={limits.ESI_ERROR_LIMIT_RESET: (42, 40)})

        lim = out[limits.ESI_ERROR_LIMIT_RESET]
        self.assertTrue(lim["limited"])
        self.assertEqual(lim["value"], "42")
        self.assertEqual(lim["expires_in"], 40.0)

    def test_discord_backoff_active(self, _discord):
        out = self._get(
            redis_data={limits.DISCORD_GLOBAL_BACKOFF_UNTIL: (b"GLOBAL_API_BACKOFF", 2500)}
        )

        lim = out[limits.DISCORD_GLOBAL_BACKOFF_UNTIL]
        self.assertTrue(lim["limited"])
        self.assertEqual(lim["value"], "GLOBAL_API_BACKOFF")
        self.assertEqual(lim["expires_in"], 2.5)

    def test_discord_rate_limit_tracking_not_limited(self, _discord):
        out = self._get(
            redis_data={limits.DISCORD_GLOBAL_RATE_LIMIT_REMAINING: (b"12", 800)}
        )

        lim = out[limits.DISCORD_GLOBAL_RATE_LIMIT_REMAINING]
        self.assertTrue(lim["active"])
        self.assertFalse(lim["limited"])
        self.assertEqual(lim["value"], "12")
        self.assertEqual(lim["expires_in"], 0.8)

    def test_discord_rate_limit_exhausted(self, _discord):
        # the discord client DECRs past 0 once the window is used up
        out = self._get(
            redis_data={limits.DISCORD_GLOBAL_RATE_LIMIT_REMAINING: (b"-1", 300)}
        )

        self.assertTrue(out[limits.DISCORD_GLOBAL_RATE_LIMIT_REMAINING]["limited"])

    def test_reader_error_skipped(self, discord):
        discord.return_value = False  # only exercise the patched readers
        p_redis, p_cache = _patch()
        with p_redis, p_cache, mock.patch.object(
            limits, "LIMIT_READERS", (mock.Mock(side_effect=ConnectionError), limits.esi_error_limit)
        ), self.assertLogs("celeryanalytics.limits", level="ERROR"):
            out = limits.get_global_limits()

        self.assertEqual([lim["key"] for lim in out], [limits.ESI_ERROR_LIMIT_RESET])


class TestDiscordGating(TestCase):
    def test_discord_cards_hidden_when_not_installed(self):
        p_redis, p_cache = _patch(
            redis_data={limits.DISCORD_GLOBAL_BACKOFF_UNTIL: (b"GLOBAL_API_BACKOFF", 1000)}
        )
        with p_redis, p_cache, mock.patch.object(app_settings, "discord_installed", return_value=False):
            out = limits.get_global_limits()

        self.assertEqual([lim["key"] for lim in out], [limits.ESI_ERROR_LIMIT_RESET])

    def test_discord_installed_neither(self):
        # the test settings install neither discord app
        self.assertFalse(app_settings.discord_installed())

    def test_discord_installed_either_app(self):
        for app in ("allianceauth.services.modules.discord", "aadiscordmultiverse"):
            with self.subTest(app=app), mock.patch.object(
                app_settings.apps, "is_installed", side_effect=lambda name, app=app: name == app
            ):
                self.assertTrue(app_settings.discord_installed())


@mock.patch.object(app_settings, "discord_installed", return_value=True)
class TestLimitsApi(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user_with_main("normal_user", 1001)
        cls.superuser = create_user_with_main("super_user", 1002, superuser=True)

    def test_non_superuser_forbidden(self, _discord):
        self.client.force_login(self.user)

        response = self.client.get("/celery/api/celery/limits/")

        self.assertEqual(response.status_code, 403)

    def test_superuser_gets_limits(self, _discord):
        self.client.force_login(self.superuser)
        p_redis, p_cache = _patch(
            redis_data={limits.DISCORD_GLOBAL_BACKOFF_UNTIL: (b"GLOBAL_API_BACKOFF", 1000)}
        )

        with p_redis, p_cache:
            response = self.client.get("/celery/api/celery/limits/")

        self.assertEqual(response.status_code, 200)
        data = {lim["key"]: lim for lim in response.json()}
        self.assertTrue(data[limits.DISCORD_GLOBAL_BACKOFF_UNTIL]["limited"])
        self.assertFalse(data[limits.ESI_ERROR_LIMIT_RESET]["limited"])
