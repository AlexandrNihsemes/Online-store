from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Менеджер пользователей, у которых вход выполняется по e-mail."""

    use_in_migrations = True

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        """Создаёт обычного пользователя с хешированным паролем."""
        if not email:
            raise ValueError("Электронная почта обязательна")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        """Создаёт суперпользователя для админки."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("У суперпользователя is_staff должен быть True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("У суперпользователя is_superuser должен быть True")

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Пользователь интернет-магазина: вход по e-mail, аватар, телефон, страна."""

    username = None
    email = models.EmailField("Электронная почта", unique=True)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True, null=True)
    phone = models.CharField("Номер телефона", max_length=20, blank=True)
    country = models.CharField("Страна", max_length=100, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.email
