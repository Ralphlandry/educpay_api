from django.apps import AppConfig
  

class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.institutions'

    def ready(self):
        from .models import Institution
        from core import signals
        signals.delete_file_model(Institution)
