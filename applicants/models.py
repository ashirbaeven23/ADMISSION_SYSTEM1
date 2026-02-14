from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator, FileExtensionValidator
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
import os
import uuid

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Администратор'),
        ('curator', 'Куратор'),
        ('operator', 'Оператор ПК'),
        ('applicant', 'Абитуриент'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='applicant', verbose_name="Роль")
    phone = models.CharField(max_length=17, blank=True, verbose_name="Телефон")
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name="Аватар")
    
    managed_specialities = models.ManyToManyField(
        'Speciality', 
        blank=True, 
        verbose_name="Курируемые специальности",
        related_name='curators'
    )
    
    applicant_application = models.OneToOneField(
        'Application',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Заявка абитуриента",
        related_name='registered_user'
    )
    
    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"
    
    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_curator(self):
        return self.role == 'curator'
    
    def is_operator(self):
        return self.role == 'operator'
    
    def is_applicant(self):
        return self.role == 'applicant'

class Speciality(models.Model):
    code = models.CharField(max_length=20, unique=True, verbose_name="Код специальности")
    name = models.CharField(max_length=200, verbose_name="Название специальности")
    budget_places = models.IntegerField(default=0, verbose_name="Бюджетных мест")
    contract_places = models.IntegerField(default=0, verbose_name="Контрактных мест")
    description = models.TextField(blank=True, verbose_name="Описание")
    tuition_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Стоимость обучения (в год)")
    duration_years = models.IntegerField(default=3, verbose_name="Срок обучения (лет)")
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Специальность"
        verbose_name_plural = "Специальности"
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    def budget_filled(self):
        from .models import Applicant
        return Applicant.objects.filter(
            application__speciality=self, 
            application__funding_type='budget',
            application__status='registered'
        ).count()
    
    def contract_filled(self):
        from .models import Applicant
        return Applicant.objects.filter(
            application__speciality=self, 
            application__funding_type='contract',
            application__status='registered'
        ).count()
    
    def budget_available(self):
        return max(0, self.budget_places - self.budget_filled())
    
    def contract_available(self):
        return max(0, self.contract_places - self.contract_filled())

class Application(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Черновик'),
        ('submitted', 'Подана'),
        ('review', 'На проверке'),
        ('approved', 'Одобрена'),
        ('rejected', 'Отклонена'),
        ('registered', 'Зарегистрирована'),
    ]
    
    FUNDING_CHOICES = [
        ('budget', 'Бюджет'),
        ('contract', 'Контракт'),
    ]
    
    application_number = models.CharField(max_length=20, unique=True, verbose_name="Номер заявки", editable=False)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name="Статус")
    
    last_name = models.CharField(max_length=100, verbose_name="Фамилия")
    first_name = models.CharField(max_length=100, verbose_name="Имя")
    middle_name = models.CharField(max_length=100, blank=True, verbose_name="Отчество")
    
    birth_date = models.DateField(verbose_name="Дата рождения")
    gender = models.CharField(max_length=10, choices=[('male', 'Мужской'), ('female', 'Женский')], verbose_name="Пол")
    
    phone_regex = RegexValidator(
        regex=r'^\+?7?\d{10,11}$',
        message="Номер телефона должен быть в формате: '+79991234567'"
    )
    phone = models.CharField(validators=[phone_regex], max_length=17, verbose_name="Телефон")
    email = models.EmailField(verbose_name="Email")
    
    passport_series = models.CharField(max_length=10, verbose_name="Серия паспорта")
    passport_number = models.CharField(max_length=10, verbose_name="Номер паспорта")
    passport_issued_by = models.CharField(max_length=300, verbose_name="Кем выдан")
    passport_issued_date = models.DateField(verbose_name="Дата выдачи")
    
    address = models.CharField(max_length=300, verbose_name="Адрес проживания")
    city = models.CharField(max_length=100, verbose_name="Город")
    
    education_document = models.CharField(
        max_length=200,
        default="Аттестат о среднем общем образовании",
        verbose_name="Документ об образовании"
    )
    document_number = models.CharField(max_length=50, verbose_name="Номер документа")
    graduation_year = models.IntegerField(default=2024, verbose_name="Год окончания")
    school_name = models.CharField(max_length=300, verbose_name="Название учебного заведения")
    
    speciality = models.ForeignKey(Speciality, on_delete=models.PROTECT, verbose_name="Специальность")
    funding_type = models.CharField(max_length=10, choices=FUNDING_CHOICES, default='budget', verbose_name="Форма обучения")
    
    math_score = models.IntegerField(default=0, verbose_name="Математика")
    russian_score = models.IntegerField(default=0, verbose_name="Русский язык")
    physics_score = models.IntegerField(default=0, blank=True, null=True, verbose_name="Физика")
    informatics_score = models.IntegerField(default=0, blank=True, null=True, verbose_name="Информатика")
    chemistry_score = models.IntegerField(default=0, blank=True, null=True, verbose_name="Химия")
    total_score = models.IntegerField(default=0, verbose_name="Суммарный балл", editable=False)
    
    has_medal = models.BooleanField(default=False, verbose_name="Имеет медаль")
    is_orphan = models.BooleanField(default=False, verbose_name="Сирота")
    is_disabled = models.BooleanField(default=False, verbose_name="Инвалид")
    is_priority = models.BooleanField(default=False, verbose_name="Приоритетная категория")
    
    applicant_comment = models.TextField(blank=True, verbose_name="Комментарий абитуриента")
    admin_comment = models.TextField(blank=True, verbose_name="Комментарий администратора")
    
    reviewed_by = models.ForeignKey(
        User, 
        null=True, 
        blank=True, 
        on_delete=models.SET_NULL, 
        related_name='reviewed_applications',
        verbose_name="Проверил"
    )
    
    class Meta:
        verbose_name = "Заявка на поступление"
        verbose_name_plural = "Заявки на поступление"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Заявка #{self.application_number} - {self.last_name} {self.first_name}"
    
    def save(self, *args, **kwargs):
        if not self.application_number:
            timestamp = timezone.now().strftime('%Y%m%d')
            random_num = uuid.uuid4().hex[:6].upper()
            self.application_number = f"APP-{timestamp}-{random_num}"
        
        self.total_score = self.math_score + self.russian_score
        if self.physics_score:
            self.total_score += self.physics_score
        if self.informatics_score:
            self.total_score += self.informatics_score
        if self.chemistry_score:
            self.total_score += self.chemistry_score
        
        super().save(*args, **kwargs)
    
    def get_status_badge_class(self):
        status_classes = {
            'draft': 'badge bg-secondary',
            'submitted': 'badge bg-primary',
            'review': 'badge bg-warning text-dark',
            'approved': 'badge bg-success',
            'rejected': 'badge bg-danger',
            'registered': 'badge bg-info text-dark',
        }
        return status_classes.get(self.status, 'badge bg-secondary')
    
    def get_full_name(self):
        return f"{self.last_name} {self.first_name} {self.middle_name or ''}".strip()

