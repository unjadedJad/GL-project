# Rapport du Sprint 1 (Semaines 1 et 2)

## Objectifs

- Initialiser le dépôt GitHub, le tableau Kanban et la pipeline CI.
- Produire les 6 diagrammes UML (`docs/UML.md`) et valider la conception.
- Mettre en place le modèle de données (modèles SQLAlchemy, migration initiale, seed).
- Authentification JWT avec rôles enseignant et étudiant.
- Squelette du frontend (React, Vite, Tailwind) connecté à l'API.

## Tâches par membre

| Membre | Tâches |
|---|---|
| Djed Bousetla | Modèles SQLAlchemy et migration Alembic, authentification JWT et RBAC, script de seed, tests unitaires du scoring |
| Mohammed Yakoub DJOUDI | Diagramme de classes et diagramme d'activité (import), endpoints de création de quiz et de questions QCM, première version du parseur d'import |
| Rahmaoui Ahmed Yacine | Dépôt GitHub, pipeline CI, configuration lint (ruff, black, ESLint, Prettier), squelette React, déploiement initial, README |

## Obstacles rencontrés

- Premier `git push` refusé : le dépôt GitHub contenait déjà des fichiers créés à l'initialisation, et l'authentification par mot de passe n'est plus acceptée (token requis).
- Choix du stockage des états : un type `ENUM` natif PostgreSQL complique les migrations, d'où l'usage de `VARCHAR`.
- Configuration d'Alembic : le package `app` n'était pas trouvé tant que `prepend_sys_path` n'était pas défini.

## Changement de Cap et Leçons Apprises

- **Changement de cap :** l'unicité d'une tentative en cours, d'abord prévue dans le code Python, est déplacée en base avec un index unique partiel (voir ADR-1). Cela évite les conditions de concurrence.
- **Leçon :** configurer l'authentification Git (token) et vérifier que le dépôt distant est vide avant le premier push.
- **Leçon :** valider les règles métier par des tests unitaires dès le début, avant d'écrire les routes.
