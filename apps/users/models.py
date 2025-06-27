from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth.validators import UnicodeUsernameValidator
from apps.institutions.models import Institution

from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import random
import string


class User(AbstractUser):
    email = models.EmailField(max_length=191, unique=True)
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



User = get_user_model() # Obtenez votre modèle User (Admin ou Instituteur)

class PasswordResetOTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_otps')
    otp = models.CharField(max_length=6) # Le code numérique à 6 chiffres
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

def save(self, *args, **kwargs):
    if not self.id:  # Si c'est un nouvel objet
        if not self.otp:  # Générer un OTP SEULEMENT si non fourni
            import random, string
            self.otp = ''.join(random.choices(string.digits, k=6))
        if not self.expires_at:
            from django.utils import timezone
            self.expires_at = timezone.now() + timezone.timedelta(minutes=10)
    super().save(*args, **kwargs)

    
    def is_valid(self):
        return not self.is_used and self.expires_at > timezone.now()

    def __str__(self):
        return f"OTP for {self.user.email} (Code: {self.otp})"

    class Meta:
        ordering = ['-created_at'] # Ordonner par les plus récents
        verbose_name = "OTP de Réinitialisation de Mot de Passe"
        verbose_name_plural = "OTPs de Réinitialisation de Mot de Passe"