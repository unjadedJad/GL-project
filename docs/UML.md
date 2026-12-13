# QuizArena — Modélisation UML

Ce document regroupe les six diagrammes demandés, écrits en Mermaid (rendu natif sur GitHub). Ils portent uniquement sur le cœur métier : chronométrage et correction côté serveur, score pondéré avec tirage aléatoire par difficulté, import de questions « sales » avec rapport de rejets, et classement. Les opérations CRUD simples et la connexion basique ne sont volontairement pas modélisées.

Stack retenue : frontend React sur Vercel, backend FastAPI sur Render, PostgreSQL sur Neon.

---

## 1. Diagramme de cas d'utilisation

Il délimite le périmètre du MVP : deux acteurs humains (enseignant ou tuteur, étudiant) et un système externe (Open Trivia DB). Les relations « include » et « extend » mettent en évidence les deux contraintes métier : le contrôle du chrono côté serveur et le rapport d'import.

```mermaid
flowchart LR
    ens["Enseignant / Tuteur"]
    etu["Étudiant"]
    otdb["Open Trivia DB<br/>(API externe)"]

    subgraph SYS["QuizArena : périmètre du MVP"]
        uc1(["S'authentifier"])
        uc2(["Créer un quiz"])
        uc3(["Gérer les questions QCM"])
        uc4(["Configurer le barème<br/>et le tirage par difficulté"])
        uc5(["Importer des questions<br/>depuis un fichier CSV / JSON"])
        uc6(["Importer des questions<br/>depuis Open Trivia DB"])
        uc7(["Consulter le rapport d'import"])
        uc8(["Valider les lignes importées"])
        uc9(["Publier un quiz"])
        uc10(["Consulter les résultats<br/>des tentatives"])
        uc11(["Lister les quiz publiés"])
        uc12(["Passer un quiz chronométré"])
        uc13(["Contrôler le chrono<br/>côté serveur"])
        uc14(["Corriger automatiquement<br/>et calculer le score"])
        uc15(["Consulter son résultat"])
        uc16(["Consulter le classement"])
    end

    ens --- uc1
    etu --- uc1
    ens --- uc2
    ens --- uc3
    ens --- uc5
    ens --- uc6
    ens --- uc7
    ens --- uc9
    ens --- uc10
    ens --- uc16
    etu --- uc11
    etu --- uc12
    etu --- uc15
    etu --- uc16
    uc6 --- otdb

    uc4 -.->|"«extend»"| uc2
    uc5 -.->|"«include»"| uc8
    uc6 -.->|"«include»"| uc8
    uc5 -.->|"«include»"| uc7
    uc6 -.->|"«include»"| uc7
    uc12 -.->|"«include»"| uc13
    uc12 -.->|"«include»"| uc14
    uc12 -.->|"«include»"| uc1
```

---

## 2. Diagramme de classes (modèle de données)

Il sert de plan directeur aux modèles de l'ORM. Deux choix à noter : le tirage aléatoire est figé dans `AttemptQuestion` (ce qui garantit que la correction porte sur les questions réellement posées), et le classement n'est pas une table, il se calcule par requête sur les tentatives au statut `SUBMITTED`.

