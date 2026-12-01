from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.contrib.auth.views import LogoutView
from django.core.mail import send_mail
from django.http import HttpRequest
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.generic import CreateView
from django.views.generic import UpdateView

from .forms import EmailLoginForm
from .forms import ProfileForm
from .forms import RegisterForm


class RegisterView(CreateView):
    """Регистрация пользователя и приветственное письмо."""

    form_class = RegisterForm
    template_name = "users/register.html"
    success_url = reverse_lazy("users:login")

    def form_valid(self, form: RegisterForm) -> HttpResponse:
        response = super().form_valid(form)
        self._send_welcome_email()
        messages.success(
            self.request,
            "Регистрация завершена. Проверьте почту и войдите с указанным e-mail.",
        )
        return response

    def _send_welcome_email(self) -> None:
        """Отправляет приветствие; сбой почты не отменяет регистрацию."""
        try:
            send_mail(
                subject="Добро пожаловать в Skystore",
                message=(
                    f"Здравствуйте!\n\n"
                    f"Ваш аккаунт в Skystore создан.\n"
                    f"Логин для входа: {self.object.email}\n\n"
                    f"С уважением, команда Skystore."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.object.email],
                fail_silently=False,
            )
        except Exception as error:  # noqa: BLE001 - письмо не должно ломать регистрацию
            messages.warning(
                self.request,
                f"Аккаунт создан, но письмо отправить не удалось: {error}",
            )


class EmailLoginView(LoginView):
    """Вход по e-mail и паролю."""

    form_class = EmailLoginForm
    template_name = "users/login.html"
    redirect_authenticated_user = True


class EmailLogoutView(LogoutView):
    """Выход из аккаунта."""

    next_page = reverse_lazy("home")


class ProfileView(LoginRequiredMixin, UpdateView):
    """Редактирование собственного профиля."""

    form_class = ProfileForm
    template_name = "users/profile.html"
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset: Any = None):
        return self.request.user

    def form_valid(self, form: ProfileForm) -> HttpResponse:
        response = super().form_valid(form)
        messages.success(self.request, "Профиль обновлён.")
        return response

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["request_user"] = self.request.user
        return context
