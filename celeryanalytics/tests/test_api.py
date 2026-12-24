# Standard Library
from unittest import mock

# Django
from django.test import TestCase

from .utils import create_user_with_main

API = "/celery/api/celery/"


def _patch_inspect(**returns):
    """Patch ``app_or_default`` so ``celery_app.control.inspect().<name>()``
    returns the given values."""
    patcher = mock.patch("celeryanalytics.api.app_or_default")
    app_or_default = patcher.start()
    inspect = app_or_default.return_value.__enter__.return_value.control.inspect.return_value
    for name, value in returns.items():
        getattr(inspect, name).return_value = value
    return patcher


class TestApiAccess(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user_with_main("normal_user", 1001)

    def test_anonymous_redirected_to_login(self):
        # AA's main_character_required wraps url_hook urls, so anonymous
        # requests are redirected before django-ninja's auth runs.
        for endpoint in ("queue/", "active/", "status/", "eta/"):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(API + endpoint)
                self.assertEqual(response.status_code, 302)

    def test_non_superuser_forbidden(self):
        self.client.force_login(self.user)
        for endpoint in ("queue/", "active/", "status/", "eta/"):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(API + endpoint)
                self.assertEqual(response.status_code, 403)


class TestApiSuperuser(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = create_user_with_main("super_user", 1002, superuser=True)

    def setUp(self):
        self.client.force_login(self.superuser)

    def test_active_tasks(self):
        patcher = _patch_inspect(
            active={
                "celery@worker1": [
                    {"name": "app.tasks.do_thing", "args": [1, 2], "kwargs": {"a": "b"}},
                ],
                "celery@worker2": [],
            }
        )
        self.addCleanup(patcher.stop)

        response = self.client.get(API + "active/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "name": "worker1",
                    "tasks": [
                        {"name": "app.tasks.do_thing", "args": "[1, 2, ]", "kwargs": "(a=b)"},
                    ],
                }
            ],
        )

    def test_worker_status(self):
        patcher = _patch_inspect(
            stats={
                "celery@worker1": {
                    "total": {"a": 2, "b": 3},
                    "uptime": 2 * 86400 + 3 * 3600 + 125,
                    "pool": {"implementation": "celery.concurrency.prefork:TaskPool", "max-concurrency": 4},
                }
            },
            active_queues={"celery@worker1": [{"name": "celery"}]},
        )
        self.addCleanup(patcher.stop)

        response = self.client.get(API + "status/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "name": "worker1",
                    "fields": [
                        ["Total Tasks", 5],
                        ["Uptime", "2\xa0days, 3\xa0hours"],
                        ["Type", "prefork"],
                        ["Concurrency", 4],
                        ["Queue", "celery"],
                    ],
                }
            ],
        )

    def test_worker_status_no_workers(self):
        patcher = _patch_inspect(stats=None, active_queues=None)
        self.addCleanup(patcher.stop)

        response = self.client.get(API + "status/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_active_tasks_no_workers(self):
        patcher = _patch_inspect(active=None)
        self.addCleanup(patcher.stop)

        with self.assertNoLogs("celeryanalytics.api", level="ERROR"):
            response = self.client.get(API + "active/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_scheduled_tasks_no_workers(self):
        patcher = _patch_inspect(scheduled=None)
        self.addCleanup(patcher.stop)

        with self.assertNoLogs("celeryanalytics.api", level="ERROR"):
            response = self.client.get(API + "eta/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
