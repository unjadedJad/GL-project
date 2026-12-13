# QuizArena

[![CI](https://github.com/unjadedJad/GL-project/actions/workflows/ci.yml/badge.svg)](https://github.com/unjadedJad/GL-project/actions/workflows/ci.yml)

Plateforme d'évaluations chronométrées et de classements : chronométrage et correction côté serveur, score pondéré avec tirage aléatoire par difficulté, import de questions avec rapport de rejets, leaderboard.

## Équipe

| Membre | GitHub | Responsabilité principale |
|---|---|---|
| Djed Bousetla | [@unjadedJad](https://github.com/unjadedJad) | Cœur backend : modèles, migrations, tentatives (chrono, tirage, correction), sécurité |
| Mohammed Yakoub DJOUDI | [@Jakob-med](https://github.com/Jakob-med) | Gestion des quiz et questions, import CSV/JSON/Open Trivia DB, classement |
| Rahmaoui Ahmed Yacine | [@rahmaouiahmedyacine](https://github.com/rahmaouiahmedyacine) | Frontend React, CI/CD, déploiement, documentation |

## Liens

| Ressource | URL |
|---|---|
| Application (Vercel) | https://gl-project.vercel.app |
| API (Render) | https://gl-project-api.onrender.com |
| Documentation API (Swagger) | https://gl-project-api.onrender.com/docs |
| Kanban (GitHub Projects) | https://github.com/users/unjadedJad/projects/1 |
| Dépôt | https://github.com/unjadedJad/GL-project |

> Le serveur gratuit Render s'endort après 15 min d'inactivité : la première requête peut prendre ~30 s.

## Comptes de démonstration

Créés par `python -m scripts.seed`.

| Rôle | Email | Mot de passe |
|---|---|---|
| Enseignant | teacher@quizarena.dz | Teacher@2026 |
| Étudiant | student1@quizarena.dz | Student@2026 |
| Étudiant | student2@quizarena.dz | Student@2026 |
| Étudiant | student3@quizarena.dz | Student@2026 |

## Documentation

- [Modélisation UML (6 diagrammes)](docs/UML.md)
- [Journal des décisions d'architecture](docs/ADR.md)
- [Guide de déploiement](docs/DEPLOYMENT.md)
- [Rapport Sprint 1](docs/SPRINT_1.md) · [Rapport Sprint 2](docs/SPRINT_2.md)

## Stack

React + Vite + Tailwind CSS (Vercel) · FastAPI + SQLAlchemy + Alembic (Render) · PostgreSQL (Neon)

## Structure

```
.github/workflows/ci.yml   Pipeline CI (lint, tests, build)
backend/                   API FastAPI
  app/api/                 Routes (aucune logique métier complexe)
  app/services/            Logique métier (scoring, chrono, import…)
  app/models/              Modèles SQLAlchemy
  app/schemas/             Schémas Pydantic
  alembic/                 Migrations
  scripts/seed.py          Jeu de données de démonstration
  tests/                   unit/ et integration/
frontend/                  SPA React (Vite)
docs/                      UML, ADR, déploiement, rapports de sprint
```

## Installation en local

### Backend

```bash
git clone https://github.com/unjadedJad/GL-project.git
cd GL-project/backend
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # puis renseigner DATABASE_URL et JWT_SECRET
alembic upgrade head             # crée le schéma
python -m scripts.seed           # données de démonstration
uvicorn app.main:app --reload
```

API : http://localhost:8000 · Swagger : http://localhost:8000/docs

Sans `.env`, le backend utilise une base SQLite locale (`dev.db`) : pratique pour développer sans PostgreSQL.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Application : http://localhost:5173

## Qualité et tests

```bash
# Backend (depuis backend/)
ruff check . && black --check . && pytest

# Frontend (depuis frontend/)
npm run lint && npm run format:check && npm run build
```

## Workflow Git

- Une branche par fonctionnalité : `feat/nom-fonctionnalite`, `fix/nom-bug`.
- Fusion dans `main` uniquement via Pull Request relue par un autre membre.
- La CI doit être verte avant la fusion.
