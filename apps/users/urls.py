from django.urls import path, include

from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from apps.users.views import RegisterView, LoginView, UserViewSet, AuthUserView

route = DefaultRouter()
route.register(r'users', UserViewSet, basename='users')


urlpatterns = [
    path('', include(route.urls)),
    path('user-connect/', AuthUserView.as_view(), name='user-connect'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    # path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
]