from django.urls import path, include

from apps.institutions.serializers import InstitutionSerializer
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from apps.institutions.views import InstitutionView,ClasseView, StudentNotificationsView,NotificationDetailView, StudentView,InstitutionNotificationsView,InstitutionClasseView,FraisView,PaymentView

route = DefaultRouter()
route.register(r'institutions', InstitutionView, basename='institutions')
route.register(r'classes', ClasseView, basename='classe')
route.register(r'institution-classe', InstitutionClasseView, basename='institution-classe')
route.register(r'students', StudentView, basename='students')
route.register(r'frais', FraisView, basename='frais'),
route.register(r'paiement', PaymentView, basename='paiement'),

urlpatterns = [
    path('', include(route.urls)),

    #path('add/', InstitutionCreate.as_view(), name='institution-add'),
]