```mermaid
classDiagram
    direction LR

    class User {
        +UUID id
        +String email
        +String password_hash
        +String full_name
        +Role role
        +DateTime created_at
    }

    class Quiz {
        +UUID id
        +UUID owner_id
        +String title
        +String description
        +int duration_max_seconds
        +int network_margin_seconds
        +Decimal points_correct
        +Decimal points_wrong
        +bool is_published
        +DateTime created_at
        +publish()
    }

    class DrawRule {
        +UUID id
        +UUID quiz_id
        +Difficulty difficulty
        +int question_count
    }

    class Question {
        +UUID id
        +UUID quiz_id
        +String text
        +Difficulty difficulty
        +QuestionSource source
        +String external_id
        +String content_hash
    }

    class Choice {
        +UUID id
        +UUID question_id
        +String label
        +bool is_correct
        +int position
    }

    class Attempt {
        +UUID id
        +UUID quiz_id
        +UUID student_id
        +AttemptStatus status
        +DateTime started_at
        +DateTime deadline_at
        +DateTime submitted_at
        +Decimal score
        +Decimal max_score
        +isWithinDeadline(now) bool
        +grade()
    }

    class AttemptQuestion {
        +UUID id
        +UUID attempt_id
        +UUID question_id
        +int position
        +UUID selected_choice_id
        +bool is_correct
        +Decimal points_awarded
    }

    class ImportJob {
        +UUID id
        +UUID quiz_id
        +UUID created_by
        +ImportSourceType source_type
        +String filename
        +int total_rows
        +int imported_rows
        +int rejected_rows
        +ImportStatus status
        +DateTime created_at
    }

    class RejectedRow {
        +UUID id
        +UUID import_job_id
        +int line_number
        +String raw_content
        +String reason
    }

    class Role {
        <<enumeration>>
        TEACHER
        STUDENT
    }
    class Difficulty {
        <<enumeration>>
        EASY
        MEDIUM
        HARD
    }
    class QuestionSource {
        <<enumeration>>
        MANUAL
        FILE
        OPENTDB
    }
    class AttemptStatus {
        <<enumeration>>
        IN_PROGRESS
        SUBMITTED
        REJECTED_LATE
        EXPIRED
    }
    class ImportSourceType {
        <<enumeration>>
        CSV
        JSON
        OPENTDB
    }
    class ImportStatus {
        <<enumeration>>
        COMPLETED
        PARTIAL
        FAILED
    }

    User "1" --> "0..*" Quiz : crée (enseignant)
    User "1" --> "0..*" Attempt : passe (étudiant)
    User "1" --> "0..*" ImportJob : lance
    Quiz "1" *-- "1..*" Question : contient
    Quiz "1" *-- "1..*" DrawRule : définit le tirage
    Question "1" *-- "2..*" Choice : propose
    Quiz "1" --> "0..*" Attempt : est passé par
    Attempt "1" *-- "1..*" AttemptQuestion : tirage figé
    AttemptQuestion "0..*" --> "1" Question : porte sur
    AttemptQuestion "0..*" --> "0..1" Choice : choix sélectionné
    Quiz "1" --> "0..*" ImportJob : reçoit
    ImportJob "1" *-- "0..*" RejectedRow : produit
    ImportJob ..> Question : crée

    User ..> Role
    Question ..> Difficulty
    Question ..> QuestionSource
    Attempt ..> AttemptStatus
    ImportJob ..> ImportStatus
    ImportJob ..> ImportSourceType
```

Contraintes d'intégrité associées : `UNIQUE(attempt_id, question_id)` sur `AttemptQuestion`, `UNIQUE(quiz_id, content_hash)` sur `Question` pour éviter les doublons à l'import, et un index unique partiel sur `Attempt(student_id, quiz_id)` où `status = 'IN_PROGRESS'` pour interdire deux tentatives simultanées.

---

## 3. Diagramme de séquence : démarrage et soumission d'une tentative

C'est le flux critique du projet. Il montre que le corrigé n'est jamais envoyé au démarrage, que `started_at` est enregistré par le serveur, et que la soumission est contrôlée avec l'horloge du serveur (échéance + marge réseau). Le verrou `FOR UPDATE` protège contre une double soumission simultanée.

