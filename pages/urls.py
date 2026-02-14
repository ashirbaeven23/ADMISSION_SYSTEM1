from django.urls import path
from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('specialties/', views.specialties_view, name='specialties'),
    path('contacts/', views.contacts_view, name='contacts'),
    path('about/', views.about_view, name='about'),
    path('how-to-apply/', views.how_to_apply_view, name='how_to_apply'),
    path('news/<int:pk>/', views.news_detail_view, name='news_detail'),
    

]