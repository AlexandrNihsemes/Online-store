from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import permission_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.mixins import UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpRequest
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from .forms import ProductForm
from .models import Contact, Product

PRODUCTS_PER_PAGE = 6
UNPUBLISH_PERMISSION = "catalog.can_unpublish_product"


def is_moderator(user: Any) -> bool:
    """Модератор продуктов — тот, кому выдано право отменять публикацию."""
    return user.has_perm(UNPUBLISH_PERMISSION)


class ProductOwnerOrModeratorMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Пускает к изменению товара только владельца и модератора."""

    def test_func(self) -> bool:
        product = self.get_object()
        user = self.request.user
        return product.owner_id == user.id or is_moderator(user)

    def handle_no_permission(self) -> HttpResponse:
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "Изменять и удалять товар может только его владелец или модератор."
            )
        return super().handle_no_permission()


class HomeView(ListView):
    """Контроллер главной страницы: список товаров с постраничной навигацией."""

    model = Product
    template_name = "home.html"
    context_object_name = "products"
    paginate_by = PRODUCTS_PER_PAGE

    def get_queryset(self):
        queryset = Product.objects.select_related("category")
        user = self.request.user
        if user.is_authenticated and is_moderator(user):
            return queryset
        return queryset.filter(is_published=True)


class ProductDetailView(LoginRequiredMixin, DetailView):
    """Контроллер страницы товара: получает pk, извлекает объект через ORM."""

    model = Product
    template_name = "product_detail.html"
    context_object_name = "product"

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if is_moderator(user):
            return queryset
        if user.is_authenticated:
            return queryset.filter(Q(is_published=True) | Q(owner=user))
        return queryset.filter(is_published=True)


class ProductCreateView(LoginRequiredMixin, CreateView):
    """Контроллер добавления товара: валидирует форму и сохраняет объект в БД."""

    model = Product
    form_class = ProductForm
    template_name = "product_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Товар «{self.object.name}» отправлен на модерацию: публикация появится после проверки.",
        )
        return response

    def get_success_url(self):
        return reverse("product_detail", kwargs={"pk": self.object.pk})


class ProductUpdateView(ProductOwnerOrModeratorMixin, UpdateView):
    """Контроллер редактирования товара: доступен владельцу и модератору."""

    model = Product
    form_class = ProductForm
    template_name = "product_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Товар «{self.object.name}» обновлён.")
        return response

    def get_success_url(self):
        return reverse("product_detail", kwargs={"pk": self.object.pk})


class ProductDeleteView(ProductOwnerOrModeratorMixin, DeleteView):
    """Контроллер удаления товара: владелец или модератор."""

    model = Product
    template_name = "product_confirm_delete.html"
    context_object_name = "product"
    success_url = reverse_lazy("home")

    def form_valid(self, form):
        product_name = self.object.name
        response = super().form_valid(form)
        messages.success(self.request, f"Товар «{product_name}» удалён.")
        return response


@login_required
@require_POST
@permission_required(UNPUBLISH_PERMISSION, raise_exception=True)
def unpublish_product(request: HttpRequest, pk: int) -> HttpResponse:
    """Отменяет публикацию товара. Доступно только модератору продуктов."""
    product = get_object_or_404(Product, pk=pk)
    product.is_published = False
    product.save(update_fields=["is_published"])
    messages.success(request, f"Публикация товара «{product.name}» отменена.")
    return redirect("product_detail", pk=product.pk)


class ContactsView(TemplateView):
    """
    Контроллер страницы контактов.
    Показывает контактные данные, заполненные в админке,
    и обрабатывает форму обратной связи.
    """

    template_name = "contacts.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["contact"] = Contact.objects.first()
        return context

    def post(self, request, *args, **kwargs):
        context = self.get_context_data()
        context.update(
            {
                "success": True,
                "name": request.POST.get("name", ""),
                "phone": request.POST.get("phone", ""),
                "message": request.POST.get("message", ""),
            }
        )
        return self.render_to_response(context)
