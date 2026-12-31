from django.conf import settings
from django.db import models


class DesignProject(models.Model):
    """Сохранённый 3D-проект помещения."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="design_projects",
        blank=True,
        null=True,
        verbose_name="Пользователь",
    )
    session_key = models.CharField(
        "Ключ сессии",
        max_length=64,
        blank=True,
        null=True,
        db_index=True,
        help_text="Используется для сохранения проектов гостей",
    )
    name = models.CharField("Название проекта", max_length=200, default="Мой дизайн")

    room_width = models.DecimalField(
        "Ширина комнаты (м)", max_digits=6, decimal_places=2, default=3.00
    )
    room_depth = models.DecimalField(
        "Глубина комнаты (м)", max_digits=6, decimal_places=2, default=2.50
    )
    room_height = models.DecimalField(
        "Высота комнаты (м)", max_digits=6, decimal_places=2, default=2.70
    )

    config = models.JSONField(
        "Конфигурация",
        default=dict,
        blank=True,
        help_text="Поверхности, выбранные товары, параметры текстур",
    )

    total_area = models.DecimalField(
        "Общая площадь (м²)", max_digits=10, decimal_places=2, default=0
    )
    total_price = models.DecimalField(
        "Общая стоимость (₽)", max_digits=14, decimal_places=2, default=0
    )

    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        verbose_name = "3D-проект"
        verbose_name_plural = "3D-проекты"
        ordering = ["-updated_at"]

    def __str__(self):
        owner = self.user.username if self.user else (self.session_key or "гость")
        return f"#{self.pk} {self.name} ({owner})"