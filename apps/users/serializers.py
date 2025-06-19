from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import get_object_or_404

from rest_framework import serializers


from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.users.models import User
from apps.institutions.models import Institution
from apps.institutions.serializers import InstitutionSerializer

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

        if user_request.is_staff and self.context.get('request').GET.get('is_staff', 'false').lower() == 'true':
            validated_data['is_staff'] = True
            validated_data.pop('institution', None)

        elif user_request.institution:
            validated_data['institution'] = user_request.institution

        elif user_request.is_staff and validated_data.get('institution', None):
            pass
        else:
            raise serializers.ValidationError({"detail":"Information ambiguë, veuillez verifier vos données ou parametre."})
        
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
