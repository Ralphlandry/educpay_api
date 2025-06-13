from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework import generics, viewsets, filters
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from .models import Institution,Classe,Student,InstitutionClasse,Frais, Payment
from .serializers import (
    InstitutionSerializer,ClasseSerializer,
    StudentSerializer,
    InstitutionClasseSerializer, InstitutionClasseDetailSerializer,
    FraisSerializers
)




class SmallResultsSetPagination(PageNumberPagination):
    page_size = 15  


class InstitutionView(viewsets.ModelViewSet):
    queryset = Institution.objects.all()
    serializer_class = InstitutionSerializer

    # Recherche par nom, localisation, téléphone et email
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'localisation','email']

class ClasseView(viewsets.ModelViewSet):
    queryset = Classe.objects.all()
    serializer_class = ClasseSerializer

    # Recherche par nom et abréviation de la classe
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'abreviation']  


class InstitutionClasseView(viewsets.ModelViewSet):
    queryset = InstitutionClasse.objects.all()
    serializer_class = InstitutionClasseSerializer

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InstitutionClasseDetailSerializer
        return super().get_serializer_class()

    # #Cette décoration permet de créer une route personnalisée sur le ViewSet
    # @action(detail=True, methods=['get'])
    # def students(self, request, pk=None):
    #     institution_classe = self.get_object()
    #     students = institution_classe.get_students()
    #     serializer = StudentSerializer(students, many=True)
    #     return Response(serializer.data)



class StudentView(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    pagination_class = SmallResultsSetPagination  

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
    