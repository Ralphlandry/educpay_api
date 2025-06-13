from rest_framework import serializers
from .models import Institution,Student,Classe,InstitutionClasse,Frais,Payment
from datetime import date


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ['id', 'name', 'localisation', 'image','phone', 'email']

    def validate(self, data):
        required_fields = ['name', 'localisation', 'phone', 'email']
        for field in required_fields:
            if not data.get(field):
                raise serializers.ValidationError("veiller renseigner les champs obligatoires.")
        return data
    

class ClasseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classe
        fields = ['id', 'name', 'abreviation']
 


class InstitutionClasseSerializer(serializers.ModelSerializer):
    institution = serializers.SerializerMethodField()
    classe = serializers.SerializerMethodField()
    class Meta:
        model = InstitutionClasse
        fields = ['id', 'institution', 'classe']


    def get_institution(self, obj):
        return obj.institution.name

    def get_classe(self, obj):
        return obj.classe.name    

        

class InstitutionClasseDetailSerializer(serializers.ModelSerializer):
    students = serializers.SerializerMethodField()
    class Meta:
        model = InstitutionClasse
        fields = ['id', 'institution', 'classe', 'students']

    def get_students(self, obj):
        return StudentSerializer(obj.students.all(), many=True).data




class StudentSerializer(serializers.ModelSerializer):
    institution_classe = serializers.SerializerMethodField()
    frais = serializers.SerializerMethodField()
    class Meta:
        model = Student
        fields = ['id', 'matricule', 'first_name', 'last_name', 'institution_classe', 'frais']

    def get_institution_classe(self, obj):
        return {
            'id': obj.institution_classe.id,
            'institution': obj.institution_classe.institution.name,
            'classe': obj.institution_classe.classe.name
        }
    

    
    def get_frais(self, obj):
        return [
            {
                'id': frais.id,
                'amount': frais.amount,
                'date_limite': frais.date_limite,
                'name': frais.name
            } for frais in obj.institution_classe.frais.all()
        ]
    

class FraisSerializers(serializers.ModelSerializer):
    class Meta:
        model = Frais
        fields = ['id', 'institution_classe', 'amount', 'date_limite', 'name','is_accessoire']


    
            
            
    def validate_date_limite(self, value):
            if value < date.today():
                raise serializers.ValidationError("La date limite ne peut pas être une date deja passé.")
            return value

        
