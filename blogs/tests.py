from secrets import token_urlsafe

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import BlogPost

User = get_user_model()


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="author")
        cls.reader = User.objects.create_user(username="reader")
        cls.post = BlogPost.objects.create(
            owner=cls.author, title="Первая статья", text="Текст статьи.",
        )

    def test_public_reading(self):
        response = self.client.get("/")
        self.assertContains(response, self.post.title)
        self.assertContains(response, self.post.text)
        self.assertNotContains(response, "/posts/new/")

    def test_empty_state(self):
        BlogPost.objects.all().delete()
        self.assertContains(self.client.get("/"), "Публикаций пока нет")

    def test_order(self):
        newer = BlogPost.objects.create(
            owner=self.reader, title="Новая статья", text="Текст",
        )
        BlogPost.objects.filter(pk=self.post.pk).update(
            date_added=timezone.now() - timedelta(days=1),
        )
        response = self.client.get("/")
        self.assertEqual(list(response.context["posts"]), [newer, self.post])

    def test_anonymous_cannot_create(self):
        self.assertRedirects(
            self.client.post("/posts/new/"), "/users/login/?next=/posts/new/",
        )

    def test_author_is_assigned_automatically(self):
        self.client.force_login(self.author)
        response = self.client.post("/posts/new/", {
            "title": "Вторая статья", "text": "Текст", "owner": self.reader.pk,
        })
        self.assertRedirects(response, "/")
        self.assertEqual(
            BlogPost.objects.get(title="Вторая статья").owner, self.author,
        )

    def test_author_can_edit_and_owner_stays_fixed(self):
        self.client.force_login(self.author)
        url = f"/posts/{self.post.pk}/edit/"
        self.assertContains(self.client.get("/"), url)
        response = self.client.post(url, {
            "title": "Правка", "text": "Новая версия", "owner": self.reader.pk,
        })
        self.assertRedirects(response, "/")
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Правка")
        self.assertEqual(self.post.owner, self.author)

    def test_reader_cannot_edit_other_post(self):
        self.client.force_login(self.reader)
        url = f"/posts/{self.post.pk}/edit/"
        self.assertNotContains(self.client.get("/"), url)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_missing_post_returns_404(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get("/posts/999/edit/").status_code, 404)

    def test_registration_logs_in(self):
        password = token_urlsafe(24)
        response = self.client.post("/users/register/", {
            "username": "student",
            "password1": password,
            "password2": password,
        }, follow=True)
        self.assertContains(response, "student")
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get("/users/logout/").status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post("/users/logout/"), "/")
        self.assertNotIn("_auth_user_id", self.client.session)
