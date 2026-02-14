from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.db.models import Count, Avg
from django.utils import timezone
from .models import Application, Document, Applicant, Speciality, UserProfile
from .forms import ApplicationForm, DocumentForm, ApplicationReviewForm, SpecialityForm
from .decorators import role_required

# ========== Публичные представления ==========

class ApplicationCreateView(CreateView):
    model = Application
    form_class = ApplicationForm
    template_name = 'applicants/application_form.html'
    success_url = reverse_lazy('applicants:application_submitted')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session['last_application_number'] = self.object.application_number
        messages.success(self.request, f'Заявка успешно подана! Номер заявки: {self.object.application_number}')
        return response

def application_submitted(request):
    application_number = request.session.get('last_application_number', '')
    if application_number:
        del request.session['last_application_number']
    return render(request, 'applicants/application_submitted.html', {
        'application_number': application_number
    })

class ApplicationStatusView(DetailView):
    model = Application
    template_name = 'applicants/application_status.html'
    context_object_name = 'application'
    
    def get_object(self):
        application_number = self.request.GET.get('number')
        email = self.request.GET.get('email')
        
        if application_number:
            return get_object_or_404(Application, application_number=application_number)
        elif email:
            applications = Application.objects.filter(email=email).order_by('-created_at')[:5]
            if applications:
                return applications[0]
        return None

# ========== Представления для авторизованных пользователей ==========

@login_required
def dashboard_view(request):
    applications = Application.objects.all()
    if request.user.profile.role == 'curator':
        specialities = request.user.profile.managed_specialities.all()
        applications = applications.filter(speciality__in=specialities)
    
    total_applications = applications.count()
    submitted = applications.filter(status='submitted').count()
    approved = applications.filter(status='approved').count()
    rejected = applications.filter(status='rejected').count()
    registered = applications.filter(status='registered').count()
    
    specialities_stats = []
    specialities_qs = Speciality.objects.all()
    if request.user.profile.role == 'curator':
        specialities_qs = request.user.profile.managed_specialities.all()
    
    for speciality in specialities_qs:
        count = Application.objects.filter(speciality=speciality).count()
        approved_count = Application.objects.filter(speciality=speciality, status='approved').count()
        specialities_stats.append({
            'speciality': speciality,
            'total': count,
            'approved': approved_count,
        })
    
    top_applicants = applications.order_by('-total_score')[:5]
    recent_applications = applications.order_by('-created_at')[:10]
    
    avg_total = applications.aggregate(Avg('total_score'))['total_score__avg'] or 0
    avg_total = round(avg_total, 1)
    
    budget_count = applications.filter(funding_type='budget').count()
    contract_count = applications.filter(funding_type='contract').count()
    
    context = {
        'total_applications': total_applications,
        'submitted': submitted,
        'approved': approved,
        'rejected': rejected,
        'registered': registered,
        'budget_count': budget_count,
        'contract_count': contract_count,
        'avg_total': avg_total,
        'specialities_stats': specialities_stats,
        'top_applicants': top_applicants,
        'recent_applications': recent_applications,
    }
    
    return render(request, 'applicants/dashboard.html', context)

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required(['admin', 'curator', 'operator']), name='dispatch')
class ApplicationListView(ListView):
    model = Application
    template_name = 'applicants/application_list.html'
    context_object_name = 'applications'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Application.objects.all().select_related('speciality')
        
        if self.request.user.profile.role == 'curator':
            specialities = self.request.user.profile.managed_specialities.all()
            queryset = queryset.filter(speciality__in=specialities)
        
        status = self.request.GET.get('status')
        speciality = self.request.GET.get('speciality')
        funding_type = self.request.GET.get('funding_type')
        
        if status:
            queryset = queryset.filter(status=status)
        if speciality:
            queryset = queryset.filter(speciality_id=speciality)
        if funding_type:
            queryset = queryset.filter(funding_type=funding_type)
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        if self.request.user.profile.role == 'curator':
            context['specialities'] = self.request.user.profile.managed_specialities.all()
        else:
            context['specialities'] = Speciality.objects.all()
        
        context['selected_status'] = self.request.GET.get('status', '')
        context['selected_speciality'] = self.request.GET.get('speciality', '')
        context['selected_funding_type'] = self.request.GET.get('funding_type', '')
        
        return context

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required(['admin', 'curator', 'operator']), name='dispatch')
class ApplicationDetailView(DetailView):
    model = Application
    template_name = 'applicants/application_detail.html'
    context_object_name = 'application'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['documents'] = self.object.documents.all()
        context['today'] = timezone.now().date()
        return context

