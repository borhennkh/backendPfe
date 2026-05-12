from django.urls import path
from . import views

urlpatterns = [
    path('register', views.register_device, name='register_device'),
    path('update-status', views.update_device_status, name='update_device_status'),
    path('devices/<str:parent_id>', views.get_devices, name='get_devices'),
    path('apps/<str:device_id>', views.installed_apps, name='installed_apps'),
]