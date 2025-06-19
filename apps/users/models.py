from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth.validators import UnicodeUsernameValidator
from apps.institutions.models import Institution

class User(AbstractUser):
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=150, validators=[UnicodeUsernameValidator()],)
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name='admin',
        null=True,
        blank=True
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']