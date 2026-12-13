# Rapport du Sprint 2 (Semaines 3 et 4)

## Objectifs

- Passage d'un quiz chronométré : démarrage sans corrigé, soumission contrôlée par l'horloge du serveur.
- Correction automatique, score pondéré et tirage aléatoire par difficulté.
- Import CSV/JSON avec rapport de rejets, import Open Trivia DB (timeout, cache).
- Classement (leaderboard) et consultation des résultats.
- Déploiement en ligne (Vercel, Render, Neon), ADR, soutenance.

## Tâches par membre

| Membre | Tâches |
|---|---|
| Djed Bousetla | `POST /quizzes/{id}/attempts` et `POST /attempts/{id}/submit`, verrou `FOR UPDATE`, états `REJECTED_LATE` et `EXPIRED`, tests d'intégration des tentatives |
| Mohammed Yakoub DJOUDI | Service d'import (nettoyage, validation, doublons, rapport), client Open Trivia DB avec cache, requête de classement, tests de l'import |
| Rahmaoui Ahmed Yacine | Écrans étudiant (liste des quiz, passage avec compte à rebours, résultat, classement) et enseignant (import, rapport), indicateurs de chargement, déploiement, diagrammes à jour, support de soutenance |

## Obstacles rencontrés

- Démarrage à froid de Render (~30 s) : message d'attente côté frontend et route `GET /health`.
- Suspension de la base Neon après inactivité : `pool_pre_ping` activé.
- Open Trivia DB limite les appels rapprochés : ajout d'un cache et d'un timeout court.

## Changement de Cap et Leçons Apprises

- **Changement de cap :** le classement n'est pas une table, il est calculé par requête sur les tentatives `SUBMITTED` : une seule source de vérité et pas de désynchronisation.
- **Leçon :** les diagrammes UML doivent rester fidèles au code ; les mettre à jour à chaque changement de modèle.
- **Leçon :** prévoir tôt les contraintes de l'hébergement gratuit (veille, suspension) plutôt que les découvrir au déploiement.
