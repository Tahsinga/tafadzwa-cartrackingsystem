from django.contrib import admin
from .models import Device, Location, Alert, Driver

# Register your models here.
admin.site.register(Device)
admin.site.register(Location)
admin.site.register(Alert)
admin.site.register(Driver)