@login_required
@role_required(['admin', 'curator'])
def review_application(request, pk):
    application = get_object_or_404(Application, pk=pk)
    
    if request.user.profile.role == 'curator':
        if application.speciality not in request.user.profile.managed_specialities.all():
            messages.error(request, "Вы не можете обрабатывать заявки не своей специальности!")
            return redirect('applicants:application_list')
    
    if request.method == 'POST':
        form = ApplicationReviewForm(request.POST, instance=application)
        if form.is_valid():
            application = form.save(commit=False)
            application.reviewed_by = request.user
            application.save()
            
            status_text = {
                'approved': 'одобрена',
                'rejected': 'отклонена',
                'review': 'отправлена на доработку'
            }
            
            messages.success(request, f'Заявка #{application.application_number} {status_text.get(application.status, "обработана")}')
            return redirect('applicants:application_list')
    else:
        form = ApplicationReviewForm(instance=application)
    
    return render(request, 'applicants/application_review.html', {
        'application': application,
        'form': form,
    })

@login_required
@role_required(['admin', 'curator', 'operator'])
def upload_document(request, application_id):
    application = get_object_or_404(Application, pk=application_id)
    
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.application = application
            document.save()
            messages.success(request, 'Документ успешно загружен!')
            return redirect('applicants:application_detail', pk=application_id)
    else:
        form = DocumentForm()
    
    return render(request, 'applicants/document_upload.html', {
        'form': form,
        'application': application,
    })

@login_required
@role_required(['applicant'])
def applicant_dashboard(request):
    try:
        applicant = request.user.applicant_profile
        application = applicant.application
    except:
        messages.error(request, "Ваш профиль не настроен корректно. Обратитесь в приемную комиссию.")
        return redirect('applicants:dashboard')
    
    applicants_same_speciality = Application.objects.filter(
        speciality=application.speciality,
        funding_type=application.funding_type,
        status__in=['approved', 'registered']
    ).order_by('-total_score')
    
    applicant_rank = list(applicants_same_speciality).index(application) + 1 if application in applicants_same_speciality else None
    total_applicants = applicants_same_speciality.count()
    
    return render(request, 'applicants/applicant_dashboard.html', {
        'applicant': applicant,
        'application': application,
        'applicant_rank': applicant_rank,
        'total_applicants': total_applicants,
    })

# ========== Статистика ==========

@login_required
@role_required(['admin', 'curator', 'operator'])
def statistics_view(request):
    applications = Application.objects.all()
    
    if request.user.profile.role == 'curator':
        specialities = request.user.profile.managed_specialities.all()
        applications = applications.filter(speciality__in=specialities)
    
    total_applications = applications.count()
    submitted = applications.filter(status='submitted').count()
    approved = applications.filter(status='approved').count()
    rejected = applications.filter(status='rejected').count()
    registered = applications.filter(status='registered').count()
    
    budget_count = applications.filter(funding_type='budget').count()
    contract_count = applications.filter(funding_type='contract').count()
    
    avg_math = applications.aggregate(Avg('math_score'))['math_score__avg'] or 0
    avg_russian = applications.aggregate(Avg('russian_score'))['russian_score__avg'] or 0
    avg_total = applications.aggregate(Avg('total_score'))['total_score__avg'] or 0
    
    specialities_stats = []
    specialities_qs = Speciality.objects.all()
    if request.user.profile.role == 'curator':
        specialities_qs = request.user.profile.managed_specialities.all()
    
    for speciality in specialities_qs:
        count = Application.objects.filter(speciality=speciality).count()
        approved_count = Application.objects.filter(speciality=speciality, status='approved').count()
        budget_filled = Application.objects.filter(speciality=speciality, funding_type='budget', status='approved').count()
        contract_filled = Application.objects.filter(speciality=speciality, funding_type='contract', status='approved').count()
        
        specialities_stats.append({
            'speciality': speciality,
            'total': count,
            'approved': approved_count,
            'budget_filled': budget_filled,
            'budget_available': speciality.budget_available(),
            'contract_filled': contract_filled,
            'contract_available': speciality.contract_available(),
        })
    
    context = {
        'total_applications': total_applications,
        'submitted': submitted,
        'approved': approved,
        'rejected': rejected,
        'registered': registered,
        'budget_count': budget_count,
        'contract_count': contract_count,
        'avg_math': round(avg_math, 2),
        'avg_russian': round(avg_russian, 2),
        'avg_total': round(avg_total, 2),
        'specialities_stats': specialities_stats,
    }
    
    return render(request, 'applicants/statistics.html', context)

