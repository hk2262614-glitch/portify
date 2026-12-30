"""Root URL configuration for Portify AI."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from portfolios import views as portfolio_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', portfolio_views.landing_view, name='landing'),
    path('pricing/', portfolio_views.pricing_view, name='pricing'),
    path('accounts/', include(('accounts.urls', 'accounts'), namespace='accounts')),
    path('p/<slug:slug>/', portfolio_views.public_portfolio_view, name='public_portfolio'),
    path('', include(('portfolios.urls', 'portfolios'), namespace='portfolios')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
