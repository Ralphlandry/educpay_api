from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import get_object_or_404

from rest_framework import serializers


from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.users.models import User
from apps.institutions.models import Institution
from apps.institutions.serializers import InstitutionSerializer

#mot de passe oublier
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import smart_str, force_bytes, DjangoUnicodeDecodeError
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.contrib.sites.shortcuts import get_current_site
from django.urls import reverse
from django.core.mail import EmailMessage
from django.conf import settings # Importez settings
import random

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.mail import EmailMessage
from django.conf import settings
from .models import PasswordResetOTP # Importez votre nouveau modèle OTP


class UserSerializer(serializers.ModelSerializer):
    institution_display = InstitutionSerializer(source='institution', read_only=True)
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'institution', 'institution_display', 'is_staff']


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirmation = serializers.CharField(write_only=True, required=True)
    token = serializers.SerializerMethodField()
    institution_display = InstitutionSerializer(source='institution', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'is_staff', 'institution', 'institution_display', 'password_confirmation', 'token']
        read_only_fields = ['token']

    def get_token(self, user):
        token = RefreshToken.for_user(user)
        return {
            "access": str(token.access_token),
            "refresh": str(token),
        }
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirmation']:
            raise serializers.ValidationError({"password": "La confirmation du mot de passe incorrecte."})
        
        attrs.pop('password_confirmation')

        return attrs

    def create(self, validated_data):
        user_request = self.context.get('request').user

        if user_request.is_staff and validated_data.get('is_staff', False):
            validated_data['is_staff'] = True
            validated_data.pop('institution', None)

        elif user_request.institution:
            validated_data['institution'] = user_request.institution

        elif user_request.is_staff and validated_data.get('institution', None):
            pass
        else:
            raise serializers.ValidationError({"detail":"Veillez renseigner les champs is_staff ou le champs institution."})
        
        user = User.objects.create_user(**validated_data)
        return user
    
class LoginSerializer(TokenObtainPairSerializer):
    username_field = 'email'

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(request=self.context.get('request'), email=email, password=password)

            if not user:
                raise serializers.ValidationError({"login_error": "Email ou mot de passe incorrect."})

        else:
            raise serializers.ValidationError('Email et mot de passe sont requis.')

        data = super().validate(attrs)

        data['user'] = UserSerializer(user).data
        return data




class RequestPasswordResetOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("Aucun utilisateur avec cet email.")
        return value

    def generate_and_send_otp(self):
        email = self.validated_data['email']
        user = User.objects.get(email=email)

        # Invalider les anciens OTP non utilisés
        PasswordResetOTP.objects.filter(
            user=user, is_used=False, expires_at__gt=timezone.now()
        ).update(is_used=True)

        # Générer un OTP à 6 chiffres
        otp_code = f"{random.randint(100000, 999999)}"

        # Créer un nouvel OTP (adapte selon ton modèle)
        otp_instance = PasswordResetOTP.objects.create(
            user=user,
            otp=otp_code,
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )

        # Préparer et envoyer l'email
        email_body = (
            f"Bonjour {user.username or user.email},\n\n"
            f"Votre code de réinitialisation de mot de passe est : {otp_code}\n"
            f"Ce code expirera dans 10 minutes.\n\n"
            f"Si vous n'avez pas demandé cette réinitialisation, ignorez cet email.\n\n"
            f"Cordialement,\nL'équipe EducPay"
        )
        email_subject = 'Code de réinitialisation de mot de passe EducPay'
        to_email = user.email

        email_message = EmailMessage(
            email_subject,
            email_body,
            settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'no-reply@example.com',
            [to_email]
        )
        email_message.send()
        

class VerifyOTPSerializer(serializers.Serializer):
    otp = serializers.CharField(max_length=6)

    def validate(self, attrs):
        otp = attrs.get('otp')
        latest_valid_otp = PasswordResetOTP.objects.filter(
            otp=otp,
            is_used=False,
            expires_at__gt=timezone.now()
        ).order_by('-created_at').first()
        if not latest_valid_otp:
            raise serializers.ValidationError({'otp': 'Le code de vérification est invalide ou a expiré.'})
        attrs['user_id'] = latest_valid_otp.user.id
        return attrs


class SetNewPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(min_length=6, write_only=True)
    password_confirm = serializers.CharField(min_length=6, write_only=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs

    def save(self, **kwargs):
        user = self.context['request'].user  # Utilisateur connecté
        password = self.validated_data['password']
        user.set_password(password)
        user.save()
        return user