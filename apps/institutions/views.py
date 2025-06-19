import math
from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework import generics, viewsets, filters
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from rest_framework import serializers

from .models import Institution,Classe,Student,InstitutionClasse,Frais, Payment,Notification
from .serializers import (
    InstitutionSerializer,ClasseSerializer,
    StudentSerializer, InstitutionDetailSerializer,
    InstitutionClasseSerializer, InstitutionClasseDetailSerializer,
    FraisSerializers,NotificationSerializer,PaymentSerializer,
)


from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer



class CustomPagination(PageNumberPagination):
    page_size = 20

    def get_paginated_response(self, data):
        total_pages = math.ceil(self.page.paginator.count / self.page_size)
        return Response({
            'count': self.page.paginator.count,
            'total_pages': total_pages,
            'current_page': self.page.number,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data
        })


class InstitutionView(viewsets.ModelViewSet):
    queryset = Institution.objects.all()
    serializer_class = InstitutionSerializer

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InstitutionDetailSerializer
        return super().get_serializer_class()

    
    # Recherche par nom, localisation, téléphone et email
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'localisation','email']


class ClasseView(viewsets.ModelViewSet):
    queryset = Classe.objects.all()
    serializer_class = ClasseSerializer
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    # Recherche par nom et abréviation de la classe
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'abreviation']

    def perform_create(self, serializer):
        user = self.request.user
        # Pour un instituteur, on force l'institution
        if hasattr(user, 'institution') and user.institution:
            classe = serializer.save()
            # Crée le lien InstitutionClasse si ce n'est pas déjà fait
            InstitutionClasse.objects.get_or_create(
                institution=user.institution,
                classe=classe
            )
        else:
            # Pour l'admin, tu peux gérer différemment si besoin
            serializer.save()

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Classe.objects.all()
        elif hasattr(user, 'institution') and user.institution:
            return Classe.objects.filter(institutions__institution=user.institution)
        return Classe.objects.none()
    



class InstitutionClasseView(viewsets.ModelViewSet):
    queryset = InstitutionClasse.objects.all()
    serializer_class = InstitutionClasseSerializer

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InstitutionClasseDetailSerializer
        return super().get_serializer_class()
      

class StudentView(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    filter_backends = [filters.SearchFilter]
    search_fields = [
        'matricule',          
        'first_name',         
        'last_name',          
        'institution_classe__classe__abreviation',  # recherche sur le nom de la classe
    ]

    def perform_create(self, serializer):
        user = self.request.user
        institution = user.institution
        classe = serializer.validated_data.pop('classe')

        # Si admin, il doit fournir institution et classe
        if user.is_staff:
            institution = serializer.validated_data.pop('institution')
            classe = serializer.validated_data.pop('classe')
        else:
            institution = user.institution
            classe = serializer.validated_data.pop('classe')

        # Trouve la bonne InstitutionClasse
        try:
            institution_classe = InstitutionClasse.objects.get(
                institution=institution,
                classe=classe
            )
        except InstitutionClasse.DoesNotExist:
            raise serializers.ValidationError("Cette classe n'existe pas.")
        serializer.save(institution_classe=institution_classe)


    def get_queryset(self):
        params = self.request.GET
        queryset = super().get_queryset()

        if self.request.user.is_staff:

            if params.get('institution_id') and params.get('classe_id'):
                print("Institution  And Classe:")
                institu_class = InstitutionClasse.objects.filter(institution_id=params.get('institution_id'), classe_id=params.get('classe_id'))
                if institu_class.exists():
                    queryset = institu_class.first().students.all()
                else:
                    queryset = Student.objects.none()
            
            elif  params.get('institution_id'):
                print("Institution ID:", params.get('institution_id'))
                institu_class = InstitutionClasse.objects.filter(institution_id=params.get('institution_id'))
                queryset = Student.objects.filter(institution_classe__in=institu_class)

            elif params.get('classe_id'):
                print("Classe ID:", params.get('classe_id'))
                institu_class = InstitutionClasse.objects.filter(classe_id=params.get('classe_id'))
                queryset = Student.objects.filter(institution_classe__in=institu_class)

        elif self.request.user.institution:
            if params.get('classe_id'):
                print("Institution User Classe ID:", params.get('classe_id'))
                institu_class = queryset.filter(classe_id=params.get('classe_id'), institution_classe__institution=self.request.user.institution)
                if institu_class.exists():
                    queryset = institu_class.first().students.all()
                else:
                    queryset = queryset.filter(institution_classe__institution=self.request.user.institution)
            else:
                queryset = queryset.filter(institution_classe__institution=self.request.user.institution)

        # elif self.request.user.university:
        #     if  params.get('classe_id'):
        #         institu_class = queryset.filter(classe_id=params.get('classe_id'), institution_classe__institution=self.request.user.institution)
        #         if institu_class.exists():
        #             queryset = institu_class.first().students.all()
        #         else:
        #             queryset = queryset.filter(institution_classe__institution=self.request.user.institution)
            
        return queryset





class FraisView(viewsets.ModelViewSet):
    queryset = Frais.objects.all()
    serializer_class = FraisSerializers     

    #pour recuperer la liste des elements appartir de accessoires
    def get_queryset(self):
        params = self.request.GET
        querryset = super().get_queryset()
       
        if  params.get('is_accessoire'):
            is_accessoire = True if params.get('is_accessoire') == 'true' else False
            querryset = querryset.filter(is_accessoire=is_accessoire)
            
        return querryset
   

class PaymentView(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    def perform_create(self, serializer):
        payment = serializer.save()
        institution=payment.student.institution_classe.institution,

        # Création de la notification en base
        notification = Notification.objects.create(
            institution=payment.student.institution_classe.institution,
            student=payment.student,
            message=f"Paiement reçu pour {payment.frais.name} ({payment.frais.amount} FCFA) par {payment.first_name} {payment.last_name}.",
        )
        # Envoi en temps réel via WebSocket
        channel_layer = get_channel_layer()
        group_name = f"notifications_{institution.id}"  # institution = l'institution concernée
        async_to_sync(channel_layer.group_send)(
        group_name,
        {
            "type": "send_notification",
            "content": {
                "message": notification.message,
                "student": notification.student.id,
                "institution": notification.institution.id,
                "created_at": str(notification.created_at),
                "is_read": notification.is_read,}
        }
        )

class InstitutionNotificationsView(generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        institution_id = self.kwargs['institution_id']
        return Notification.objects.filter(institution_id=institution_id).order_by('-created_at')        


class NotificationDetailView(generics.RetrieveAPIView):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    lookup_field = 'id'


class StudentNotificationsView(generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        student_id = self.kwargs['student_id']
        return Notification.objects.filter(student_id=student_id).order_by('-created_at')