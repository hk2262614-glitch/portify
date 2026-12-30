from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Stores SaaS subscription tier metadata for a user.

    Paid plans remain inactive for self-service checkout until a legitimate
    payment gateway is configured via environment variables.
    """

    PLAN_FREE = 'free'
    PLAN_PREMIUM = 'premium'
    PLAN_CHOICES = [
        (PLAN_FREE, 'Free'),
        (PLAN_PREMIUM, 'Premium'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default=PLAN_FREE)
    payment_customer_id = models.CharField(max_length=120, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_premium(self) -> bool:
        return self.plan == self.PLAN_PREMIUM

    @property
    def max_portfolios(self) -> int | None:
        return None if self.is_premium else 1

    def __str__(self) -> str:
        return f'{self.user.username} ({self.get_plan_display()})'