```mermaid
sequenceDiagram
    autonumber
    actor E as Étudiant
    participant FE as Frontend (React / Vercel)
    participant API as Backend (FastAPI / Render)
    participant DB as PostgreSQL (Neon)

    Note over E,DB: Phase 1 : démarrage de la tentative (aucun corrigé envoyé)
    E->>FE: Clique sur « Démarrer le quiz »
    FE->>API: POST /quizzes/{id}/attempts (JWT)
    API->>API: Vérifie le JWT et le rôle STUDENT
    API->>DB: SELECT quiz, règles de tirage, tentative IN_PROGRESS de l'étudiant
    DB-->>API: quiz + draw_rules + tentative éventuelle
    alt Quiz introuvable ou non publié
        API-->>FE: 404 Not Found
    else Une tentative est déjà en cours
        API-->>FE: 409 Conflict
    else Démarrage autorisé
        API->>DB: Tirage aléatoire par difficulté (ORDER BY random() LIMIT n)
        DB-->>API: questions tirées
        API->>DB: INSERT attempt (started_at = now serveur, deadline_at = started_at + durée max, status = IN_PROGRESS)
        API->>DB: INSERT attempt_questions (tirage figé)
        DB-->>API: COMMIT OK
        Note right of API: Le champ is_correct des choix n'est JAMAIS inclus
        API-->>FE: 201 {attempt_id, started_at, durée max, questions avec libellés des choix}
        FE-->>E: Affiche les questions et un compte à rebours indicatif
    end

    Note over E,DB: Phase 2 : soumission et contrôle du chrono côté serveur
    E->>FE: Répond puis clique sur « Soumettre » (ou fin du compte à rebours)
    FE->>API: POST /attempts/{id}/submit {réponses}
    API->>DB: BEGIN puis SELECT attempt FOR UPDATE
    DB-->>API: attempt (status, student_id, deadline_at)
    API->>API: now = horloge du serveur (UTC)
    alt La tentative appartient à un autre étudiant
        API->>DB: ROLLBACK
        API-->>FE: 403 Forbidden
    else status différent de IN_PROGRESS
        API->>DB: ROLLBACK
        API-->>FE: 409 Conflict (déjà soumise ou clôturée)
    else now dépasse deadline_at + marge réseau
        API->>DB: UPDATE attempt (status = REJECTED_LATE, submitted_at = now, score = 0)
        API->>DB: COMMIT
        API-->>FE: 410 Gone (soumission hors délai)
        FE-->>E: Message « temps écoulé, soumission rejetée »
    else Réponses invalides (question hors tirage ou choix étranger)
        API->>DB: ROLLBACK
        API-->>FE: 422 Unprocessable Entity
    else Soumission dans les temps
        API->>DB: SELECT choix corrects des questions tirées
        DB-->>API: bonnes réponses
        API->>API: Calcule le score (+points_correct, -points_wrong, 0 si sans réponse)
        API->>DB: UPDATE attempt_questions (choix, is_correct, points_awarded)
        API->>DB: UPDATE attempt (status = SUBMITTED, submitted_at = now, score)
        API->>DB: COMMIT
        API-->>FE: 200 {score, max_score, correction}
        FE-->>E: Affiche le résultat
    end
```

---

## 4. Diagramme d'états-transitions : cycle de vie d'une tentative

L'entité centrale du projet est la tentative (`Attempt`). Les gardes entre crochets sont évaluées par le serveur. Une tentative clôturée ne peut plus changer d'état.

```mermaid
stateDiagram-v2
    [*] --> IN_PROGRESS : démarrer [quiz publié, aucune tentative en cours, tirage non vide] / started_at = now
    IN_PROGRESS --> SUBMITTED : soumettre [now <= deadline_at + marge_réseau, réponses valides] / correction et score
    IN_PROGRESS --> REJECTED_LATE : soumettre [now > deadline_at + marge_réseau] / score = 0
    IN_PROGRESS --> EXPIRED : détection d'abandon [now > deadline_at + marge_réseau, aucune soumission] / score = 0
    SUBMITTED --> [*]
    REJECTED_LATE --> [*]
    EXPIRED --> [*]

    note right of IN_PROGRESS
        Le chrono est porté par le serveur
        deadline_at = started_at + durée max
    end note
    note right of SUBMITTED
        Seules les tentatives SUBMITTED
        comptent dans le classement
    end note
    note left of EXPIRED
        Transitions interdites :
        SUBMITTED vers IN_PROGRESS (pas de reprise),
        double soumission (409),
        REJECTED_LATE vers SUBMITTED
    end note
```

---

## 5. Diagramme d'activité : nettoyage et validation d'un import

Il décrit l'algorithme de l'import en masse, ligne par ligne. Une ligne invalide n'interrompt jamais l'import : elle est consignée avec son numéro et son motif, puis le lot valide est inséré en une seule transaction. Les questions venant d'Open Trivia DB passent par la même validation.

