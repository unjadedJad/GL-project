# Journal des décisions d'architecture

## ADR-1 : Modélisation et concurrence

**Contexte.** Le chrono doit être contrôlé côté serveur, la correction doit porter sur les questions réellement posées, et un étudiant ne doit jamais avoir deux tentatives simultanées sur un même quiz, même en cas de double clic ou de requêtes parallèles.

**Alternatives envisagées.**
1. Vérifier dans le code Python qu'aucune tentative `IN_PROGRESS` n'existe, puis insérer. Risque de condition de concurrence entre deux requêtes simultanées.
2. Tirer les questions à la volée à chaque affichage et ne rien stocker. La correction ne serait plus fiable.
3. Stocker le tirage et contraindre l'unicité directement en base.

**Décision.** Option 3 :
- table `attempt_questions` qui fige le tirage aléatoire de la tentative ;
- index unique partiel `UNIQUE(student_id, quiz_id) WHERE status = 'IN_PROGRESS'` ;
- `deadline_at = started_at + durée max`, calculé uniquement avec l'horloge du serveur ;
- soumission dans une transaction avec `SELECT … FOR UPDATE` sur la tentative ;
- statuts `IN_PROGRESS`, `SUBMITTED`, `REJECTED_LATE`, `EXPIRED`.

**Justification.** C'est la base de données qui garantit l'invariant, pas l'application : deux requêtes concurrentes ne peuvent pas le violer. Le verrou de ligne empêche la double soumission. Les états sont stockés en `VARCHAR` plutôt qu'en type `ENUM` natif, ce qui simplifie les migrations.

## ADR-2 : Intégration externe et performance

**Contexte.** L'import de questions vient de fichiers CSV/JSON « sales » et de l'API Open Trivia DB, qui peut être lente, limitée en quota ou indisponible. Le classement est lu souvent.

**Alternatives envisagées.**
1. Rejeter tout le fichier à la première erreur.
2. Importer ligne par ligne avec un commit par ligne.
3. Valider ligne par ligne, consigner les rejets, puis insérer le lot valide en une seule transaction.
4. Appeler Open Trivia DB sans cache ni timeout.

**Décision.**
- Option 3 : une ligne invalide n'arrête jamais l'import ; elle est enregistrée dans `rejected_rows` (numéro de ligne, contenu brut, motif). Le statut de l'import est `COMPLETED`, `PARTIAL` ou `FAILED`.
- Anti-doublon par `content_hash` (SHA-256 de l'énoncé normalisé) avec contrainte `UNIQUE(quiz_id, content_hash)`.
- Appels Open Trivia DB avec timeout court, cache, et repli propre si l'API est indisponible.
- Index sur toutes les clés étrangères, index `(quiz_id, difficulty)` pour le tirage et `(quiz_id, status, score)` pour le classement. Le classement est calculé par requête, il n'est pas stocké.

**Justification.** Un import partiel exploitable avec un rapport clair est plus utile qu'un échec global. La transaction unique évite les états intermédiaires. Le timeout et le cache empêchent qu'une API tierce lente bloque l'application, ce qui compte sur un hébergement gratuit.

## ADR-3 : Sécurité et déploiement

**Contexte.** Deux rôles (enseignant, étudiant), des corrigés à ne jamais divulguer, et un hébergement 100 % gratuit : Render s'endort après 15 min, Neon peut suspendre la base.

**Alternatives envisagées.**
1. Sessions côté serveur avec cookies.
2. JWT avec contrôle de rôle seulement côté frontend.
3. JWT avec durée d'expiration, rôle et appartenance contrôlés côté serveur.

**Décision.**
- Option 3 : JWT signé (`HS256`) avec expiration, mots de passe hachés avec `bcrypt`.
- Contrôle d'accès côté serveur (RBAC + vérification que la ressource appartient à l'utilisateur) : un étudiant ne peut ni voir ni soumettre la tentative d'un autre.
- Le champ `is_correct` des choix n'est jamais inclus dans les réponses de l'API avant la soumission.
- CORS limité à l'URL Vercel et à `localhost`.
- Toute la configuration passe par des variables d'environnement.
- Route `GET /health` et message d'attente côté frontend pour le démarrage à froid de Render ; `pool_pre_ping` pour reconnecter la base Neon après suspension.

**Justification.** Les décisions de sécurité prises seulement côté client sont contournables. Les JWT à expiration conviennent à une API sans état hébergée sur un serveur qui s'endort. Les contraintes de l'hébergement gratuit sont traitées explicitement au lieu d'être subies.
