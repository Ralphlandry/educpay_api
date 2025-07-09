from django.shortcuts import get_object_or_404

from rest_framework import serializers
from .models import Institution,Student,Classe,InstitutionClasse,Frais,Payment,Notification
from datetime import date


class ClasseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classe
        fields = ['id', 'name', 'abreviation']

    def validate(self, attrs):
        if attrs.get("abreviation"): 
            attrs["abreviation"] = attrs.get("abreviation").upper()
        if attrs.get("name"):
            attrs["name"] = attrs.get("name").lower()
        return super().validate(attrs)
  

class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ['id', 'name', 'localisation','phone', 'email', 'image', 'type']

class InstitutionDetailSerializer(serializers.ModelSerializer):
    classes = serializers.SerializerMethodField()
    class Meta:
        model = Institution
        fields = ['id', 'name', 'localisation', 'image','phone', 'email','classes']

    # def get_classes(self, obj):
    #     institution_classes = obj.classes.all()
    #     classes = [ic.classe for ic in institution_classes]
    #     return ClasseSerializer(classes, many=True).data

    def get_classes(self, obj):
        institution_classes = obj.classes.all()  # InstitutionClasse queryset
        result = []
        for ic in institution_classes:
            classe_data = ClasseSerializer(ic.classe).data
            # Ajoute les frais associés à cette InstitutionClasse
            # frais_data = FraisSerializers(ic.frais.filter(is_accessoire=False), many=True).data
            frais_data = FraisSerializers(ic.frais.all(), many=True).data
            classe_data['frais'] = frais_data
            result.append(classe_data)
        return result



class InstitutionClasseSerializer(serializers.ModelSerializer):
    institution_display = serializers.SerializerMethodField()
    classe_display = serializers.SerializerMethodField()

    class Meta:
        model = InstitutionClasse
        fields = ['id', 'institution', 'classe', 'institution_display', 'classe_display']
        


    def get_institution_display(self, obj):
        return InstitutionSerializer(obj.institution).data

    def get_classe_display(self, obj):
        return ClasseSerializer(obj.classe).data
    

        

class InstitutionClasseDetailSerializer(serializers.ModelSerializer):
    students = serializers.SerializerMethodField()
    class Meta:
        model = InstitutionClasse
        fields = ['id', 'institution', 'classe', 'students']

    def get_students(self, obj):
        return StudentSerializer(obj.students.all(), many=True).data
    

    def get_institution_classe(self, obj):
        return {
            'id': obj.institution_classe.id,
            'institution': obj.institution_classe.institution.name,
            'classe': obj.institution_classe.classe.abreviation
        }


class StudentListSerializer(serializers.ModelSerializer):

    classe_info = ClasseSerializer(source='institution_classe.classe', read_only=True)

    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name', 'classe_info']


    

class StudentSerializer(serializers.ModelSerializer):
    institution = serializers.PrimaryKeyRelatedField(
        queryset=Institution.objects.all(), required=False, write_only=True
    )
    classe = serializers.PrimaryKeyRelatedField(
        queryset=Classe.objects.all(), write_only=True
    )
    frais = serializers.SerializerMethodField()
    
    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name', 'classe','institution', 'frais']

    def validate(self, attrs):
        user = self.context['request'].user
        classe = attrs.pop('classe')

        if user.is_staff:
            institution = attrs.pop('institution')
        else:
            institution = user.institution

        institution_classe, _ =  InstitutionClasse.objects.get_or_create(institution=institution, classe=classe)
        
        attrs['institution_classe'] = institution_classe

        return  attrs


    def get_institution_classe(self, obj):
        return {
            'id': obj.institution_classe.id,
            'institution': obj.institution_classe.institution.name,
            'classe': obj.institution_classe.classe.abreviation
        }
        
    # def get_frais(self, obj):
    #     return [
    #         {
    #             'id': frais.id,
    #             'amount': frais.amount,
    #             'date_limite': frais.date_limite,
    #             'name': frais.name
    #         } for frais in obj.institution_classe.frais.all()
    #     ]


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
    institution = serializers.PrimaryKeyRelatedField(
        queryset=Institution.objects.all(), required=False, write_only=True
    )
    classe = serializers.PrimaryKeyRelatedField(
        queryset=Classe.objects.all(), write_only=True
    )

    class Meta:
        model = Frais
        fields = ['id', 'institution', 'classe', 'amount', 'date_limite', 'name', 'is_accessoire']


    def validate_date_limite(self, value):
            if value < date.today():
                raise serializers.ValidationError("La date limite ne peut pas être une date deja passé.")
            return value


    def validate(self, attrs):
        user = self.context['request'].user
        classe = attrs.pop('classe')

        # Si admin, il doit renseigner institution
        if user.is_staff:
            institution = attrs.pop('institution')
        else:
            # Pour instituteur, institution = user.institution
            institution = user.institution

        # On récupère ou crée le lien InstitutionClasse
        institution_classe = get_object_or_404(InstitutionClasse, institution=institution, classe=classe)
        attrs['institution_classe'] = institution_classe

        # verification de l'uniciter du nom du frais
        if Frais.objects.filter(name=attrs['name'], institution_classe=attrs['institution_classe']).exists():
            raise serializers.ValidationError({'name': ["Il existe déja un frais portant ce nom."]}) 
        return attrs

            
    def create(self, validated_data):
        # On retire institution et classe car on a institution_classe
        validated_data.pop('institution', None)
        validated_data.pop('classe', None)
        return super().create(validated_data)
    

 

        
    def get_institution_classe(self, obj):
        return {
            'id': obj.institution_classe.id,
            'institution': obj.institution_classe.institution.name,
            'classe': obj.institution_classe.classe.name
        }
    



class StudentlisteSerializer(serializers.ModelSerializer):
    classe_info = ClasseSerializer(source='institution_classe.classe', read_only=True)
    frais_classe = FraisSerializers(source='institution_classe.frais', many=True, read_only=True)
    institution = InstitutionSerializer(source='institution_classe.institution', read_only=True)
    frais = serializers.SerializerMethodField()
    
    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name','institution', 'classe_info', 'frais','frais_classe']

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
    class Meta:
        model = Payment
        fields = ['id', 'student', 'frais', 'date_payment', 'method']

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