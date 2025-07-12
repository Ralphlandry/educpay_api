from django.db import models
import re
from django.core.exceptions import ValidationError



def validate_cameroon_phone(value):
    pattern = r'^6[0-9]{8}$'
    if not re.match(pattern, value):
        raise ValidationError("Le numéro doit être au format +2376XXXXXXXX.")



class Institution(models.Model):
    name = models.CharField(max_length=191, unique=True)
    localisation = models.CharField(max_length=25)
    phone = models.CharField(
        max_length=20,
        validators=[validate_cameroon_phone],
        help_text="Format attendu : 6XXXXXXXX"
    )
    email = models.EmailField(blank=True, null=True)
    image = models.ImageField(upload_to='institutions/', blank=True, null=True) 

    
    type = models.CharField(max_length=20)


    class Meta:
        ordering = ['name']


    def __str__(self):
        return self.name
    

class Classe(models.Model):
    name = models.CharField(max_length=100,unique=True)
    abreviation = models.CharField(max_length=10, unique=True)
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='classes')

    # def save(self, *args, **kwargs):
    #     if self.abreviation: 
    #         self.abreviation = self.abreviation.upper()
    #     if self.name:
    #         self.name = self.name.lower()
    #     super().save(*args, **kwargs)


    def clean(self):
        # Vérifie si un autre objet existe déjà avec name/abreviation en minuscules
        if Classe.objects.exclude(pk=self.pk).filter(name__iexact=self.name).exists():
            raise ValidationError({'name': "Ce nom de classe existe déjà."})
        if Classe.objects.exclude(pk=self.pk).filter(abreviation__iexact=self.abreviation).exists():
            raise ValidationError({'abreviation': "Cette abréviation existe déjà."})

    def save(self, *args, **kwargs):
        # Nettoie l'entrée avant de sauvegarder
        self.name = self.name.lower().strip()
        self.abreviation = self.abreviation.upper().strip()
        self.full_clean()  # Appelle clean() avant la sauvegarde
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.abreviation})"
    

# class InstitutionClasse(models.Model):
#     institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='classes')
#     classe = models.ForeignKey(Classe, on_delete=models.CASCADE, related_name='institutions')

#     class Meta:
#         unique_together = ('institution', 'classe')
       

#     def __str__(self):
#         return f"{self.institution.name} - {self.classe.name}"
    
#     def get_students(self):
#         return self.students.all()
    

class Student(models.Model):
    matricule = models.CharField(max_length=20)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    classe = models.ForeignKey(Classe, on_delete=models.CASCADE, related_name='students')


    class Meta:
        unique_together = ('classe', 'matricule')


    def save(self, *args, **kwargs):
        # Convert matricule to uppercase before saving
        if self.matricule: # Only if matricule is not None or empty
            self.matricule = self.matricule.upper()
        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    

class Frais(models.Model):
    classe = models.ForeignKey(Classe, on_delete=models.CASCADE, related_name='frais')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date_limite = models.DateField()
    name = models.CharField(max_length=100)
    is_accessoire = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('classe', 'name')

    def __str__(self):
        return f"{self.name} - {self.amount} ({self.classe.name})"
    
   
class Payment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments')
    frais = models.ForeignKey(Frais, on_delete=models.CASCADE, related_name='payments')
    date_payment = models.DateField(auto_now_add=True)
    method = models.CharField(max_length=50)
    name_payer = models.CharField(max_length=100)
    phone_payer = models.CharField(max_length=20, validators=[validate_cameroon_phone])
    card_number = models.CharField(max_length=20, blank=True, null=True) 

    class Meta:
        unique_together = ('student', 'frais')

    def __str__(self):
        return f"{self.student.first_name} - {self.student.last_name} - {self.frais.name}"    
    



class Notification(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='notifications')
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, null=True, blank=True) 
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='notifications',null=True)
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Notification pour {self.institution.name} : {self.message}"    
    
    