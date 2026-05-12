from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/start/', include('start_app.urls')),
    path('api/commands/', include('commands.urls')),
    path('api/reports/', include('reports.urls')),

    # v2 gamification — does not collide with existing routes
    path('api/v2/gamification/', include('gamification.urls')),
    # AI Psychiatrist
    path('api/v2/psychiatrist/', include('psychiatrist.urls')),
]
