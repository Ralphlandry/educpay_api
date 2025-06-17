import math
from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework import generics, viewsets, filters
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination

from .models import Institution,Classe,Student,InstitutionClasse,Frais, Payment,Notification
from .serializers import (
    InstitutionSerializer,ClasseSerializer,
    StudentSerializer, InstitutionDetailSerializer,
    InstitutionClasseSerializer, InstitutionClasseDetailSerializer,
    FraisSerializers,NotificationSerializer,PaymentSerializer,
)




# class SmallResultsSetPagination(PageNumberPagination):
#     page_size = 15


class CustomPagination(PageNumberPagination):
    page_size = 15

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
    # Recherche par nom et abréviation de la classe
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'abreviation']



#    # Route personnalisée : /api/classe/all/ (sans pagination)
#     @action(detail=False, methods=['get'], url_path='all')
#     def list_all(self, request):
#         queryset = self.filter_queryset(self.get_queryset())
#         serializer = self.get_serializer(queryset, many=True)
#         return Response(serializer.data)


    def get_queryset(self):
        params = self.request.GET
        if params.get('all'):
            self.pagination_class = None

        return super().get_queryset()
    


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
    pagination_class = CustomPagination


    def get_queryset(self):
        params = self.request.GET
        querryset = super().get_queryset()
       
        if  params.get('classe_id') and params.get('institution_id'):
            institu_class = InstitutionClasse.objects.filter(classe_id=params.get('classe_id'), institution_id=params.get('institution_id'))
            if institu_class.exists():
                querryset = institu_class.first().students.all()
            else:
                querryset = Student.objects.none()
            
        return querryset



     # Ajoute ces lignes pour activer la recherche
    filter_backends = [filters.SearchFilter]
    search_fields = [
        'matricule',          # recherche sur le matricule
        'first_name',         # recherche sur le prénom
        'last_name',          # recherche sur le nom
        'institution_classe__classe__abreviation',  # recherche sur le nom de la classe
    ]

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
        institution = payment.student.institution_classe.institution
        Notification.objects.create(
            institution=institution,
            student=payment.student,
            message=f"Paiement reçu pour {payment.frais.name} ({payment.frais.amount} FCFA) par {payment.student.first_name} {payment.student.last_name}.",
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