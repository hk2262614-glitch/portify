from django.urls import path

from . import views

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('portfolios/create/', views.create_portfolio_view, name='create'),
    path('portfolios/<int:pk>/questionnaire/', views.questionnaire_view, name='questionnaire'),
    path('portfolios/<int:pk>/editor/', views.editor_view, name='editor'),
    path('portfolios/<int:pk>/preview/', views.preview_portfolio_view, name='preview'),
    path('portfolios/<int:pk>/export/', views.export_portfolio_view, name='export'),
    path('portfolios/<int:pk>/publish/', views.toggle_publish_view, name='toggle_publish'),
    path('portfolios/<int:pk>/delete/', views.delete_portfolio_view, name='delete'),

    # JSON API endpoints (session auth + CSRF + owner authorization)
    path('api/portfolios/<int:pk>/autosave/', views.autosave_portfolio_api, name='api_autosave'),
    path('api/portfolios/<int:pk>/avatar/', views.upload_avatar_api, name='api_upload_avatar'),
    path('api/portfolios/<int:pk>/avatar/remove/', views.remove_avatar_api, name='api_remove_avatar'),
    path('api/portfolios/<int:pk>/items/<str:item_type>/', views.save_item_api, name='api_save_item'),
    path('api/portfolios/<int:pk>/items/<str:item_type>/<int:item_id>/delete/', views.delete_item_api, name='api_delete_item'),
]