```mermaid
flowchart TD
    A(["Début : l'enseignant lance un import"]) --> B{"Source de l'import ?"}

    B -->|"Fichier CSV / JSON"| C["Recevoir le fichier"]
    C --> D{"Extension, taille max<br/>et encodage UTF-8 valides ?"}
    D -->|"Non"| X1["Refuser l'import : 400 Bad Request"]
    D -->|"Oui"| E["Détecter le format<br/>et découper en lignes"]
    E --> F{"Fichier lisible<br/>(syntaxe CSV / JSON) ?"}
    F -->|"Non"| X2["Statut FAILED + message d'erreur"]
    F -->|"Oui"| G

    B -->|"Open Trivia DB"| T["Appeler l'API<br/>avec timeout, après vérification du cache"]
    T --> T2{"Réponse reçue et code de réponse OK ?"}
    T2 -->|"Non (timeout, panne, quota)"| X3["Statut FAILED<br/>ou repli sur le cache"]
    T2 -->|"Oui"| U["Convertir en lignes :<br/>décoder les entités HTML,<br/>mapper la difficulté"]
    U --> G

    G["Lire la ligne suivante"] --> H["Nettoyer : trim, espaces multiples,<br/>balises HTML, casse de la difficulté"]
    H --> I{"Champs obligatoires présents<br/>(énoncé, choix, bonne réponse) ?"}
    I -->|"Non"| R["Ajouter aux rejets :<br/>n° de ligne + motif"]
    I -->|"Oui"| J{"Difficulté valide<br/>(easy / medium / hard) ?"}
    J -->|"Non"| R
    J -->|"Oui"| K{"Au moins 2 choix<br/>et exactement 1 bonne réponse ?"}
    K -->|"Non"| R
    K -->|"Oui"| L{"Doublon ?<br/>(hash de l'énoncé, dans la base ou dans le lot)"}
    L -->|"Oui"| R
    L -->|"Non"| V["Ajouter au lot valide"]

    R --> W{"Reste-t-il des lignes ?"}
    V --> W
    W -->|"Oui"| G
    W -->|"Non"| M["Insérer le lot valide<br/>en masse (une seule transaction)"]
    M --> N["Enregistrer l'ImportJob<br/>et les lignes rejetées"]
    N --> O["Générer le rapport :<br/>total, importées, rejetées, motifs"]
    O --> P{"Bilan de l'import"}
    P -->|"Aucune ligne importée"| S1["Statut FAILED"]
    P -->|"Au moins une ligne rejetée"| S2["Statut PARTIAL"]
    P -->|"Aucun rejet"| S3["Statut COMPLETED"]

    X1 --> Z(["Fin"])
    X2 --> Z
    X3 --> Z
    S1 --> Z
    S2 --> Z
    S3 --> Z
```

---

## 6. Diagramme de déploiement (avec composants)

Il représente l'architecture réellement déployée sur des hébergements gratuits, avec les protocoles utilisés entre chaque nœud. Particularités des offres gratuites à garder en tête : le service Render se met en veille après inactivité (premier appel lent), et la base Neon se suspend aussi, d'où des timeouts de connexion à prévoir côté backend.

```mermaid
flowchart LR
    subgraph CLIENT["Poste client"]
        B["Navigateur web<br/>(enseignant / étudiant)"]
    end

    subgraph VERCEL["Vercel : hébergement statique + CDN"]
        FE["Frontend SPA React<br/>(build statique)"]
    end

    subgraph RENDER["Render : Web Service gratuit"]
        subgraph API["Backend FastAPI (Uvicorn)"]
            RT["Routers REST<br/>+ Swagger /docs"]
            AUTH["Auth JWT<br/>+ contrôle d'accès RBAC"]
            QS["Service Quiz"]
            AS["Service Tentatives<br/>(chrono, correction, score)"]
            IS["Service Import<br/>(CSV / JSON / OpenTDB)"]
            ORM["SQLAlchemy<br/>+ migrations Alembic"]
        end
    end

    subgraph NEON["Neon : PostgreSQL managé"]
        DB[("PostgreSQL")]
    end

    EXT["Open Trivia DB<br/>opentdb.com/api.php"]

    B -->|"HTTPS : chargement de l'application"| FE
    B -->|"HTTPS / REST JSON + JWT (CORS autorisé pour Vercel)"| RT
    RT --> AUTH
    RT --> QS
    RT --> AS
    RT --> IS
    QS --> ORM
    AS --> ORM
    IS --> ORM
    AUTH --> ORM
    ORM -->|"TLS / PostgreSQL (sslmode=require)"| DB
    IS -->|"HTTPS / REST (timeout + cache)"| EXT
```
