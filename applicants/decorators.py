from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

from .models import UserProfile


def role_required(allowed_roles):
    """
    Декоратор для проверки роли пользователя.

    - Неаутентифицированный пользователь перенаправляется на страницу логина.
    - Если у пользователя нет профиля, он создаётся с базовой ролью
      в зависимости от статуса суперпользователя.
    - При недостаточных правах показывается сообщение и выполняется
      перенаправление на соответствующую «домашнюю» страницу.
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = request.user

            if not user.is_authenticated:
                messages.warning(request, "Пожалуйста, войдите в систему.")
                return redirect("login")

            # Получаем профиль пользователя или создаём с ролью по умолчанию
            profile = getattr(user, "profile", None)
            if profile is None:
                default_role = "admin" if user.is_superuser else "operator"
                profile, created = UserProfile.objects.get_or_create(
                    user=user,
                    defaults={"role": default_role},
                )
                if created:
                    messages.info(
                        request,
                        (
                            f"Ваш профиль был автоматически создан с ролью "
                            f"'{default_role}'. Обратитесь к администратору "
                            f"для настройки прав."
                        ),
                    )

            if profile.role in allowed_roles:
                return view_func(request, *args, **kwargs)

            messages.warning(
                request, "У вас недостаточно прав для доступа к этой странице."
            )

            if profile.role == "applicant":
                return redirect("applicants:applicant_dashboard")

            return redirect("applicants:dashboard")

        return wrapper

    return decorator


def curator_required(view_func):
    return role_required(["admin", "curator"])(view_func)


def admin_required(view_func):
    return role_required(["admin"])(view_func)


def applicant_required(view_func):
    return role_required(["applicant"])(view_func)