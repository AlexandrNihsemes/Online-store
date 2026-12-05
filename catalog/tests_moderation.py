from io import StringIO

from django.contrib.auth.models import Group
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from users.models import User

from .models import Category, Product


class ModerationBaseTest(TestCase):
    """Общая подготовка: категория, товары и три роли пользователей."""

    def setUp(self):
        self.owner = User.objects.create_user(email="owner@example.com", password="secret12345")
        self.other = User.objects.create_user(email="other@example.com", password="secret12345")
        self.moderator = User.objects.create_user(email="moder@example.com", password="secret12345")

        call_command("create_groups", stdout=StringIO())
        self.moderator.groups.add(Group.objects.get(name="Модератор продуктов"))

        self.category = Category.objects.create(name="Категория")
        self.published = Product.objects.create(
            name="Опубликованный товар",
            description="Описание",
            category=self.category,
            price="100.00",
            owner=self.owner,
            is_published=True,
        )
        self.draft = Product.objects.create(
            name="Черновик",
            description="Описание",
            category=self.category,
            price="200.00",
            owner=self.owner,
            is_published=False,
        )


class ProductOwnerTest(ModerationBaseTest):
    def test_owner_is_set_on_create(self):
        self.client.force_login(self.owner)
        self.client.post(
            reverse("product_add"),
            {
                "name": "Новый товар",
                "description": "Описание нового товара",
                "category": self.category.pk,
                "price": "300.00",
            },
        )

        product = Product.objects.get(name="Новый товар")
        self.assertEqual(product.owner, self.owner)
        self.assertFalse(product.is_published)

    def test_owner_can_edit_and_delete(self):
        self.client.force_login(self.owner)

        self.assertEqual(self.client.get(reverse("product_edit", args=[self.draft.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("product_delete", args=[self.draft.pk])).status_code, 200)

    def test_other_user_cannot_edit_or_delete(self):
        self.client.force_login(self.other)

        self.assertEqual(self.client.get(reverse("product_edit", args=[self.draft.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("product_delete", args=[self.draft.pk])).status_code, 403)

    def test_other_user_cannot_see_draft(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("product_detail", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 404)


class ModeratorRightsTest(ModerationBaseTest):
    def test_group_has_required_permissions(self):
        group = Group.objects.get(name="Модератор продуктов")
        codenames = set(group.permissions.values_list("codename", flat=True))
        self.assertEqual(codenames, {"can_unpublish_product", "delete_product"})

    def test_moderator_can_edit_and_delete_any_product(self):
        self.client.force_login(self.moderator)

        self.assertEqual(self.client.get(reverse("product_edit", args=[self.draft.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("product_delete", args=[self.draft.pk])).status_code, 200)

    def test_moderator_can_unpublish_product(self):
        self.client.force_login(self.moderator)
        response = self.client.post(reverse("product_unpublish", args=[self.published.pk]))

        self.assertRedirects(response, reverse("product_detail", args=[self.published.pk]))
        self.published.refresh_from_db()
        self.assertFalse(self.published.is_published)

    def test_owner_without_permission_cannot_unpublish(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("product_unpublish", args=[self.published.pk]))
        self.assertEqual(response.status_code, 403)

    def test_unpublish_requires_post(self):
        self.client.force_login(self.moderator)
        response = self.client.get(reverse("product_unpublish", args=[self.published.pk]))
        self.assertEqual(response.status_code, 405)

    def test_moderator_sees_drafts_in_catalog(self):
        self.client.force_login(self.moderator)
        response = self.client.get(reverse("home"))
        self.assertContains(response, self.draft.name)

    def test_anonymous_sees_only_published(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, self.published.name)
        self.assertNotContains(response, self.draft.name)


class ModerationTemplateTest(ModerationBaseTest):
    def test_owner_sees_edit_button(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("product_detail", args=[self.published.pk]))
        self.assertContains(response, "Редактировать")

    def test_other_user_does_not_see_edit_button(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("product_detail", args=[self.published.pk]))
        self.assertNotContains(response, "Редактировать")

    def test_moderator_sees_unpublish_button(self):
        self.client.force_login(self.moderator)
        response = self.client.get(reverse("product_detail", args=[self.published.pk]))
        self.assertContains(response, "Отменить публикацию")

    def test_owner_does_not_see_unpublish_button(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("product_detail", args=[self.published.pk]))
        self.assertNotContains(response, "Отменить публикацию")


class PermissionObjectTest(TestCase):
    def test_custom_permission_exists(self):
        permission = Permission.objects.get(codename="can_unpublish_product")
        self.assertEqual(permission.content_type.app_label, "catalog")
