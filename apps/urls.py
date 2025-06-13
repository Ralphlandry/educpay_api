from django.urls import path, include

from apps.users.urls import urlpatterns as user_urls
from apps.institutions.urls import urlpatterns as institution_urls


urlpatterns = [
    path('', include(user_urls)),
    path('', include(institution_urls)),
]