from django.contrib import admin

from apps.institutions.models import (Institution, Classe, Student, Frais,Payment,Notification) 

admin.site.register(Institution)
admin.site.register(Classe)
admin.site.register(Student)
admin.site.register(Frais)
admin.site.register(Payment)
admin.site.register(Notification)