class Document(models.Model):
    DOCUMENT_TYPES = [
        ('passport', 'Паспорт (разворот с фото)'),
        ('registration', 'Паспорт (прописка)'),
        ('diploma', 'Аттестат/Диплом'),
        ('diploma_appendix', 'Приложение к аттестату/диплому'),
        ('photo', 'Фотография 3х4'),
        ('certificate', 'Справка с места жительства'),
        ('snils', 'СНИЛС'),
        ('inn', 'ИНН'),
        ('other', 'Другое'),
    ]
    
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='documents', verbose_name="Заявка")
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES, verbose_name="Тип документа")
    file = models.FileField(
        upload_to='applications/documents/%Y/%m/%d/',
        verbose_name="Файл",
        validators=[
            FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx'])
        ]
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата загрузки")
    is_verified = models.BooleanField(default=False, verbose_name="Проверен")
    
    class Meta:
        verbose_name = "Документ заявки"
        verbose_name_plural = "Документы заявки"
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.get_document_type_display()} - {self.application}"
    
    def file_size(self):
        if self.file:
            return f"{self.file.size / (1024*1024):.2f} МБ"
        return "0 МБ"

class Applicant(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В обработке'),
        ('accepted', 'Зачислен'),
        ('rejected', 'Отклонен'),
    ]
    
    FUNDING_CHOICES = [
        ('budget', 'Бюджет'),
        ('contract', 'Контракт'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='applicant_profile', verbose_name="Пользователь")
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name='accepted_applicant', verbose_name="Заявка")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name="Статус")
    enrolled_date = models.DateField(null=True, blank=True, verbose_name="Дата зачисления")
    student_id = models.CharField(max_length=20, blank=True, verbose_name="Номер студенческого")
    
    class Meta:
        verbose_name = "Абитуриент"
        verbose_name_plural = "Абитуриенты"
        ordering = ['-application__created_at']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.application.speciality.code}"
    
    def get_status_badge_class(self):
        status_classes = {
            'new': 'badge bg-secondary',
            'processing': 'badge bg-warning text-dark',
            'accepted': 'badge bg-success',
            'rejected': 'badge bg-danger',
        }
        return status_classes.get(self.status, 'badge bg-secondary')