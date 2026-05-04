"""
URL configuration for Cartracking project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from main import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    # API endpoints for device location reporting
    path('api/report-location/', views.report_location, name='report_location'),
    path('api/devices/', views.devices_api, name='devices_api'),
    path('api/history/', views.history_api, name='history_api'),
    path('api/distance/', views.distance_api, name='distance_api'),
    path('api/device-stats/', views.device_stats_api, name='device_stats_api'),
    path('api/alerts/', views.alerts_api, name='alerts_api'),
    path('api/alerts/resolve/', views.resolve_alert, name='resolve_alert'),
    path('api/device/delete/', views.delete_device, name='delete_device'),
]
