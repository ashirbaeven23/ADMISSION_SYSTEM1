from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Корневой маршрут для дашборда
    path('dashboard/', RedirectView.as_view(url='/applicants/dashboard/'), name='dashboard'),
    path('', include('applicants.urls')),
    # Публичные страницы
    path('', include('pages.urls')),
    
    # Приложение абитуриентов С ПРОСТРАНСТВОМ ИМЕН
    path('applicants/', include(('applicants.urls', 'applicants'), namespace='applicants')),
    
    # Аутентификация
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        redirect_authenticated_user=True
    ), name='login'),
    
    path('accounts/logout/', auth_views.LogoutView.as_view(
        next_page='/'
    ), name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)