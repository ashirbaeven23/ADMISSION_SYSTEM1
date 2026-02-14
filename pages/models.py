from django.db import models
from django.utils import timezone

class PageContent(models.Model):
    """Контент публичных страниц"""
    
    PAGE_CHOICES = [
        ('about', 'О колледже'),
        ('contacts', 'Контакты'),
        ('how_to_apply', 'Как поступить'),
        ('admission_rules', 'Правила приема'),
    ]
    
    page_type = models.CharField(max_length=50, choices=PAGE_CHOICES, unique=True, verbose_name="Тип страницы")
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    content = models.TextField(verbose_name="Содержание")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Контент страницы"
        verbose_name_plural = "Контент страниц"
    
    def __str__(self):
        return self.get_page_type_display()

class News(models.Model):
    """Новости колледжа"""
    
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    content = models.TextField(verbose_name="Содержание")
    image = models.ImageField(upload_to='news/', blank=True, null=True, verbose_name="Изображение")
    is_published = models.BooleanField(default=True, verbose_name="Опубликовано")
    published_at = models.DateTimeField(default=timezone.now, verbose_name="Дата публикации")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    
    class Meta:
        verbose_name = "Новость"
        verbose_name_plural = "Новости"
        ordering = ['-published_at']
    
    def __str__(self):
        return self.title
    
    def get_short_content(self):
        """Краткое содержание для списка"""
        return self.content[:200] + '...' if len(self.content) > 200 else self.content