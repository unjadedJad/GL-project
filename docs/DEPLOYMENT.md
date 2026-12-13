# Guide de déploiement

Tout est hébergé sur des offres gratuites, sans carte bancaire.

| Composant | Plateforme | Nom du projet |
|---|---|---|
| Base de données | Neon (PostgreSQL) | `gl-project-db` |
| Backend | Render (Web Service gratuit) | `gl-project-api` |
| Frontend | Vercel | `gl-project` |

Déployer dans cet ordre : base → backend → frontend → retour sur le backend pour le CORS.

## 1. Base de données (Neon)

1. Créer un compte sur neon.tech, puis un projet `gl-project-db`.
2. Copier la chaîne de connexion et la mettre au format SQLAlchemy :
   `postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require`

## 2. Backend (Render)

1. Sur render.com : **New → Web Service**, connecter le dépôt `unjadedJad/GL-project`.
2. Réglages :
   - Name : `gl-project-api`
   - Root Directory : `backend`
   - Runtime : Python 3
   - Build Command : `pip install -r requirements.txt && alembic upgrade head`
   - Start Command : `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Plan : Free
3. Ajouter les variables d'environnement (tableau plus bas).
4. Vérifier : `https://gl-project-api.onrender.com/health` renvoie `{"status":"ok"}` et `/docs` affiche Swagger.
5. Charger les données de démonstration une fois, depuis le poste local, avec `DATABASE_URL` pointant vers Neon :
   ```bash
   cd backend
   DATABASE_URL="postgresql+psycopg://…" python -m scripts.seed
   ```

## 3. Frontend (Vercel)

1. Sur vercel.com : **Add New → Project**, importer le dépôt.
2. Réglages :
   - Project Name : `gl-project`
   - Root Directory : `frontend`
   - Framework Preset : Vite
3. Variable : `VITE_API_URL=https://gl-project-api.onrender.com`
4. Déployer. L'URL obtenue est `https://gl-project.vercel.app`.

## 4. CORS

Retourner sur Render et mettre `CORS_ORIGINS=https://gl-project.vercel.app,http://localhost:5173`, puis redéployer le backend.

## Variables d'environnement

| Variable | Où | Description | Exemple |
|---|---|---|---|
| `DATABASE_URL` | Render | Connexion PostgreSQL Neon | `postgresql+psycopg://user:pass@host/db?sslmode=require` |
| `JWT_SECRET` | Render | Secret de signature des JWT (long et aléatoire) | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `JWT_EXPIRE_MINUTES` | Render | Durée de validité du token | `60` |
| `CORS_ORIGINS` | Render | Origines autorisées, séparées par des virgules | `https://gl-project.vercel.app,http://localhost:5173` |
| `VITE_API_URL` | Vercel | URL publique de l'API | `https://gl-project-api.onrender.com` |

## Particularités des offres gratuites

- Render s'endort après 15 minutes d'inactivité : la première requête prend environ 30 s. Le frontend affiche un message d'attente et le backend expose `GET /health`.
- Neon suspend la base après inactivité : `pool_pre_ping` est activé pour reconnecter automatiquement.
- Le disque de Render est éphémère : aucun fichier uploadé n'y est conservé (les imports sont traités en mémoire).
