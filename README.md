# EducPay API

Une API Django REST Framework pour gérer les paiements éducatifs, les utilisateurs et les institutions.

## 📋 Description

EducPay API est une plateforme backend complète pour la gestion des paiements dans le secteur éducatif, offrant une architecture modulaire et scalable avec support WebSocket pour les mises à jour en temps réel.

## 🚀 Fonctionnalités

- **Gestion des Utilisateurs** : Création, authentification et gestion des profils utilisateurs
- **Gestion des Institutions** : Administration des institutions éducatives
- **Gestion des Paiements** : Traitement sécurisé des paiements avec numéro de carte
- **WebSocket** : Communications en temps réel via Django Channels
- **Permissions** : Contrôle d'accès basé sur les rôles
- **Configuration Multi-environnement** : Support pour développement, production

## 📁 Structure du Projet

```
educpay_api/
├── apps/
│   ├── institutions/          # App gestion des institutions
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── permissions.py
│   │   ├── routing.py         # Configuration WebSocket
│   │   ├── consumers.py       # Consumers WebSocket
│   │   ├── migrations/
│   │   ├── tests.py
│   │   └── urls.py
│   ├── users/                 # App gestion des utilisateurs
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── permissions.py
│   │   ├── migrations/
│   │   ├── tests.py
│   │   └── urls.py
│   └── urls.py
├── core/                      # App core (utilitaires et modèles partagés)
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── signals.py
│   ├── utils.py
│   ├── tests.py
│   └── apps.py
├── myproject/
│   ├── config/                # Configuration par environnement
│   │   ├── base.py            # Configuration de base
│   │   ├── dev.py             # Configuration développement
│   │   └── prod.py            # Configuration production
│   ├── asgi.py                # Configuration ASGI (Uvicorn/Daphne)
│   ├── wsgi.py                # Configuration WSGI
│   └── urls.py
├── requirements/              # Dépendances par environnement
│   ├── common.txt
│   ├── local.txt
│   └── production.txt
├── manage.py
└── README.md
```

## 🛠️ Installation

### Prérequis
- Python 3.8+
- pip ou Poetry

### 1. Cloner le repository
```bash
git clone https://github.com/Ralphlandry/educpay_api.git
cd educpay_api
```

### 2. Créer un environnement virtuel
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Installer les dépendances
```bash
# Pour le développement
pip install -r requirements/local.txt

# Pour la production
pip install -r requirements/production.txt
```

### 4. Configurer les variables d'environnement
```bash
# Créer un fichier .env

# Base de données
DATABASE_URL=sqlite:///db.sqlite3
SECRET_KEY=votre-clé-secrète-ici

# Debug mode
DEBUG=True

# Allowed hosts
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 5. Executez les migrations
```bash
python manage.py migrate
```

### 6. Créer un superutilisateur
```bash
python manage.py createsuperuser
```

### 7. Executer le serveur de développement
```bash
# Avec Django
python manage.py runserver

# Ou avec Daphne (pour WebSocket)
daphne -b 0.0.0.0 -p 8000 myproject.asgi:application
```

Le serveur sera accessible sur `http://localhost:8000`

## 📡 API Endpoints

### Users
- `GET/POST /api/users/` - Lister/créer les utilisateurs
- `GET/PUT/DELETE /api/users/{id}/` - Détails/modifier/supprimer un utilisateur
- `POST /api/users/login/` - Authentification
- `POST /api/users/logout/` - Déconnexion

### Institutions
- `GET/POST /api/institutions/` - Lister/créer les institutions
- `GET/PUT/DELETE /api/institutions/{id}/` - Détails/modifier/supprimer
- `GET /api/institutions/{id}/payments/` - Paiements par institution

## 🔐 Authentification

L'API utilise l'authentification basée sur les tokens. Pour accéder aux endpoints protégés:

```bash
# Token required in header
Authorization: Token <votre-token>
```

## 🧪 Tests

Exécuter la suite de tests:
```bash
python manage.py test
```

Avec couverture:
```bash
coverage run --source='.' manage.py test
coverage report
```

## 🔌 WebSocket

Les institutions supportent les connexions WebSocket pour les mises à jour en temps réel:

```javascript
// Connexion WebSocket
const socket = new WebSocket('ws://localhost:8000/ws/institutions/1/');

socket.onmessage = function(e) {
    console.log('Message reçu:', e.data);
};
```

## 📊 Configuration par Environnement

### Développement
```bash
export DJANGO_SETTINGS_MODULE=myproject.config.dev
python manage.py runserver
```

### Production
```bash
export DJANGO_SETTINGS_MODULE=myproject.config.prod
gunicorn myproject.wsgi:application
```

## 📦 Dépendances Principales

- **Django** - Framework web
- **Django REST Framework** - API REST
- **Django Channels** - WebSocket
- **Celery** - File d'attente asynchrone (optionnel)
- **PostgreSQL/SQLite** - Bases de données

## 🔧 Configuration Avancée

### Base de données PostgreSQL (Production)
```python
# Dans config/prod.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'educpay_db',
        'USER': 'postgres',
        'PASSWORD': 'your-password',
        'HOST': '127.0.0.1',
        'PORT': '5432',
    }
}
```

### Channels Configuration
```python
# settings.py
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [('127.0.0.1', 6379)],
        },
    },
}
```

## 🚨 Sécurité

- Validez toujours les entrées utilisateur
- Utilisez HTTPS en production
- Configurez CORS correctement
- Activez la protection CSRF
- Gardez les secrets en variables d'environnement
- Utilisez des tokens sécurisés

## 📝 Conventions de Code

- Respectez PEP 8
- Utilisez des type hints
- Commentez le code complexe
- Écrivez des tests unitaires

## 🤝 Contribution

1. Fork le repository
2. Créez une branche feature (`git checkout -b feature/AmazingFeature`)
3. Committez vos changements (`git commit -m 'Add AmazingFeature'`)
4. Pushez vers la branche (`git push origin feature/AmazingFeature`)
5. Ouvrez une Pull Request

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

## 👤 Auteur

**Ralph Landry**
- Email: ralphsengue@gmail.com
- GitHub: [@Ralphlandry](https://github.com/Ralphlandry)

## 📞 Support

Pour toute question ou problème, ouvrez une issue sur le repository GitHub.

## 📚 Ressources Utiles

- [Documentation Django](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Django Channels](https://channels.readthedocs.io/)
- [Django Security](https://docs.djangoproject.com/en/stable/topics/security/)

---

Dernière mise à jour: 6 avril 2026