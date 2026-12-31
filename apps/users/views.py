from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import CustomerLoginForm, CustomerRegisterForm, ProfileEditForm


def _get_safe_redirect(request, fallback_name="users:profile"):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return reverse(fallback_name)


def login_view(request):
    if request.user.is_authenticated:
        return redirect("users:profile")

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Добро пожаловать, {user.username}!")
            return redirect(_get_safe_redirect(request))
        messages.error(request, "Неверный логин или пароль.")
    else:
        form = CustomerLoginForm(request)

    return render(
        request,
        "users/login.html",
        {
            "form": form,
            "next": next_url,
            "page_title": "Вход в личный кабинет — Профи Плитка",
            "breadcrumbs_items": [
                {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
                {"name": "Вход"},
            ],
        },
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect("users:profile")

    if request.method == "POST":
        form = CustomerRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Регистрация прошла успешно. Добро пожаловать!")
            return redirect("users:profile")
        messages.error(request, "Пожалуйста, исправьте ошибки в форме.")
    else:
        form = CustomerRegisterForm()

    return render(
        request,
        "users/register.html",
        {
            "form": form,
            "page_title": "Регистрация — Профи Плитка",
            "breadcrumbs_items": [
                {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
                {"name": "Регистрация"},
            ],
        },
    )


def logout_view(request):
    logout(request)
    messages.info(request, "Вы вышли из личного кабинета.")
    return redirect("catalog:home")


@login_required(login_url="users:login")
def profile_view(request):
    orders = []
    try:
        from apps.orders.models import Order

        orders = list(
            Order.objects.filter(user=request.user).order_by("-created_at")[:10]
        )
    except Exception:
        orders = []

    projects = []
    try:
        projects = list(request.user.design_projects.all()[:10])
    except Exception:
        projects = []

    context = {
        "orders": orders,
        "design_projects": projects,
        "page_title": "Личный кабинет — Профи Плитка",
        "breadcrumbs_items": [
            {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
            {"name": "Личный кабинет"},
        ],
    }
    return render(request, "users/profile.html", context)


@login_required(login_url="users:login")
def profile_edit_view(request):
    if request.method == "POST":
        form = ProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Данные профиля успешно обновлены.")
            return redirect("users:profile")
        messages.error(request, "Проверьте правильность заполнения полей.")
    else:
        form = ProfileEditForm(instance=request.user)

    return render(
        request,
        "users/profile_edit.html",
        {
            "form": form,
            "page_title": "Редактирование профиля — Профи Плитка",
            "breadcrumbs_items": [
                {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
                {"name": "Личный кабинет", "url": reverse("users:profile")},
                {"name": "Редактирование профиля"},
            ],
        },
    )


@login_required(login_url="users:login")
def password_change_view(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Пароль успешно изменён.")
            return redirect("users:profile")
        messages.error(request, "Проверьте правильность введённых данных.")
    else:
        form = PasswordChangeForm(request.user)

    return render(
        request,
        "users/password_change.html",
        {
            "form": form,
            "page_title": "Смена пароля — Профи Плитка",
            "breadcrumbs_items": [
                {"name": "Главная", "url": request.build_absolute_uri("/").rstrip("/")},
                {"name": "Личный кабинет", "url": reverse("users:profile")},
                {"name": "Смена пароля"},
            ],
        },
    )