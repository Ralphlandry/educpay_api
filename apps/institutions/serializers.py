from django.shortcuts import get_object_or_404

from rest_framework import serializers
from .models import Institution,Student,Classe,Frais,Payment,Notification
from datetime import date


class ClasseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classe
        fields = ['id', 'name', 'abreviation','institution']

    def validate(self, attrs):
        if attrs.get("abreviation"): 
            attrs["abreviation"] = attrs.get("abreviation").upper()
        if attrs.get("name"):
            attrs["name"] = attrs.get("name").lower()
        return super().validate(attrs)
    
class ClasseDetailSerializer(serializers.ModelSerializer):
    frais = serializers.SerializerMethodField()
    class Meta:
        model = Classe
        fields = ['id', 'name', 'abreviation','institution', 'frais']

    def get_frais(self, obj):
        frais_list = obj.frais.all()
        return [
            {
                'id': frais.id,
                'name': frais.name,
                'amount': frais.amount,
                'date_limite': frais.date_limite,
                'is_accessoire': frais.is_accessoire,
            }
            for frais in frais_list
        ]

  

class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ['id', 'name', 'localisation','phone', 'email', 'image', 'type']

class InstitutionDetailSerializer(serializers.ModelSerializer):
    classes = ClasseDetailSerializer(many=True, read_only=True)
    class Meta:
        model = Institution
        fields = ['id', 'name', 'localisation', 'image','phone', 'email','classes']


    

        
    

class StudentSerializer(serializers.ModelSerializer):
    institution_display = InstitutionSerializer(source='classe.institution', read_only=True)
    classe_display = ClasseSerializer(source='classe', read_only=True)
    frais = serializers.SerializerMethodField()

    institution = serializers.IntegerField(
        write_only=True, 
        required=True
    )
    
    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name', 'classe', 'institution', 'institution_display', 'frais','classe_display']

    def validate(self, attrs):
        user = self.context['request'].user
        classe = attrs.get('classe')

        if user.is_staff:
            institution = attrs.pop('institution')
        else:
            institution = user.institution

        attrs.pop('institution', None)    

        classe =  get_object_or_404(Classe, institution=institution, id=classe.id)

        return  attrs


    #affiche la liste des frais payés par l'étudiant
    def get_frais(self, obj):
        # Récupère tous les paiements de l'étudiant
        payments = obj.payments.select_related('frais').all()
        # Sérialise uniquement les frais payés
        return [
            {
                'id': payment.frais.id,
                'amount': payment.frais.amount,
                'date_limite': payment.frais.date_limite,
                'name': payment.frais.name,
                'is_accessoire': payment.frais.is_accessoire,
                'payment_id': payment.id,
                # Ajoute d'autres infos du paiement si besoin
            }
            for payment in payments
        ]    
    





 

class FraisSerializers(serializers.ModelSerializer):
    classe_display = ClasseSerializer(source='classe', read_only=True)
    institution_display = InstitutionSerializer(source='classe.institution', read_only=True)
    
    institution = serializers.IntegerField(
        write_only=True, 
        required=True
    )
    class Meta:
        model = Frais
        fields = ['id', 'classe', 'institution', 'amount', 'date_limite', 'name', 'is_accessoire','institution_display','classe_display']


    def validate_date_limite(self, value):
            if value < date.today():
                raise serializers.ValidationError("La date limite ne peut pas être une date deja passé.")
            return value


    def validate(self, attrs):
        user = self.context['request'].user
        classe = attrs.get('classe')

        if user.is_staff:
            institution = attrs.pop('institution')
        else:
            institution = user.institution

        attrs.pop('institution', None)

        classe =  get_object_or_404(Classe, institution=institution, id=classe.id)

        # verification de l'uniciter du nom du frais
        if Frais.objects.filter(name=attrs['name'], classe=attrs['classe'], classe__institution=institution).exists():
            raise serializers.ValidationError({'name': ["Il existe déja un frais portant ce nom."]}) 
        return attrs



class StudentListSerializer(serializers.ModelSerializer):
    """pour afficher la liste des étudiants dans une classe lors de la creation d'une notification"""

    classe_display = ClasseSerializer(source='classe', read_only=True)

    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name', 'classe_display']




class StudentlisteSerializer(serializers.ModelSerializer):
    """pour lister les etudiants dans une classe dune institution"""

    classe_display = ClasseSerializer(source='classe', read_only=True)
    frais_classe = FraisSerializers(source='classe.frais', many=True, read_only=True)
    institution = InstitutionSerializer(source='classe.institution', read_only=True)
    frais = serializers.SerializerMethodField()
    
    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name','institution', 'classe_display', 'frais','frais_classe']

    #affiche la liste des frais payés par l'étudiant
    def get_frais(self, obj):
        # Récupère tous les paiements de l'étudiant
        payments = obj.payments.select_related('frais').all()
        # Sérialise uniquement les frais payés
        return [
            {
                'id': payment.frais.id,
                'amount': payment.frais.amount,
                'date_limite': payment.frais.date_limite,
                'name': payment.frais.name,
                'is_accessoire': payment.frais.is_accessoire,
                'payment_id': payment.id,
                # Ajoute d'autres infos du paiement si besoin
            }
            for payment in payments
        ]       



class PaymentSerializer(serializers.ModelSerializer):
    # frais= FraisSerializers(many=False, read_only=True)
    frais = serializers.PrimaryKeyRelatedField(queryset=Frais.objects.all())
    date_payment = serializers.DateField(read_only=True)
    class Meta:
        model = Payment
        fields = ['id', 'student', 'frais', 'date_payment', 'method', 'name_payer', 'phone_payer']
    
    def validate(self, attrs):

        # Vérifie la cohérence entre l'étudiant et le frais
        student = attrs.get('student')
        frais = attrs.get('frais')
        if student and frais:
            # On vérifie que le frais appartient à la même institution que l'étudiant
            if student.classe.institution_id != frais.classe.institution_id:
                raise serializers.ValidationError("Ce frais ne correspond pas à l'école de l'étudiant.")
        if attrs.get('method') == 'carte_bancaire' and not attrs.get('card_number'):
            raise serializers.ValidationError("Le numéro de carte bancaire est requis pour ce mode de paiement.")
        return attrs
    
    # def get_student(self, obj):
    #     return {
    #         'id': obj.student.id,
    #         'matricule': obj.student.matricule,
    #         'first_name': obj.student.first_name,
    #         'last_name': obj.student.last_name
    #     }

    # def get_frais(self, obj):
    #     return {
    #         'id': obj.frais.id,
    #         'name': obj.frais.name,
    #         'amount': obj.frais.amount
    #     }    
    

class NotificationListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'message', 'created_at', 'is_read']
  

class NotificationDetailSerializer(serializers.ModelSerializer):
    student = StudentListSerializer(many=False, read_only=True)
    payment = PaymentSerializer(many=False, read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'message', 'created_at', 'is_read', 'student', 'payment']