# Standard Library
from types import SimpleNamespace
from unittest import mock

# Django
from django.test import TestCase

from celeryanalytics import signals
from celeryanalytics.models import CeleryTaskCompleted, CeleryTaskFailed


class FakeTask:
    """Stand-in for a celery task instance as passed as ``sender``."""

    def __init__(self, task_id="abc-123"):
        self.request = SimpleNamespace(id=task_id)


class TestSuccessSignal(TestCase):
    def tearDown(self):
        signals.task_starts.clear()

    def test_success_creates_row(self):
        signals.celery_success_signal(sender=FakeTask(), result={"ok": True})

        row = CeleryTaskCompleted.objects.get()
        self.assertEqual(row.task, f"{FakeTask.__module__}.FakeTask")
        self.assertEqual(row.result, "{'ok': True}")
        self.assertEqual(row.runtime, -1)

    def test_success_runtime_from_prerun(self):
        sender = FakeTask("tid-1")
        signals.task_prerun_handler(
            signal=None, sender=sender, task_id="tid-1", task=sender, args=(), kwargs={}
        )
        self.assertIn("tid-1", signals.task_starts)

        signals.celery_success_signal(sender=sender, result=None)

        self.assertNotIn("tid-1", signals.task_starts)
        self.assertGreaterEqual(CeleryTaskCompleted.objects.get().runtime, 0)

    @mock.patch("celeryanalytics.app_settings.CA_RESULT_MAX_LEN", 5)
    def test_success_result_truncated(self):
        signals.celery_success_signal(sender=FakeTask(), result="0123456789")

        self.assertEqual(CeleryTaskCompleted.objects.get().result, "01234")

    @mock.patch("celeryanalytics.app_settings.CA_RESULT_MAX_LEN", -1)
    def test_success_result_not_truncated_by_default(self):
        signals.celery_success_signal(sender=FakeTask(), result="0123456789")

        self.assertEqual(CeleryTaskCompleted.objects.get().result, "0123456789")


class TestFailureSignal(TestCase):
    def test_failure_creates_row(self):
        exc = ValueError("boom")
        signals.process_failure_signal(
            exception=exc,
            traceback=None,
            sender=FakeTask(),
            task_id="abc-123",
            signal=None,
            args=(),
            kwargs={},
            einfo=None,
        )

        row = CeleryTaskFailed.objects.get()
        self.assertEqual(row.task, f"{FakeTask.__module__}.FakeTask")
        self.assertEqual(row.excep, "ValueError")
        self.assertTrue(row.trace.startswith("boom\n\nNone"))
        self.assertEqual(row.runtime, -1)

    def test_failure_without_exception(self):
        signals.process_failure_signal(
            exception=None,
            traceback=None,
            sender=FakeTask(),
            task_id="abc-123",
            signal=None,
            args=(),
            kwargs={},
            einfo=None,
        )

        self.assertEqual(CeleryTaskFailed.objects.get().excep, "Unknown")
