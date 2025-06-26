from rest_framework import filters
from django.db import transaction

from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework import status
from rest_framework.response import Response
from rest_framework import generics
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework import viewsets,status
from rest_framework.exceptions import MethodNotAllowed

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework.permissions import AllowAny


from apps.users.serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
    RequestPasswordResetOTPSerializer,  # 
    VerifyOTPSerializer,
    SetNewPasswordSerializer)

from apps.users.models import User




class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [IsAuthenticated | IsAdminUser]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        data = serializer.data
        data["token"] = serializer.get_token(user)
        return Response(data, status=status.HTTP_201_CREATED)
    

class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [filters.SearchFilter]
    search_fields = [
        'email',          
        'username',         
    ]

    def get_queryset(self):
        params = self.request.GET
        queryset = super().get_queryset()
        if self.request.user.is_staff and params.get('institution_id'):
            queryset = queryset.filter(institution_id=params.get('institution_id'))
        elif self.request.user.institution:
            queryset = queryset.filter(institution=self.request.user.institution)

        return queryset

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed("POST", detail="Use the Register endpoint to create a user.")
    

class AuthUserView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(user)
        return Response(serializer.data)
    



class RequestPasswordResetOTPView(generics.GenericAPIView):
    serializer_class = RequestPasswordResetOTPSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.generate_and_send_otp()
        return Response(
            {'success': 'Un code de réinitialisation a été envoyé à votre adresse email.'},
            status=status.HTTP_200_OK
        )



class VerifyOTPView(generics.GenericAPIView):
    serializer_class = VerifyOTPSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({'success': 'Code OTP valide.'}, status=status.HTTP_200_OK)

class SetNewPasswordView(generics.GenericAPIView):
    serializer_class = SetNewPasswordSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'success': 'Votre mot de passe a été réinitialisé avec succès.'}, status=status.HTTP_200_OK)