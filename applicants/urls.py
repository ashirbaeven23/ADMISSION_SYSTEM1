from django.urls import path
from . import views

urlpatterns = [
    # Публичные страницы (без авторизации)
    path('apply/', views.ApplicationCreateView.as_view(), name='apply'),
    path('application-submitted/', views.application_submitted, name='application_submitted'),
    path('check-status/', views.ApplicationStatusView.as_view(), name='check_status'),
    
    # Личный кабинет абитуриента
    path('applicant-dashboard/', views.applicant_dashboard, name='applicant_dashboard'),
    
    # Панель управления для сотрудников
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('statistics/', views.statistics_view, name='statistics'),
    path('applications/<int:pk>/enroll/', views.enroll_applicant, name='enroll_applicant'),
    # Заявки - ИСПРАВЛЕНО: добавлен .as_view()
    path('applications/', views.ApplicationListView.as_view(), name='application_list'),
    path('applications/<int:pk>/', views.ApplicationDetailView.as_view(), name='application_detail'),
    path('applications/<int:pk>/review/', views.review_application, name='review_application'),
    path('applications/<int:application_id>/upload-document/', views.upload_document, name='upload_document'),
    
    # Специальности
    path('specialities/', views.SpecialityListView.as_view(), name='speciality_list'),
    path('specialities/create/', views.SpecialityCreateView.as_view(), name='speciality_create'),
    path('specialities/<int:pk>/edit/', views.SpecialityUpdateView.as_view(), name='speciality_update'),
    path('specialities/<int:pk>/delete/', views.SpecialityDeleteView.as_view(), name='speciality_delete'),
]