# Standard Library
from unittest import mock

# Django
from django.test import RequestFactory, TestCase
from django.urls import reverse

from celeryanalytics.auth_hooks import CeleryMenu

from .utils import create_user_with_main


class TestQueueView(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user_with_main("normal_user", 1001)
        cls.superuser = create_user_with_main("super_user", 1002, superuser=True)

    def test_superuser_can_view(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("celery:celery_mon"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "celeryanalytics/react_base.html")

    def test_normal_user_redirected(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("celery:celery_mon"))

        self.assertEqual(response.status_code, 302)

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("celery:celery_mon"))

        self.assertEqual(response.status_code, 302)


class TestMenuHook(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user_with_main("normal_user", 1001)
        cls.superuser = create_user_with_main("super_user", 1002, superuser=True)

    def _request(self, user):
        request = RequestFactory().get("/")
        request.user = user
        return request

    def test_hidden_for_normal_user(self):
        self.assertEqual(CeleryMenu().render(self._request(self.user)), "")

    def test_rendered_for_superuser(self):
        with mock.patch("allianceauth.services.hooks.MenuItemHook.render", return_value="menu") as render:
            out = CeleryMenu().render(self._request(self.superuser))

        self.assertEqual(out, "menu")
        render.assert_called_once()