# ========== Управление специальностями ==========

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required(['admin']), name='dispatch')
class SpecialityListView(ListView):
    model = Speciality
    template_name = 'applicants/speciality_list.html'
    context_object_name = 'specialities'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for speciality in context['specialities']:
            speciality.budget_filled_count = speciality.budget_filled()
            speciality.contract_filled_count = speciality.contract_filled()
        return context

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required(['admin']), name='dispatch')
class SpecialityCreateView(CreateView):
    model = Speciality
    form_class = SpecialityForm
    template_name = 'applicants/speciality_form.html'
    success_url = reverse_lazy('applicants:speciality_list')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Специальность {self.object} успешно добавлена!')
        return response

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required(['admin']), name='dispatch')
class SpecialityUpdateView(UpdateView):
    model = Speciality
    form_class = SpecialityForm
    template_name = 'applicants/speciality_form.html'
    success_url = reverse_lazy('applicants:speciality_list')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Специальность {self.object} успешно обновлена!')
        return response

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required(['admin']), name='dispatch')
class SpecialityDeleteView(DeleteView):
    model = Speciality
    template_name = 'applicants/speciality_confirm_delete.html'
    success_url = reverse_lazy('applicants:speciality_list')
    
    def delete(self, request, *args, **kwargs):
        speciality = self.get_object()
        messages.success(request, f'Специальность {speciality} успешно удалена!')
        return super().delete(request, *args, **kwargs)
@login_required
@role_required(['admin', 'curator'])
def enroll_applicant(request, pk):
    """
    Зачисление абитуриента
    """
    application = get_object_or_404(Application, pk=pk)
    
    # Проверка прав доступа для куратора
    if request.user.profile.role == 'curator':
        if application.speciality not in request.user.profile.managed_specialities.all():
            messages.error(request, "Вы не можете зачислять абитуриентов не своей специальности!")
            return redirect('applicants:application_detail', pk=pk)
    
    # Проверка статуса заявки
    if application.status != 'approved':
        messages.error(request, "Можно зачислять только одобренные заявки!")
        return redirect('applicants:application_detail', pk=pk)
    
    # Проверка наличия мест
    if application.funding_type == 'budget':
        if application.speciality.budget_filled() >= application.speciality.budget_places:
            messages.error(request, "Нет свободных бюджетных мест!")
            return redirect('applicants:application_detail', pk=pk)
    else:  # contract
        if application.speciality.contract_filled() >= application.speciality.contract_places:
            messages.error(request, "Нет свободных контрактных мест!")
            return redirect('applicants:application_detail', pk=pk)
    
    if request.method == 'POST':
        # Зачисляем абитуриента
        application.status = 'registered'
        application.enrolled_at = timezone.now()
        application.enrolled_by = request.user
        application.save()
        
        messages.success(
            request, 
            f'Абитуриент {application.last_name} {application.first_name} успешно зачислен!'
        )
        return redirect('applicants:application_detail', pk=pk)
    
    # Если GET запрос - показываем страницу подтверждения
    return render(request, 'applicants/enroll_confirm.html', {
        'application': application
    })