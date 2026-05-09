# IRON Coach — Coach Musculation IA

Coach sportif IA conversationnel sur Telegram. Programme personnalisé sur 12 semaines avec adaptation en temps réel (fatigue, temps disponible, équipement).

## Architecture

```
Telegram ──webhook──▸ FastAPI ──▸ Coach Service ──▸ Anthropic API
                        │
                        ├── Periodization Engine (déterministe)
                        ├── Exercise Catalog (40+ exercices, équivalences)
                        └── SQLite / PostgreSQL (profils, programmes, conversations)
```

**Backend** : Python / FastAPI — async, repository pattern, dependency injection
**Frontend V1** : Bot Telegram (zéro code frontend)
**Frontend V2** : App web React (même API REST)

## Structure du projet

```
iron-coach/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # Pydantic Settings
│   ├── models/
│   │   └── domain.py         # Business entities
│   ├── db/
│   │   ├── engine.py         # SQLAlchemy async engine
│   │   ├── models.py         # ORM models
│   │   └── repository.py     # Data access layer
│   ├── services/
│   │   ├── exercise_db.py    # Catalog + substitutions
│   │   ├── periodization.py  # Program generation
│   │   └── coach.py          # Anthropic integration
│   ├── bot/
│   │   └── telegram.py       # Telegram handler
│   └── routes/
│       ├── chat.py           # REST API
│       ├── users.py          # User management
│       └── webhook.py        # Telegram webhook
├── requirements.txt
├── Dockerfile
├── railway.toml
└── .env.example
```

## Lancement local

### 1. Prérequis

- Python 3.11+
- Un compte Anthropic avec une clé API
- Un bot Telegram (via @BotFather)

### 2. Créer le bot Telegram

1. Ouvre Telegram et cherche `@BotFather`
2. Envoie `/newbot`
3. Suis les instructions, choisis un nom (ex: IRON Coach) et un username (ex: iron_coach_bot)
4. Copie le token fourni

### 3. Installation

```bash
cd iron-coach
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configuration

```bash
cp .env.example .env
# Éditer .env avec tes clés
```

### 5. Lancer en local

```bash
uvicorn app.main:app --reload --port 8000
```

Le serveur tourne sur http://localhost:8000

### 6. Exposer en local pour Telegram (dev)

Telegram a besoin d'une URL publique pour le webhook. Utilise ngrok :

```bash
# Installer ngrok: https://ngrok.com/download
ngrok http 8000
```

Puis configure le webhook manuellement :

```bash
curl -X POST "https://api.telegram.org/bot<TON_TOKEN>/setWebhook" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://xxxx.ngrok.io/webhook/telegram", "secret_token": "ton-secret"}'
```

## Déploiement sur Railway

### 1. Préparer

```bash
# Initialiser git si ce n'est pas fait
git init
git add .
git commit -m "Initial commit"
```

### 2. Déployer

1. Crée un compte sur [railway.app](https://railway.app)
2. `New Project` → `Deploy from GitHub Repo` (ou CLI)
3. Ajouter les variables d'environnement dans Railway :
   - `ANTHROPIC_API_KEY`
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_WEBHOOK_SECRET`
   - `BASE_URL` → l'URL fournie par Railway (ex: `https://iron-coach-production.up.railway.app`)
   - `DATABASE_URL` → garder SQLite pour commencer, ou ajouter un plugin PostgreSQL Railway

4. Le webhook Telegram se configure automatiquement au démarrage de l'app

### 3. Vérifier

```bash
curl https://ton-url.up.railway.app/health
# → {"status": "ok", "app": "IRON Coach"}
```

## API REST

En plus de Telegram, l'API REST est disponible pour un futur frontend web :

```bash
# Créer un utilisateur
POST /api/users/
{"name": "Alex", "level": "intermediate", "sessions_per_week": 3, "goal": "recomposition"}

# Envoyer un message au coach
POST /api/chat/send
{"user_id": "xxx", "message": "Je suis à la salle, j'ai 45 min"}

# Historique de conversation
GET /api/chat/history/{user_id}

# Programme actif
GET /api/users/{user_id}/program
```

## Évolutions prévues

- [ ] Tracking de la semaine en cours (auto-incrément)
- [ ] Intégration Strava (récupération activités cardio)
- [ ] Intégration Apple HealthKit / Google Health Connect
- [ ] Frontend web React
- [ ] Notifications proactives (rappel séance, deload)
- [ ] Support 4-6 séances/semaine
- [ ] Fine-tuning du prompt par feedback utilisateur
- [ ] Migration PostgreSQL pour la production
