from django.urls import path, include

from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from apps.users.views import (
    RegisterView, LoginView, UserViewSet, AuthUserView,
    RequestPasswordResetOTPView, VerifyOTPView, SetNewPasswordView
)

route = DefaultRouter()
route.register(r'users', UserViewSet, basename='users')


urlpatterns = [
    path('', include(route.urls)),
    path('user-connect/', AuthUserView.as_view(), name='user-connect'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('request-password-reset-otp/', RequestPasswordResetOTPView.as_view(), name='request_password_reset_otp'),  # Page 1
    path('verify-otp/', VerifyOTPView.as_view(), name='verify_otp'),  # Page 2
    path('set-new-password/', SetNewPasswordView.as_view(), name='set_new_password'),  # Page 3


    #  path('request-password-reset-otp/', RequestPasswordResetOTPView.as_view(), name='request_password_reset_otp'),
    # path('password-reset-otp-confirm/', PasswordResetOTPConfirmView.as_view(), name='password_reset_otp_confirm'),

    # path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
]