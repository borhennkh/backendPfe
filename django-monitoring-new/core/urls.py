from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/start/', include('start_app.urls')),
    path('api/commands/', include('commands.urls')),
    path('api/reports/', include('reports.urls')),
]