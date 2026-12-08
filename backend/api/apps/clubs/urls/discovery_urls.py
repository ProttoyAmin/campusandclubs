"""Search and discovery."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.club import clubs_by_origin, recommended_clubs, search_clubs, trending_clubs

urlpatterns: list[URLPattern | URLResolver] = [
    #     # ==================== SEARCH & DISCOVERY ====================
    path('recommended/', recommended_clubs, name='recommended_clubs'),
    path('search/', search_clubs, name='search_clubs'),  # NEW
    path('trending/', trending_clubs, name='trending_clubs'),  # NEW
    #     path('categories/', views.club_categories, name='club_categories'),  # NEW
    path('origin/<str:origin>/', clubs_by_origin, name='clubs_by_origin'),  # NEW
]
