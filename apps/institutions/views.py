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
    FraisSerializers,NotificationListSerializer, NotificationDetailSerializer, PaymentSerializer,
    StudentlisteSerializer,
)


from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from rest_framework.permissions import AllowAny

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
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InstitutionDetailSerializer
        return super().get_serializer_class()


    
    # Recherche par nom, localisation, téléphone et email
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'localisation','email']

class InstitutionsListview(viewsets.ModelViewSet):
    queryset = Institution.objects.all()
    serializer_class = InstitutionSerializer

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InstitutionDetailSerializer
        return super().get_serializer_class()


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

    # def get_queryset(self):
    #     user = self.request.user
    #     if user.is_staff:
    #         return Classe.objects.all()
    #     elif hasattr(user, 'institution') and user.institution:
    #         return Classe.objects.filter(institutions__institution=user.institution)
    #     return Classe.objects.none()


    # def get_queryset(self):
    #     user = self.request.user
    #     params = self.request.GET

    #     if user.is_staff:
    #         institution_id = params.get('institution_id')
    #         if institution_id:
    #             return Classe.objects.filter(institution_id=institution_id).order_by('-created_at')
    #         return Classe.objects.none()

    #     elif hasattr(user, 'institution') and user.institution:
    #         return Classe.objects.filter(institution=user.institution).order_by('-created_at')

    #     return Classe.objects.none()

    def get_queryset(self):
        user = self.request.user
        params = self.request.GET

        if user.is_staff:
            institution_id = params.get('institution_id')
            if institution_id:
                return Classe.objects.filter(
                    institutions__institution_id=institution_id
                ).distinct().order_by('-id')
            return Classe.objects.none()

        elif hasattr(user, 'institution') and user.institution:
            return Classe.objects.filter(
                institutions__institution=user.institution
            ).distinct().order_by('-id')

        return Classe.objects.none()


    def list(self, request, *args, **kwargs): # <-- C'est la méthode à surcharger pour la liste
        # Vérifie si le paramètre 'all' est présent et a la valeur 'true'
        if request.query_params.get('all') == 'all':
            queryset = Classe.objects.all().order_by('-id')
            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        else:
            return super().list(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        if not request.user.is_staff:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Seul un super administrateur peut supprimer une classe.")
        return super().destroy(request, *args, **kwargs)



    @action(detail=True, methods=['get'], url_path='frais')
    def list_frais(self, request, pk=None):
        classe = self.get_object()
        print(f"Récupération des frais pour la classe : {classe.name} (ID: {classe.id})")
        # Récupère tous les InstitutionClasse liés à cette classe
        institution_classes = InstitutionClasse.objects.filter(classe=classe)
        # Récupère tous les frais liés à ces InstitutionClasse
        frais = Frais.objects.filter(institution_classe__in=institution_classes)
        from .serializers import FraisSerializers
        serializer = FraisSerializers(frais, many=True)
        return Response(serializer.data)

class InstitutionClasseView(viewsets.ModelViewSet):
    queryset = InstitutionClasse.objects.all()
    serializer_class = InstitutionClasseSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return InstitutionClasse.objects.all()
        elif hasattr(user, 'institution') and user.institution:
            return InstitutionClasse.objects.filter(institution=user.institution)
        return InstitutionClasse.objects.none()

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
                queryset = queryset.filter(
                    institution_classe__classe_id=params.get('classe_id'),
                    institution_classe__institution=self.request.user.institution
                )
            else:
                queryset = queryset.filter(institution_classe__institution=self.request.user.institution) 

        return queryset




class StudentlistView(viewsets.ReadOnlyModelViewSet):
    queryset = Student.objects.none()
    serializer_class = StudentlisteSerializer


    def list(self, request, *args, **kwargs):
        return Response(
            {"detail": "Route incorrecte. Veuillez utiliser la route de recherche : students-liste/search/?institution_id=<ID_INSTITUTION>&matricule=<NUM_MATRICULE>"},
            status=status.HTTP_400_BAD_REQUEST # Or HTTP_405_METHOD_NOT_ALLOWED if you want to be more specific about method misuse
        )
    
    @action(detail=False, methods=['get'], url_path='search')
    def search_student(self, request):
        institution_id = request.query_params.get('institution_id')
        matricule = request.query_params.get('matricule')

        if not institution_id or not matricule:
            return Response(
                {"detail": "institution_id et matricule sont requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # On cherche l'InstitutionClasse correspondant à l'institution
        institution_classes = InstitutionClasse.objects.filter(institution_id=institution_id)
        student = Student.objects.filter(
            institution_classe__in=institution_classes,
            matricule=matricule.upper()
        ).first()

        if not student:
            return Response(
                {"detail": "Aucun étudiant trouvé avec ce matricule dans cette institution."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = self.get_serializer(student)
        return Response(serializer.data)


class FraisView(viewsets.ModelViewSet):
    queryset = Frais.objects.all()
    serializer_class = FraisSerializers     
    

    def perform_create(self, serializer):
        user = self.request.user
        institution_classe = serializer.validated_data['institution_classe']

        # Si l'utilisateur est instituteur, on vérifie que la classe appartient bien à son institution
        if hasattr(user, 'institution') and user.institution and not user.is_staff:
            if institution_classe.institution != user.institution:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Vous ne pouvez ajouter des frais qu'à une classe de votre institution.")

        serializer.save()

    #pour recuperer la liste des elements appartir de accessoires
    def get_queryset(self):
        params = self.request.GET
        queryset = super().get_queryset()
        user = self.request.user

    # Si l'utilisateur est instituteur, il ne voit que les frais de son institution
        if hasattr(user, 'institution') and user.institution and not user.is_staff:
            queryset = queryset.filter(institution_classe__institution=user.institution)

        # Filtre accessoire si besoin
        if params.get('is_accessoire'):
            is_accessoire = True if params.get('is_accessoire') == 'true' else False
            queryset = queryset.filter(is_accessoire=is_accessoire)
            
        return queryset    
       
        # if  params.get('is_accessoire'):
        #     is_accessoire = True if params.get('is_accessoire') == 'true' else False
        #     queryset = queryset.filter(is_accessoire=is_accessoire)
            
        # return queryset
   

class PaymentView(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    def perform_create(self, serializer):
        payment = serializer.save()
        institution=payment.student.institution_classe.institution

        # Création de la notification en base
        notification = Notification.objects.create(
            institution=payment.student.institution_classe.institution,
            student=payment.student,
            payment=payment,
            message=f"Paiement reçu pour {payment.frais.name} ({payment.frais.amount} FCFA)",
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

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        # Si l'utilisateur est instituteur, il ne voit que les paiements de son institution
        if hasattr(user, 'institution') and user.institution and not user.is_staff:
            queryset = queryset.filter(student__institution_classe__institution=user.institution)
        return queryset








class InstitutionNotificationsView(viewsets.ModelViewSet):
    serializer_class = NotificationListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    # def get_queryset(self):
    #     user = self.request.user
    #     if user.is_staff:
    #         return Notification.objects.all().order_by('-created_at')
    #     elif hasattr(user, 'institution') and user.institution:
    #         return Notification.objects.filter(institution=user.institution).order_by('-created_at')
    #     return Notification.objects.none()

    def get_queryset(self):
        user = self.request.user
        params = self.request.GET

        if user.is_staff:
            institution_id = params.get('institution_id')
            if institution_id:
                return Notification.objects.filter(institution_id=institution_id).order_by('-created_at')
            return Notification.objects.none()

        elif hasattr(user, 'institution') and user.institution:
            return Notification.objects.filter(institution=user.institution).order_by('-created_at')

        return Notification.objects.none()
     
    #pour voir le detail d'une notification
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return NotificationDetailSerializer
        return super().get_serializer_class()
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # Marquer la notification comme lue si ce n'est pas déjà fait
        if not instance.is_read:
            instance.is_read = True
            instance.save(update_fields=['is_read'])
            print(instance.is_read)
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

#suprimer plusieur notification par id a la fois
    @action(detail=False, methods=['post'], url_path='delete-notifications')
    def bulk_delete(self, request):
        ids = request.data or []
        # Filtre les notifications selon les droits de l'utilisateur
        queryset = self.get_queryset().filter(id__in=ids)
        deleted_count = queryset.delete()[0]
        return Response(
            {'deleted': deleted_count},
            status=status.HTTP_200_OK
        )

class NotificationDetailView(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationDetailSerializer
    lookup_field = 'id'

    def get_object(self):
        obj = super().get_object()
        user = self.request.user
        # Si l'utilisateur est instituteur, il ne peut voir que les notifications de son institution
        if hasattr(user, 'institution') and user.institution and not user.is_staff:
            if obj.institution != user.institution:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Vous ne pouvez voir que les notifications de votre institution.")
        return obj



class StudentNotificationsView(generics.ListAPIView):
    serializer_class = NotificationListSerializer

    def get_queryset(self):
        student_id = self.kwargs['student_id']
        return Notification.objects.filter(student_id=student_id).order_by('-created_at')