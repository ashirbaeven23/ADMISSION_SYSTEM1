from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView
from applicants.models import Speciality
from .models import News

class HomeView(TemplateView):
    """Главная страница сайта"""
    template_name = 'pages/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем специальности
        context['specialities'] = Speciality.objects.filter(is_active=True).order_by('code')
        
        # Получаем последние новости
        context['news'] = News.objects.filter(is_published=True)[:3]
        
        # Статистика
        context['total_specialities'] = Speciality.objects.filter(is_active=True).count()
        context['total_budget_places'] = sum([s.budget_places for s in Speciality.objects.filter(is_active=True)])
        context['total_contract_places'] = sum([s.contract_places for s in Speciality.objects.filter(is_active=True)])
        
        return context

def specialties_view(request):
    """Страница со специальностями"""
    specialities = Speciality.objects.filter(is_active=True).order_by('code')
    
    # Статистика по каждой специальности
    for speciality in specialities:
        speciality.budget_filled_count = speciality.budget_filled()
        speciality.contract_filled_count = speciality.contract_filled()
        speciality.budget_available_count = speciality.budget_available()
        speciality.contract_available_count = speciality.contract_available()
    
    return render(request, 'pages/specialties.html', {
        'specialities': specialities,
    })

def contacts_view(request):
    """Страница контактов"""
    return render(request, 'pages/contacts.html')

def about_view(request):
    """Страница 'О колледже'"""
    return render(request, 'pages/about.html')

def how_to_apply_view(request):
    """Страница 'Как поступить'"""
    return render(request, 'pages/how_to_apply.html')

def news_detail_view(request, pk):
    """Детальная страница новости"""
    news = get_object_or_404(News, pk=pk, is_published=True)
    return render(request, 'pages/news_detail.html', {
        'news': news,
    })
