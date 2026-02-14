# applicants/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
import random
import string
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender='applicants.Application')
def create_user_on_approval(sender, instance, created, **kwargs):
    """
    Автоматическое создание пользователя при одобрении заявки
    """
    # Логируем каждое сохранение для отладки
    logger.info(f"Сигнал сработал для заявки #{instance.application_number}, created={created}, status={instance.status}")
    
    # Проверяем, что заявка была ОДОБРЕНА (статус 'approved')
    # и что пользователь еще не создан
    if instance.status == 'approved' and not hasattr(instance, 'registered_user'):
        logger.info(f"Обнаружена одобренная заявка #{instance.application_number}, создаем пользователя...")
        
        # Генерируем логин
        base_username = f"{instance.last_name.lower()}.{instance.first_name.lower()}"
        username = base_username
        counter = 1
        
        # Проверяем уникальность логина
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1
        
        # Генерируем пароль
        password = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
        
        try:
            # Создаем пользователя
            user = User.objects.create_user(
                username=username,
                email=instance.email,
                password=password,
                first_name=instance.first_name,
                last_name=instance.last_name
            )
            logger.info(f"Пользователь {username} создан успешно")
            
            # Создаем профиль
            from .models import UserProfile
            profile = UserProfile.objects.create(
                user=user,
                role='applicant',
                phone=instance.phone
            )
            logger.info(f"Профиль для пользователя {username} создан")
            
            # Создаем запись абитуриента
            from .models import Applicant
            applicant = Applicant.objects.create(
                user=user,
                application=instance
            )
            logger.info(f"Запись абитуриента для заявки #{instance.application_number} создана")
            
            # Отправляем email
            send_registration_email(instance, username, password)
            
            # Обновляем статус заявки на 'registered'
            # Используем update() чтобы избежать повторного срабатывания сигнала
            from .models import Application
            Application.objects.filter(pk=instance.pk).update(status='registered')
            logger.info(f"Статус заявки #{instance.application_number} изменен на 'registered'")
            
            print(f"\n✅ АВТОМАТИЧЕСКАЯ РЕГИСТРАЦИЯ ЗАВЕРШЕНА!")
            print(f"   Заявка: #{instance.application_number}")
            print(f"   Логин: {username}")
            print(f"   Пароль: {password}")
            print(f"   Email: {instance.email}\n")
            
        except Exception as e:
            logger.error(f"Ошибка при создании пользователя для заявки #{instance.application_number}: {e}")
            print(f"\n❌ ОШИБКА РЕГИСТРАЦИИ: {e}\n")

def send_registration_email(application, username, password):
    """
    Отправка email с данными для входа
    """
    subject = f"Ваша заявка одобрена! Данные для входа в личный кабинет"
    
    message = f"""
Здравствуйте, {application.first_name} {application.middle_name or ''}!

Ваша заявка на поступление #{application.application_number} была одобрена.

Теперь вы можете войти в личный кабинет абитуриента для отслеживания статуса зачисления.

Данные для входа:
Логин: {username}
Пароль: {password}

Ссылка для входа: {settings.BASE_URL}/accounts/login/

Важно: измените пароль после первого входа в систему!

С уважением,
Приемная комиссия {settings.INSTITUTION_NAME}
    """
    
    try:
        # Для разработки выводим письмо в консоль
        print("\n📧 ОТПРАВЛЕНО ПИСЬМО НА ПОЧТУ:")
        print(f"   Получатель: {application.email}")
        print(f"   Тема: {subject}")
        print(f"   Сообщение:\n{message}")
        print("-" * 60 + "\n")
        
        # В продакшене раскомментируйте для реальной отправки:
        # send_mail(
        #     subject,
        #     message,
        #     settings.DEFAULT_FROM_EMAIL,
        #     [application.email],
        #     fail_silently=False,
        # )
    except Exception as e:
        logger.error(f"Ошибка отправки email для заявки #{application.application_number}: {e}")
        print(f"\n❌ ОШИБКА ОТПРАВКИ EMAIL: {e}\n")