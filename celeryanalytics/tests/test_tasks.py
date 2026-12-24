# Standard Library
from datetime import timedelta
from io import StringIO
from unittest import mock

# Django
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from celeryanalytics.app_settings import CA_HOUSEKEEPING_DB_BACKLOG
from celeryanalytics.models import CeleryTaskCompleted, CeleryTaskFailed
from celeryanalytics.tasks import run_housekeeping


class TestHousekeeping(TestCase):
    def setUp(self):
        now = timezone.now()
        old = now - timedelta(days=CA_HOUSEKEEPING_DB_BACKLOG + 1)
        CeleryTaskCompleted.objects.create(task="t.old", result="", time=old)
        CeleryTaskCompleted.objects.create(task="t.new", result="", time=now)
        CeleryTaskFailed.objects.create(task="t.old", excep="E", trace="", time=old)
        CeleryTaskFailed.objects.create(task="t.new", excep="E", trace="", time=now)

    def test_old_rows_deleted(self):
        run_housekeeping()

        self.assertQuerySetEqual(
            CeleryTaskCompleted.objects.values_list("task", flat=True), ["t.new"]
        )
        self.assertQuerySetEqual(
            CeleryTaskFailed.objects.values_list("task", flat=True), ["t.new"]
        )

    def test_nothing_to_delete(self):
        CeleryTaskCompleted.objects.filter(task="t.old").delete()
        CeleryTaskFailed.objects.filter(task="t.old").delete()

        run_housekeeping()

        self.assertEqual(CeleryTaskCompleted.objects.count(), 1)
        self.assertEqual(CeleryTaskFailed.objects.count(), 1)

    @mock.patch("celeryanalytics.management.commands.ca_run_housekeeping.run_housekeeping")
    def test_management_command_queues_housekeeping(self, mock_task):
        call_command("ca_run_housekeeping", stdout=StringIO())

        mock_task.apply_async.assert_called_once_with(priority=9)


class TestSetupTaskCommand(TestCase):
    def test_creates_periodic_task_idempotently(self):
        # Third Party
        from django_celery_beat.models import PeriodicTask

        call_command("ca_setup_task", stdout=StringIO())
        call_command("ca_setup_task", stdout=StringIO())

        task = PeriodicTask.objects.get(task="celeryanalytics.tasks.run_housekeeping")
        self.assertTrue(task.enabled)
        self.assertEqual(task.priority, 9)
        self.assertEqual(task.crontab.hour, "11")
        self.assertEqual(task.crontab.minute, "0")
