# applicants/admin.py

from django.contrib import admin
from django.utils.html import format_html
from .models import Application, Document, Applicant, Speciality, UserProfile

@admin.register(Speciality)
class SpecialityAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'budget_places', 'contract_places', 'budget_available', 'contract_available', 'is_active']
    list_filter = ['is_active', 'duration_years']
    search_fields = ['code', 'name']
    list_editable = ['is_active']
    fieldsets = (
        ('Основная информация', {
            'fields': ('code', 'name', 'description')
        }),
        ('Учебный план', {
            'fields': ('duration_years', 'tuition_fee')
        }),
        ('Квоты', {
            'fields': ('budget_places', 'contract_places')
        }),
        ('Статус', {
            'fields': ('is_active',)
        }),
    )
    
    def budget_available(self, obj):
        return obj.budget_available()
    budget_available.short_description = 'Свободно бюджет'
    
    def contract_available(self, obj):
        return obj.contract_available()
    contract_available.short_description = 'Свободно контракт'

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['application_number', 'get_full_name', 'speciality_code', 'total_score', 'status_badge', 'created_at']
    list_filter = ['status', 'funding_type', 'speciality', 'created_at']
    search_fields = ['last_name', 'first_name', 'middle_name', 'application_number', 'email', 'phone']
    date_hierarchy = 'created_at'
    readonly_fields = ['application_number', 'total_score', 'created_at', 'updated_at']
    fieldsets = (
        ('Заявка', {
            'fields': ('application_number', 'status', 'admin_comment')
        }),
        ('Личные данные', {
            'fields': ('last_name', 'first_name', 'middle_name', 'birth_date', 'gender')
        }),
        ('Контакты', {
            'fields': ('phone', 'email', 'address', 'city')
        }),
        ('Паспортные данные', {
            'fields': ('passport_series', 'passport_number', 'passport_issued_by', 'passport_issued_date')
        }),
        ('Образование', {
            'fields': ('school_name', 'graduation_year', 'education_document', 'document_number')
        }),
        ('Специальность и форма обучения', {
            'fields': ('speciality', 'funding_type')
        }),
        ('Баллы ЕГЭ', {
            'fields': ('math_score', 'russian_score', 'physics_score', 'informatics_score', 'chemistry_score', 'total_score')
        }),
        ('Льготы', {
            'fields': ('has_medal', 'is_orphan', 'is_disabled', 'is_priority')
        }),
        ('Дополнительно', {
            'fields': ('applicant_comment', 'reviewed_by', 'created_at', 'updated_at')
        }),
    )
    
    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'ФИО'
    get_full_name.admin_order_field = 'last_name'
    
    def speciality_code(self, obj):
        return obj.speciality.code
    speciality_code.short_description = 'Код специальности'
    
    def status_badge(self, obj):
        badges = {
            'draft': '<span class="badge bg-secondary">Черновик</span>',
            'submitted': '<span class="badge bg-primary">Подана</span>',
            'review': '<span class="badge bg-warning text-dark">На проверке</span>',
            'approved': '<span class="badge bg-success">Одобрена</span>',
            'rejected': '<span class="badge bg-danger">Отклонена</span>',
            'registered': '<span class="badge bg-info text-dark">Зарегистрирована</span>',
        }
        return format_html(badges.get(obj.status, obj.status))
    status_badge.short_description = 'Статус'
    status_badge.allow_tags = True

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['application_number', 'document_type_display', 'file_link', 'file_size_display', 'is_verified', 'uploaded_at']
    list_filter = ['is_verified', 'document_type', 'uploaded_at']
    search_fields = ['application__last_name', 'application__first_name', 'application__application_number']
    list_editable = ['is_verified']
    readonly_fields = ['uploaded_at']
    
    def application_number(self, obj):
        return obj.application.application_number
    application_number.short_description = 'Номер заявки'
    application_number.admin_order_field = 'application__application_number'
    
    def document_type_display(self, obj):
        return obj.get_document_type_display()
    document_type_display.short_description = 'Тип документа'
    
    def file_link(self, obj):
        if obj.file:
            return format_html('<a href="{}" target="_blank" class="btn btn-sm btn-outline-primary"><i class="bi bi-download"></i> Скачать</a>', obj.file.url)
        return "-"
    file_link.short_description = 'Файл'
    
    def file_size_display(self, obj):
        return obj.file_size()
    file_size_display.short_description = 'Размер'

@admin.register(Applicant)
class ApplicantAdmin(admin.ModelAdmin):
    list_display = ['user_full_name', 'application_number', 'speciality', 'status_badge', 'enrolled_date']
    list_filter = ['status', 'application__speciality']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'application__application_number']
    readonly_fields = ['user', 'application']
    
    def user_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    user_full_name.short_description = 'Пользователь'
    
    def application_number(self, obj):
        return obj.application.application_number
    application_number.short_description = 'Номер заявки'
    
    def speciality(self, obj):
        return obj.application.speciality.code
    speciality.short_description = 'Специальность'
    
    def status_badge(self, obj):
        badges = {
            'new': '<span class="badge bg-secondary">Новый</span>',
            'processing': '<span class="badge bg-warning text-dark">В обработке</span>',
            'accepted': '<span class="badge bg-success">Зачислен</span>',
            'rejected': '<span class="badge bg-danger">Отклонен</span>',
        }
        return format_html(badges.get(obj.status, obj.status))
    status_badge.short_description = 'Статус'

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user_full_name', 'role_badge', 'phone', 'specialities_list']
    list_filter = ['role']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone']
    filter_horizontal = ['managed_specialities']
    
    def user_full_name(self, obj):
        return f"{obj.user.get_full_name()} ({obj.user.username})"
    user_full_name.short_description = 'Пользователь'
    
    def role_badge(self, obj):
        badges = {
            'admin': '<span class="badge bg-danger">Администратор</span>',
            'curator': '<span class="badge bg-warning text-dark">Куратор</span>',
            'operator': '<span class="badge bg-success">Оператор</span>',
            'applicant': '<span class="badge bg-primary">Абитуриент</span>',
        }
        return format_html(badges.get(obj.role, obj.role))
    role_badge.short_description = 'Роль'
    
    def specialities_list(self, obj):
        if obj.role == 'curator' and obj.managed_specialities.exists():
            return ", ".join([s.code for s in obj.managed_specialities.all()[:3]])
        return "-"
    specialities_list.short_description = 'Специальности'

# Настройка заголовка админки
admin.site.site_header = "Администрирование системы приема абитуриентов"
admin.site.site_title = "Админка приемной комиссии"
admin.site.index_title = "Управление данными"