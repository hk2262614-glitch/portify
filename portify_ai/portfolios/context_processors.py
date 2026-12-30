from django.conf import settings


def site_context(request):
    return {
        'SITE_NAME': 'Portify AI',
        'PAYMENT_GATEWAY_ENABLED': getattr(settings, 'PAYMENT_GATEWAY_ENABLED', False),
    }
