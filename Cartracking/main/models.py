from django.db import models
from django.utils import timezone


class Device(models.Model):
	name = models.CharField(max_length=120, blank=True)
	identifier = models.CharField(max_length=120, unique=True)
	api_token = models.CharField(max_length=128, blank=True, help_text='Optional token for device auth')
	last_seen = models.DateTimeField(null=True, blank=True)
	lat = models.FloatField(null=True, blank=True)
	lng = models.FloatField(null=True, blank=True)
	speed = models.FloatField(null=True, blank=True, default=0, help_text='Speed in km/h')

	def __str__(self):
		return self.name or self.identifier

	def update_location(self, lat, lng, speed=None):
		self.lat = lat
		self.lng = lng
		if speed is not None:
			self.speed = speed
		self.last_seen = timezone.now()
		self.save()


class Location(models.Model):
	device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='locations')
	lat = models.FloatField()
	lng = models.FloatField()
	accuracy = models.FloatField(null=True, blank=True)
	speed = models.FloatField(null=True, blank=True, help_text='Speed in km/h')
	recorded_at = models.DateTimeField(default=timezone.now)

	class Meta:
		ordering = ['-recorded_at']

	def __str__(self):
		return f"{self.device.identifier} @ {self.recorded_at.isoformat()}"

class Alert(models.Model):
	ALERT_TYPES = [
		('stationary', 'Stationary Too Long'),
		('offline', 'Device Offline'),
		('speed', 'Speed Violation'),
		('geofence', 'Geofence Breach'),
	]

	device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='alerts')
	alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
	message = models.TextField()
	created_at = models.DateTimeField(auto_now_add=True)
	resolved = models.BooleanField(default=False)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return f"{self.device.identifier}: {self.alert_type} - {self.message}"


class Driver(models.Model):
	name = models.CharField(max_length=100)
	image = models.ImageField(upload_to='drivers/', blank=True, null=True)
	device = models.OneToOneField(
		Device,
		on_delete=models.SET_NULL,
		related_name='driver',
		blank=True,
		null=True,
	)

	def __str__(self):
		return self.name


class User(models.Model):
	name = models.CharField(max_length=100, unique=True)
	face_image = models.ImageField(upload_to='faces/', blank=True, null=True)
	face_embedding = models.JSONField(blank=True, null=True)  # Store face embedding vector from DeepFace
	is_active = models.BooleanField(default=True)
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return self.name