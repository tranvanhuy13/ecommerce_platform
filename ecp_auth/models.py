from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.
ROLE_CHOICES = [
    ("Customer", "Customer"),
    ("Vendor", "Vendor"),
]

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    last_logged_in = models.DateTimeField(default=timezone.now)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="Customer")
    def __str__(self):
        return f"Profile of {self.user.username} ({self.role})"