from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps
from .models import UserProfile

def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Пожалуйста, войдите в систему.")
                return redirect('login')
            
            if not hasattr(request.user, 'profile'):
                role = 'admin' if request.user.is_superuser else 'operator'
                UserProfile.objects.create(user=request.user, role=role)
                messages.info(
                    request, 
                    f"Ваш профиль был автоматически создан с ролью '{role}'. "
                    f"Обратитесь к администратору для настройки прав."
                )
            
            if request.user.profile.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                messages.warning(request, "У вас недостаточно прав для доступа к этой странице.")
                if request.user.profile.role == 'applicant':
                    return redirect('applicants:applicant_dashboard')
                return redirect('applicants:dashboard')
        return wrapper
    return decorator

def curator_required(view_func):
    return role_required(['admin', 'curator'])(view_func)

def admin_required(view_func):
    return role_required(['admin'])(view_func)

def applicant_required(view_func):
    return role_required(['applicant'])(view_func)