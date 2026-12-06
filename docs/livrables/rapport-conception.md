# Rapport de conception — Plateforme LIMTIC

Référence : *Cahier des charges LIMTIC v3.0* (Partie 1 : site public et back-office ; Partie 2 : rapport d'activité annuel ; Partie 3 : moteur de recherche documentaire). Les renvois « §x.y » pointent vers ce cahier.

Ce document décrit la conception **telle qu'implémentée** dans le dépôt : chaque modèle, champ, rôle et flux cité a été relevé dans le code source (`backend/apps/*/models.py`, vues DRF, migrations, `docker-compose.yml`, `frontend/app/`).

**Sommaire**

1. [Architecture](#1-architecture)
2. [Modélisation UML](#2-modélisation-uml)
3. [Dictionnaire de données](#3-dictionnaire-de-données)
4. [Conception de la sécurité](#4-conception-de-la-sécurité)
5. [Captures d'écran](#5-captures-décran)

---

## 1. Architecture

### 1.1 Services Docker Compose

```mermaid
flowchart LR
    B["Navigateur"] -->|"HTTP :80"| P["proxy<br/>Caddy 2"]
    P -->|"/api/*, /django-admin/*, /static/*"| A["api<br/>Django 6 + DRF"]
    P -->|"/media/* (lecture seule)"| M[("volume media")]
    P -->|"tout le reste"| W["web<br/>Next.js 16 (SSR)"]
    W -->|"SSR : http://api:8000"| A
    A --> D[("db<br/>ParadeDB 0.27.1-pg18<br/>Postgres 18 + pg_search + pgvector")]
    K["worker<br/>même image que api<br/>process_jobs"] --> D
    A -->|"SMTP :1025"| L["mail<br/>Mailpit"]
    K -->|"SMTP"| L
    A -->|"DOCX vers PDF"| G["gotenberg 8<br/>LibreOffice"]
    A --- PR[("volume private")]
    K --- PR
    A --- M
```

| Service | Image / build | Rôle | Exposition |
|---|---|---|---|
| `proxy` | `caddy:2-alpine` | Point d'entrée unique, routage, compression zstd/gzip, sert `/media` directement | `${HTTP_PORT:-80}:80` |
| `web` | `./frontend` | Next.js 16 : pages publiques en Server Components, back-office `/espace` en Client Components | interne (3000) |
| `api` | `./backend` | Django 6 + DRF sous gunicorn (`-w 2 --threads 4`, modèle d'embeddings préchargé) : API REST, sessions, admin Django, Swagger (`/api/docs/`), exécute les migrations | interne (8000), healthcheck sur `/api/stats/` |
| `worker` | `./backend` (même image) | `python manage.py process_jobs` : file de traitement des documents + levée des embargos | aucune |
| `db` | `paradedb/paradedb:0.27.1-pg18` | Données relationnelles, index BM25 (`pg_search`), vecteurs (`pgvector`), file de jobs | `127.0.0.1:5433` uniquement |
| `gotenberg` | `gotenberg/gotenberg:8` | Conversion DOCX → PDF du rapport annuel (LibreOffice) | interne (3000) |
| `mail` | `axllent/mailpit:v1.29` | Serveur SMTP de développement (réinitialisation de mot de passe, notifications) | `127.0.0.1:8025` (UI) |

Volumes : `pgdata` (base), `media` (images publiques ; monté **en lecture seule** dans `proxy`), `private` (PDF des documents et rapports générés ; monté uniquement dans `api` et `worker`, jamais dans `proxy`).

### 1.2 Flux d'une requête

| Requête | Chemin |
|---|---|
| Page publique (ex. `/chercheurs`) | Navigateur → Caddy → `web` (Server Component) → `fetch http://api:8000/api/...` → HTML rendu côté serveur |
| Action back-office (ex. valider une fiche) | Navigateur (`/espace`, Client Component) → `browserApi` (`openapi-fetch`, en-tête `X-CSRFToken`) → Caddy → `api` |
| Image publique | Navigateur → Caddy → fichier du volume `media` (sans passer par Django) |
| Fichier privé (PDF, rapport) | Vue DRF avec contrôle de permission → lien signé `/api/files/<token>/` (10 min) → `PrivateFileView` lit le volume `private` |
| Document téléversé | `api` enregistre le PDF et insère un `TraitementJob` → `worker` dépile la file en base |

Même origine pour le site et l'API (tout passe par Caddy) : pas de CORS, cookie de session sans jeton dans `localStorage`.

### 1.3 Justification des choix

| Choix | Raison |
|---|---|
| Django 6 + DRF | Authentification, sessions, CSRF, migrations, admin et réinitialisation de mot de passe fournis. Python requis de toute façon pour le NLP de la Partie 3 : un seul langage côté serveur |
| Next.js 16 (App Router) | Pages publiques rendues côté serveur (SEO, performance) ; un système de design unique (shadcn/ui, Tailwind 4) |
| ParadeDB (Postgres 18 + `pg_search` + `pgvector`) | Un seul moteur pour les données, le BM25 avec pondération par champ et les vecteurs. Pas de moteur de recherche externe à synchroniser |
| File de jobs en table Postgres (`SELECT … FOR UPDATE SKIP LOCKED`) | Le cahier impose déjà la table de traitement (§25.8) ; pas de Redis ni de broker |
| Contrat d'API généré (drf-spectacular → `schema.yml` → `openapi-typescript`) | Types partagés front/back, pas de divergence de payload |
| Modèle d'embeddings local (sentence-transformers, CPU) | Aucun texte de document envoyé à un service externe |
| python-docx + Gotenberg + openpyxl | DOCX généré par code, PDF converti par LibreOffice pour rester identique au Word (§17.2), XLSX par tableau |

---

## 2. Modélisation UML

> Les diagrammes sont en Mermaid et s'affichent directement sur GitHub.

### 2.1 Acteurs

Les rôles applicatifs sont ceux de `User.Role` (`backend/apps/accounts/models.py`). Le **Visiteur** est l'utilisateur anonyme (aucun compte). Il n'existe pas de rôle « Directeur » distinct : le directeur du laboratoire utilise le rôle `SUPER_ADMIN` (le code l'indique : « Director / super-admin only », « La version avec CIN est réservée au directeur »). Le champ `Membre.est_directeur` ne sert qu'à l'affichage (page du directeur, chef de structure par défaut dans le rapport).

| Acteur | Valeur `role` | Hérite de |
|---|---|---|
| Visiteur | — (anonyme) | — |
| Membre | `MEMBRE` | Visiteur |
| Chercheur | `CHERCHEUR` | Membre |
| Administrateur | `ADMIN` | Chercheur |
| Super-administrateur (Directeur) | `SUPER_ADMIN` | Administrateur |

### 2.2 Diagramme de cas d'utilisation

```mermaid
flowchart LR
    V(["Visiteur"])
    MB(["Membre"])
    CH(["Chercheur"])
    AD(["Administrateur"])
    SA(["Super-admin / Directeur"])

    MB -. hérite .-> V
    CH -. hérite .-> MB
    AD -. hérite .-> CH
    SA -. hérite .-> AD

    subgraph P1["Partie 1 — Site et back-office"]
        U1["Consulter chercheurs, axes, publications, événements, page du directeur"]
        U1b["Exporter les publications filtrées (BibTeX, CSV)"]
        U2["Envoyer un message de contact"]
        U3["Se connecter, réinitialiser ou changer son mot de passe, activer la double authentification"]
        U4["Modifier son profil"]
        U5["Saisir ses publications et encadrements (brouillon puis soumission)"]
        U6["Valider / rejeter une publication"]
        U7["Gérer membres (dont CIN), axes, établissements, événements, messages"]
        U8["Gérer tous les comptes et rôles, paramètres du site"]
        U8b["Inviter et gérer les comptes chercheurs et membres"]
        U9["Consulter le journal d'audit"]
    end

    subgraph P2["Partie 2 — Rapport d'activité"]
        R1["Mes fiches d'activité : saisir brevets, obtentions, habilitations, projets (F10–F12, F17) d'une campagne en SAISIE_OUVERTE, brouillon puis soumission"]
        R2["Télécharger sa fiche d'activité individuelle"]
        R3["Valider / rejeter les fiches, saisir F16 conventions"]
        R4["Consulter synthèse, contrôles, aperçu, versions sans CIN"]
        R5["Gérer campagnes, F1, F2, F18, tables de correspondance, gabarits"]
        R6["Clôturer / rouvrir une campagne (verrouillage)"]
        R7["Générer le rapport DOCX/PDF/XLSX, avec ou sans CIN"]
    end

    subgraph P3["Partie 3 — Recherche documentaire"]
        D1["Rechercher (lexical, sémantique, hybride) et voir « Pourquoi ce résultat ? »"]
        D1b["Converser avec l'assistant (réponses citées, questions de suite)"]
        D1c["Générer un résumé depuis le document"]
        D2["Consulter documents publics, thématiques"]
        D3["Consulter documents internes"]
        D4["Téléverser des PDF, vérifier et corriger les métadonnées"]
        D5["Publier / retirer un document"]
    end

    V --- U1 & U1b & U2 & U3 & D1 & D1b & D2
    MB --- D3
    CH --- U4 & U5 & R1 & R2 & D4 & D1c
    AD --- U6 & U7 & U8b & R3 & R4 & D5
    SA --- U8 & U9 & R5 & R6 & R7
```

### 2.3 Diagrammes de classes

Notation : `+` champ, `[0..1]` champ facultatif ; les énumérations correspondent aux `TextChoices` Django.

#### 2.3.1 `accounts` et `core`

```mermaid
classDiagram
    class User {
        <<AbstractUser>>
        +EmailField email unique
        +CharField role
        +OneToOne membre [0..1]
        +is_admin() bool
        +is_super_admin() bool
    }
    class Role {
        <<enumeration>>
        SUPER_ADMIN
        ADMIN
        CHERCHEUR
        MEMBRE
    }
    class AuditLog {
        +FK user [0..1]
        +CharField action
        +CharField entity
        +CharField entity_id
        +CharField label
        +JSONField diff
        +DateTimeField created_at
    }
    class SiteSettings {
        <<singleton pk=1>>
        +nom_labo
        +nom_complet
        +logo
        +couleur_primaire
        +seo_titre / seo_description / seo_mots_cles
        +adresse / telephone / email_contact
        +site_web / facebook_url / linkedin_url
        +load() SiteSettings
    }
    class Membre
    User --> Role
    User "0..1" --> "0..1" Membre : membre (compte)
    AuditLog "*" --> "0..1" User : user
```

#### 2.3.2 `lab`

```mermaid
classDiagram
    class Etablissement {
        +nom unique
        +universite
        +ville
    }
    class AxeRecherche {
        +intitule unique
        +slug unique
        +description
        +description_pour_classement
        +actif
        +ordre
    }
    class Membre {
        +nom
        +prenom
        +slug unique
        +categorie
        +grade
        +statut
        +est_directeur
        +email / telephone / bureau / photo
        +orcid / scholar / researchgate / linkedin
        +date_entree / date_sortie
        -cin_chiffre Fernet
        -cin_hash HMAC-SHA256 unique
        +set_cin(cin)
        +cin() str
    }
    class Encadrement {
        +type
        +sujet
        +titre
        +annee_premiere_inscription
        +promotion
        +statut
        +date_soutenance
        +mention
    }
    class Categorie {
        <<enumeration>>
        ENSEIGNANT_CHERCHEUR
        CADRE_ASSIMILE
        DOCTORANT
        MASTERIEN
    }
    class Grade {
        <<enumeration>>
        PES
        MC
        MT
        MA
        TECHNOLOGUE
        ASSISTANT_TECHNOLOGUE
        ASSISTANT
        AUTRE
    }
    class StatutMembre {
        <<enumeration>>
        ACTIF
        RETRAITE
        PARTI
    }
    class TypeEncadrement {
        <<enumeration>>
        THESE
        MASTERE
    }
    class StatutEncadrement {
        <<enumeration>>
        EN_COURS
        SOUTENU
        ABANDON
    }
    Membre "*" --> "0..1" Etablissement : etablissement
    Membre "*" -- "*" AxeRecherche : axes
    AxeRecherche "*" -- "*" Membre : responsables
    Encadrement "*" --> "1" Membre : etudiant
    Encadrement "*" -- "1..*" Membre : encadrants
    Membre --> Categorie
    Membre --> Grade
    Membre --> StatutMembre
    Encadrement --> TypeEncadrement
    Encadrement --> StatutEncadrement
```

#### 2.3.3 `publications`

```mermaid
classDiagram
    class Publication {
        +type
        +titre
        +annee
        +resume
        +doi unique [0..1]
        +url
        +volume / numero / pages / lieu
        +editeur / titre_ouvrage / isbn
        +numero_rapport / institution
        +classement / source_classement
        +indexation
        +est_impactee
        +citations
        +featured
        +statut
        +motif_rejet
        +valide_le
    }
    class PublicationAuteur {
        +ordre
        +nom_externe
        CHECK membre XOR nom_externe
    }
    class Venue {
        +type
        +nom
        +acronyme
        +issn
        +facteur_impact
        +quartile
        +snip
        +classement_core
    }
    class MotCle {
        +libelle unique
    }
    class WorkflowStatut {
        <<enumeration>>
        BROUILLON
        SOUMIS
        VALIDE
        VERROUILLE
    }
    class TypePublication {
        <<enumeration>>
        JOURNAL
        CONF_INT
        CONF_NAT
        CHAPITRE
        OUVRAGE
        RAPPORT
    }
    class Indexation {
        <<enumeration>>
        WOS_JCR
        SCOPUS
        AUTRE
        AUCUNE
    }
    class Membre
    class AxeRecherche
    class User
    Publication "*" --> "0..1" Venue : venue (PROTECT)
    Publication "1" *-- "*" PublicationAuteur : auteurs (ordonnés)
    PublicationAuteur "*" --> "0..1" Membre : membre (PROTECT)
    Publication "*" -- "*" MotCle : mots_cles
    Publication "*" -- "*" AxeRecherche : axes
    Publication "*" --> "0..1" User : cree_par / valide_par
    Publication --> WorkflowStatut
    Publication --> TypePublication
    Publication --> Indexation
```

#### 2.3.4 `reports` (Partie 2)

Correspondance formulaires → modèles : F1 `StructureIdentite` ; F2 `ResumeActivites` ; F3–F6 `lab.Membre` / `lab.Encadrement` ; F7–F9 `publications.Publication` ; F10 `Brevet` ; F11 `ObtentionVegetale` ; F12 `Habilitation` ; F13–F14 `lab.Encadrement` (soutenances) ; F15 `events.Evenement` ; F16 `Convention` ; F17 `Projet` ; F18 `LigneBudget`.

```mermaid
classDiagram
    class Campagne {
        +annee unique
        +statut
        +date_debut_saisie
        +date_echeance
        +date_arrete_budget
        +doctorants_soutenus_dans_effectif
        +ii3_inclut_articles_non_impactes
        +iii3_inclut_projets
        +soumis_bloquant
    }
    class StatutCampagne {
        <<enumeration>>
        PREPARATION
        SAISIE_OUVERTE
        REVUE
        CLOTUREE
    }
    class StructureIdentite {
        <<singleton F1>>
        +universite / etablissement / denomination
        +code LRnnESnn
        +fonction_administrative
        +telephone / fax / email / site_web
    }
    class ResumeActivites {
        <<F2>>
        +historique
        +thematiques
        +bilan
    }
    class LigneBudget {
        <<F18>>
        +rubrique
        +credits_disponibles
        +credits_engages
        +reliquat()
    }
    class Fiche {
        <<abstract>>
        +annee
        +statut WorkflowStatut
        +motif_rejet
        +cree_par / valide_par
        +valide_le
    }
    class Brevet {
        <<F10>>
        +type
        +reference unique
        +intitule
        +inventeurs_externes
        +etat
    }
    class ObtentionVegetale {
        <<F11>>
        +titre
        +reference
        +obtenteurs
    }
    class Habilitation {
        <<F12>>
        +titre
        +nature
    }
    class Convention {
        <<F16>>
        +reference
        +type
        +partenaire / pays / secteur
        +objet
        +date_debut / date_fin
        +fichier prive
    }
    class Projet {
        <<F17>>
        +intitule
        +coordinateur_externe
        +type
        +financeur
        +date_debut / date_fin
    }
    class TableCorrespondance {
        +table
        +cle
        +valeur
    }
    class GabaritRapport {
        +version unique
        +structure JSON
        +actif
    }
    class RapportGenere {
        +version
        +nature
        +avec_cin
        +fichiers JSON
        +snapshot
        +remplace
        +genere_le
    }
    class TelechargementRapport {
        +format
        +telecharge_le
    }
    class Membre
    class AxeRecherche
    Campagne --> StatutCampagne
    Campagne "1" *-- "0..1" ResumeActivites : resume
    Campagne "1" *-- "*" LigneBudget : budget (10 rubriques)
    Campagne "1" --> "*" RapportGenere : rapports (PROTECT)
    RapportGenere "*" --> "1" GabaritRapport : gabarit (PROTECT)
    RapportGenere "1" *-- "*" TelechargementRapport : telechargements
    StructureIdentite "*" --> "0..1" Membre : chef
    Fiche <|-- Brevet
    Fiche <|-- ObtentionVegetale
    Fiche <|-- Habilitation
    Fiche <|-- Convention
    Fiche <|-- Projet
    Brevet "*" -- "*" Membre : inventeurs
    Habilitation "*" --> "1" Membre : titulaire / encadreur
    Convention "*" --> "0..1" Membre : responsable
    Projet "*" --> "0..1" Membre : coordinateur
    Projet "*" -- "*" Membre : membres
    Projet "*" --> "0..1" AxeRecherche : axe
```

#### 2.3.5 `documents` (Partie 3)

```mermaid
classDiagram
    class Document {
        +type
        +titre
        +langue
        +annee
        +doi
        +visibilite
        +visibilite_apres_embargo
        +date_fin_embargo
        +statut
        +message_erreur
        +resume_auteur_fr / resume_auteur_en
        +resume_auto
        +origine_resume
        +nb_pages
        +attestation_droits / attestation_le
        +version_pipeline
        +confiance JSON
        -texte / bibliographie / pages
        -auteurs_texte / mots_cles_texte
        -embedding vector SQL brut
        +publie_le
        +refresh_search_fields()
    }
    class DocumentFichier {
        +version
        +chemin PRIVATE_ROOT
        +nom_original
        +format
        +taille_octets
        +sha256
        +est_courant
    }
    class DocumentAuteur {
        +ordre
        +nom_externe
        +role
    }
    class DocumentMotCle {
        +origine
        +score
    }
    class DocumentAxe {
        +score
        +valide
    }
    class Passage {
        +ordre
        +section
        +page_debut / page_fin
        +langue
        +texte
        -embedding vector SQL brut
    }
    class TraitementJob {
        +etape
        +statut
        +tentative
        +message
        +pas_avant
        +debut / fin
        +version_pipeline
    }
    class RequeteLog {
        +date_heure
        +texte
        +mode
        +nb_resultats
        +duree_ms
        +clic
    }
    class Visibilite {
        <<enumeration>>
        PUBLIC
        PUBLIC_RESUME
        INTERNE
        PRIVE
    }
    class StatutDocument {
        <<enumeration>>
        TELEVERSE
        EN_TRAITEMENT
        A_VERIFIER
        PUBLIE
        ECHEC
        RETIRE
    }
    class Etape {
        <<enumeration>>
        EXTRACTION
        METADONNEES
        PASSAGES
        VECTEURS
    }
    class Publication
    class Encadrement
    class Membre
    class MotCle
    class AxeRecherche
    Document --> Visibilite
    Document --> StatutDocument
    Document "0..1" --> "0..1" Publication : publication (OneToOne)
    Document "*" --> "0..1" Encadrement : encadrement
    Document "1" *-- "*" DocumentFichier : fichiers (versions)
    Document "1" *-- "*" DocumentAuteur : auteurs
    DocumentAuteur "*" --> "0..1" Membre : membre
    Document "1" *-- "*" DocumentMotCle : mots_cles
    DocumentMotCle "*" --> "1" MotCle : mot_cle
    Document "1" *-- "*" DocumentAxe : axes
    DocumentAxe "*" --> "1" AxeRecherche : axe
    Document "1" *-- "*" Passage : passages
    Document "1" *-- "*" TraitementJob : jobs
    TraitementJob --> Etape
```

#### 2.3.6 `events` et `contact`

```mermaid
classDiagram
    class Evenement {
        +titre
        +slug unique
        +type
        +date_debut
        +date_fin
        +lieu
        +description HTML
        +programme HTML
        +programme_pdf
        +image
        +organise_par_labo F15
        +organisateurs F15
        +statut() derive
    }
    class TypeEvenement {
        <<enumeration>>
        CONFERENCE
        JOURNEE
        SEMINAIRE
        ATELIER
    }
    class Photo {
        +image
        +legende
        +ordre
    }
    class Intervenant {
        +nom
        +affiliation
        +titre_intervention
    }
    class ContactMessage {
        +nom
        +email
        +sujet
        +message
        +lu
        +recu_le
    }
    Evenement --> TypeEvenement
    Evenement "1" *-- "*" Photo : photos
    Evenement "1" *-- "*" Intervenant : intervenants
```

`Evenement.statut` n'est pas stocké : il est calculé (`A_VENIR`, `EN_COURS`, `TERMINE`) à partir de `date_debut` / `date_fin`.

### 2.4 Diagrammes de séquence

#### 2.4.1 Connexion (session + CSRF)

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant W as web (/connexion)
    participant C as Caddy
    participant A as api (Django)
    participant DB as db

    U->>W: saisit e-mail et mot de passe
    W->>C: GET /api/auth/csrf/ (si cookie csrftoken absent)
    C->>A: GET /api/auth/csrf/
    A-->>W: 204 + Set-Cookie csrftoken
    W->>C: POST /api/auth/login/ + en-tête X-CSRFToken
    C->>A: POST /api/auth/login/
    A->>A: CsrfViewMiddleware vérifie le jeton
    A->>A: ScopedRateThrottle scope login (10/min)
    A->>DB: authenticate(email, mot de passe haché)
    alt identifiants invalides
        A-->>W: 400 Identifiants invalides
    else succès
        A->>DB: login() crée la session
        A->>DB: audit(user, login)
        A-->>W: 200 MeSerializer + Set-Cookie sessionid (HttpOnly, SameSite=Lax, 8 h)
        W->>U: redirection vers /espace
        U->>W: /espace
        W->>A: GET /api/auth/me/ (cookie de session)
        A-->>W: profil + rôle (menu filtré par rôle)
    end
```

#### 2.4.2 Téléversement d'un document → pipeline → vérification → publication

```mermaid
sequenceDiagram
    actor CH as Chercheur
    actor AD as Admin
    participant A as api
    participant DB as db
    participant FS as volume private
    participant K as worker (process_jobs)
    participant MP as mail

    CH->>A: POST /api/documents/ (multipart, 1 à 20 PDF)
    A->>A: CanUpload (CHERCHEUR, ADMIN, SUPER_ADMIN)
    A->>A: taille max 100 Mo, en-tête %PDF-, SHA-256 (doublon signalé)
    A->>FS: documents/id/v1-sha.pdf
    A->>DB: Document(TELEVERSE) + DocumentFichier + audit upload
    A->>DB: TraitementJob(EXTRACTION, EN_ATTENTE)
    A-->>CH: 201 documents + avertissements + erreurs

    loop toutes les 2 s
        K->>DB: SELECT job FOR UPDATE SKIP LOCKED
        K->>DB: Document.statut = EN_TRAITEMENT
        Note over K: EXTRACTION - texte par page (PyMuPDF), bibliographie, langue (lingua)
        Note over K: METADONNEES - titre, DOI, année, résumés, auteurs rapprochés des Membres, mots-clés, confiance
        Note over K: PASSAGES - découpage en passages avec chevauchement
        Note over K: VECTEURS - embeddings locaux e5, résumé extractif, mots-clés et axes suggérés
        alt étape réussie
            K->>DB: job TERMINE + job de l'étape suivante
        else erreur technique (moins de 3 tentatives)
            K->>DB: pas_avant = maintenant + 10 s x tentative
        else erreur d'extraction ou 3e échec
            K->>DB: job ECHEC + Document ECHEC + message_erreur
            K->>MP: e-mail d'échec au déposant
        end
    end
    K->>DB: Document A_VERIFIER + version_pipeline
    K->>MP: e-mail Document prêt à vérifier

    CH->>A: GET /api/documents/id/edition/
    CH->>A: PATCH /api/documents/id/ (corrections, visibilité, embargo)
    opt titre ou résumé modifié
        A->>DB: refresh_document_vector - nouveau vecteur titre + résumé
    end
    A->>DB: audit update ou visibility
    AD->>A: POST /api/documents/id/publish/
    A->>A: admin requis, titre non vide, statut A_VERIFIER, RETIRE ou PUBLIE
    A->>DB: statut PUBLIE + publie_le + audit publish
    A-->>AD: 200 document publié (visible dans la recherche)
```

#### 2.4.3 Recherche hybride (BM25 + vecteurs + RRF) avec filtre de visibilité

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant W as web (/recherche)
    participant A as api (SearchView)
    participant S as search.py
    participant DB as db (pg_search + pgvector)

    U->>W: requête q, sélecteur de mode (hybride par défaut)
    W->>A: GET /api/search/?q=...&mode=hybrid
    A->>S: search(user, q, params)
    S->>S: parse_query - clauses, filtres, termes exclus
    S->>S: search_scope(user) - niveaux autorisés + ids des documents de l'utilisateur
    S->>DB: BM25 - id @@@ paradedb.boolean(...) WHERE statut PUBLIE AND visibilite autorisée
    DB-->>S: ids, pdb.score, pdb.snippet(titre)
    opt aucun résultat
        S->>DB: repli OR relâché puis repli flou (fautes de frappe)
    end
    S->>S: embed(q, kind query) - modèle e5 local
    S->>DB: similarité cosinus pgvector sur passages et documents du même périmètre
    DB-->>S: meilleur passage par document, sim >= 0.82
    S->>S: retire les documents touchés par une clause NOT
    S->>S: RRF k=60 - score = 1/(k+rang lexical) + 1/(k+rang sémantique)
    S->>DB: filtres ORM axe / membre, facettes, extraits
    S->>DB: RequeteLog(texte, mode, nb, durée) sans utilisateur ni IP
    S-->>A: résultats + pourquoi (rangs, parts lexicale et sémantique)
    A-->>W: JSON
    W-->>U: liste classée, extraits surlignés, panneau Pourquoi ce résultat
```

Les extraits de passage ne sont jamais affichés pour un document `PUBLIC_RESUME` (§23.1).

En mode hybride, quand des documents correspondent aux mots, un document trouvé **seulement** par le sens et dont la similarité reste sous `SEARCH_HYBRID_EXTRA_MIN_SIM` (0,84) est conservé mais classé après les correspondances par mots, avec `apparente = true` ; la page l'affiche sous « Résultats apparentés ». Les métriques de l'évaluation sont inchangées (nDCG@10 hybride 0,929).

L'assistant de questions (`POST /api/search/ask/`) reçoit l'historique de la conversation (`historique`, 10 échanges au plus). Il cherche les passages avec la question seule **et** avec la question précédente, garde les plus proches, puis donne au modèle les 3 dernières questions (sans les anciennes réponses, que le modèle 1,5B recopiait) avant les sources de la question en cours.

La page `/recherche` propose un sélecteur de mode (`hybrid` par défaut, `lexical`, `semantic`). Chaque résultat porte un objet « Pourquoi ce résultat ? » (`PourquoiSerializer`, `documents/serializers.py`) : `termes` (mots de la requête trouvés), `rang_lexical`, `rang_semantique`, `similarite` (cosinus 0–1), `part_lexicale` et `part_semantique` (part du score fusionné).

Côté serveur, `gunicorn.conf.py` charge le modèle d'embeddings au démarrage de chaque worker (`post_worker_init`), pour que la première recherche ne paie pas le chargement ; l'API tourne avec `gunicorn -w 2 --threads 4`.

#### 2.4.4 Campagne du rapport annuel : saisie → validation → verrouillage → génération → téléchargement signé

```mermaid
sequenceDiagram
    actor CH as Chercheur
    actor AD as Admin
    actor SA as Super-admin (Directeur)
    participant A as api (reports)
    participant DB as db
    participant G as gotenberg
    participant FS as volume private

    SA->>A: POST /api/report/campagnes/ (annee)
    A->>DB: Campagne PREPARATION + F2 reporté + 10 lignes F18
    SA->>A: PATCH campagnes/annee/statut/ SAISIE_OUVERTE
    CH->>A: GET /api/report/campagnes/ (page /espace/mes-fiches, IsStaffRole)
    A-->>CH: campagnes, filtrées côté page sur SAISIE_OUVERTE
    CH->>A: POST /api/report/fiches/projets/ (BROUILLON)
    CH->>A: POST fiches/projets/id/soumettre/
    A->>DB: statut SOUMIS + audit
    alt rejet
        AD->>A: POST fiches/projets/id/rejeter/ (motif)
        A->>DB: statut BROUILLON + motif_rejet
    else validation
        AD->>A: POST fiches/projets/id/valider/
        A->>DB: statut VALIDE + valide_par + valide_le
    end
    SA->>A: PATCH statut REVUE puis CLOTUREE
    A->>A: rules.checks(campagne) - refus 400 si contrôle BLOQUANT
    A->>DB: transaction - VALIDE vers VERROUILLE (Publication + 5 modèles de fiches)
    A->>DB: audit statut
    SA->>A: POST /api/report/annee/generate/ final=true, avec_cin
    A->>A: IsSuperAdmin, campagne CLOTUREE, aucun contrôle bloquant
    A->>A: preview_data puis build_docx (python-docx) et XLSX par tableau
    A->>G: POST /forms/libreoffice/convert (DOCX)
    G-->>A: PDF
    A->>FS: DOCX, PDF, ZIP (chiffrés Fernet si avec_cin)
    A->>DB: RapportGenere(version n, FINALE, snapshot) + anciennes finales remplace=true + audit generate
    SA->>A: GET /api/report/files/id/download/?format=docx
    A->>A: IsAdminRole + version avec CIN réservée au super-admin
    A->>DB: TelechargementRapport + audit download
    A-->>SA: url /api/files/token/ (signé, uid du demandeur, expire_dans 600)
    SA->>A: GET /api/files/token/
    A->>A: signature valide, moins de 10 min, uid = utilisateur courant
    A->>FS: lecture + déchiffrement si nécessaire
    A-->>SA: fichier en pièce jointe
```

Transitions de campagne autorisées (`TRANSITIONS`) : `PREPARATION → SAISIE_OUVERTE` ; `SAISIE_OUVERTE → REVUE | PREPARATION` ; `REVUE → CLOTUREE | SAISIE_OUVERTE` ; `CLOTUREE → REVUE` (réouverture auditée, qui déverrouille `VERROUILLE → VALIDE`). Côté chercheur, la page `/espace/mes-fiches` (« Mes fiches d'activité », rôle `CHERCHEUR`) liste les campagnes en `SAISIE_OUVERTE` et propose un onglet par type de fiche (brevets, obtentions, habilitations, projets ; configuration `components/espace/rapport/kinds.ts`, composant `FicheTab`) ; les conventions (F16) restent réservées aux admins. Une fiche soumise par un admin passe directement à `VALIDE`. Une fiche `VERROUILLE` n'est plus modifiable ni supprimable.

---

## 3. Dictionnaire de données

Légende : **[S]** = champ sensible. « FK » = clé étrangère, « M2M » = relation plusieurs-à-plusieurs. Tous les modèles ont une clé primaire `id` auto-incrémentée (non répétée ci-dessous). Les longueurs sont celles des `max_length`.

### 3.1 `accounts`

**User** (`accounts_user`, hérite de `AbstractUser`, le champ `username` est supprimé, `USERNAME_FIELD = email`)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| email | EmailField | unique, obligatoire | Identifiant de connexion |
| password | CharField(128) | hérité, haché (hasher Django) **[S]** | Jamais exposé |
| role | CharField(20) | choix `SUPER_ADMIN`, `ADMIN`, `CHERCHEUR`, `MEMBRE` ; défaut `MEMBRE` | Rôle applicatif |
| membre | OneToOne → `lab.Membre` | null, `SET_NULL`, related `compte` | Fiche chercheur liée au compte |
| totp_secret_chiffre | TextField | chiffré Fernet **[S]**, non éditable | Secret de la double authentification |
| totp_active | BooleanField | défaut `False` | Double authentification activée |
| totp_dernier_pas | BigIntegerField | null | Dernier pas de 30 s accepté (un code ne sert qu'une fois) |
| totp_codes_secours | JSONField | liste de SHA-256 **[S]**, non éditable | Codes de secours restants, chacun utilisable une fois |
| first_name, last_name, is_active, is_staff, is_superuser, last_login, date_joined | hérités de `AbstractUser` | — | Champs standards Django |

### 3.2 `core`

**AuditLog** (`core_auditlog`) — append-only (trigger SQL, §4.5)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| user | FK → User | null, `SET_NULL` | Auteur de l'action (vide si anonyme ou compte supprimé) |
| action | CharField(40) | indexé | `create`, `update`, `delete`, `login`, `download`, `publish`, `generate`… |
| entity | CharField(80) | indexé | Label du modèle, ex. `lab.Membre` |
| entity_id | CharField(64) | blank | Clé de l'objet |
| label | CharField(255) | blank | `str(obj)` au moment de l'action |
| diff | JSONField | null | Différence champ par champ ; clés `cin`, `cin_chiffre`, `cin_hash`, `password` masquées `***` |
| created_at | DateTimeField | `auto_now_add`, indexé | Horodatage |

**SiteSettings** (`core_sitesettings`) — singleton (`pk = 1`)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| nom_labo | CharField(60) | défaut `LIMTIC` | Nom court |
| nom_complet | CharField(255) | défaut fourni | Nom complet du laboratoire |
| logo | ImageField | `upload_to=site/`, blank | Logo public |
| couleur_primaire | CharField(7) | blank | `#RRGGBB` optionnel |
| seo_titre | CharField(120) | blank | Balise titre |
| seo_description | CharField(300) | blank | Méta-description |
| seo_mots_cles | CharField(300) | blank | Méta-mots-clés |
| adresse | TextField | blank, défaut ISI Ariana | Adresse postale |
| telephone | CharField(40) | blank | |
| email_contact | EmailField | blank | |
| site_web, facebook_url, linkedin_url | URLField | blank | Liens |
| modifie_le | DateTimeField | `auto_now` | Dernière modification |

### 3.3 `lab`

**Etablissement**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| nom | CharField(255) | unique | Établissement de rattachement |
| universite | CharField(255) | obligatoire | Université de tutelle |
| ville | CharField(120) | blank | |

**AxeRecherche**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| intitule | CharField(255) | unique | Nom de l'axe |
| slug | SlugField(255) | unique, généré depuis `intitule` | URL publique |
| description | TextField | blank | Texte public |
| description_pour_classement | TextField | blank | Texte utilisé pour suggérer l'axe d'un document (§28) |
| responsables | M2M → Membre | blank, related `axes_responsable` | Responsables de l'axe |
| actif | BooleanField | défaut `True` | |
| ordre | PositiveIntegerField | défaut 0 | Ordre d'affichage |

**Membre**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| nom, prenom | CharField(120) | obligatoires | |
| slug | SlugField(255) | unique, généré `prenom-nom` (+ suffixe) | URL publique |
| categorie | CharField(30) | `ENSEIGNANT_CHERCHEUR`, `CADRE_ASSIMILE`, `DOCTORANT`, `MASTERIEN` | Catégorie (F3–F6) |
| grade | CharField(30) | blank ; `PES`, `MC`, `MT`, `MA`, `TECHNOLOGUE`, `ASSISTANT_TECHNOLOGUE`, `ASSISTANT`, `AUTRE` | Grade |
| specialite | CharField(255) | blank | |
| statut | CharField(20) | `ACTIF` (défaut), `RETRAITE`, `PARTI` | |
| est_directeur | BooleanField | défaut `False` | Page du directeur, chef par défaut dans F1 |
| photo | ImageField | `upload_to=membres/`, blank, ≤ 5 Mo (serializer) | Image publique |
| email | EmailField | blank | |
| telephone | CharField(30) | blank | |
| bureau | CharField(60) | blank | |
| biographie | TextField | blank | |
| mot_du_directeur | TextField | blank | HTML, page du directeur |
| orcid | CharField(40) | blank | |
| google_scholar_url, researchgate_url, linkedin_url | URLField | blank | Profils externes |
| axes | M2M → AxeRecherche | blank, related `membres` | |
| etablissement | FK → Etablissement | null, `SET_NULL` | |
| date_entree, date_sortie | DateField | null ; sortie ≥ entrée (serializer) | Période d'activité |
| cin_chiffre | TextField | blank, non éditable **[S]** | CIN chiffré Fernet (AES-128-CBC + HMAC) avec `CIN_ENCRYPTION_KEY` |
| cin_hash | CharField(64) | null, **unique**, non éditable **[S]** | HMAC-SHA256 du CIN : unicité sans déchiffrer |
| cree_le / modifie_le | DateTimeField | `auto_now_add` / `auto_now` | |

Règle CIN : 8 chiffres exactement (`cin_validator`), écrit uniquement via `Membre.set_cin()`. Jamais présent dans un serializer public ; le serializer admin (`MembreAdminSerializer`) l'accepte en écriture seule et ne renvoie que `cin_masque` (`****1234`).

**Encadrement**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| etudiant | FK → Membre | `CASCADE`, related `inscriptions` | Doctorant ou mastérien |
| type | CharField(10) | `THESE`, `MASTERE` | |
| sujet | CharField(500) | obligatoire | Sujet d'inscription |
| titre | CharField(500) | blank | Titre final soutenu (F13/F14) |
| encadrants | M2M → Membre | related `encadrements` | Directeurs / encadrants |
| annee_premiere_inscription | PositiveIntegerField | obligatoire | |
| promotion | CharField(20) | blank | Ex. `2025-2026` (mastère) |
| statut | CharField(10) | `EN_COURS` (défaut), `SOUTENU`, `ABANDON` | |
| date_soutenance | DateField | null | |
| mention | CharField(60) | blank | |

### 3.4 `publications`

**Venue**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| type | CharField(12) | `JOURNAL`, `CONFERENCE` ; unique avec `nom` | |
| nom | CharField(500) | unique avec `type` | |
| acronyme | CharField(40) | blank | |
| issn | CharField(20) | blank | |
| facteur_impact | Decimal(7,3) | null | |
| quartile | CharField(2) | blank | Q1–Q4 (Scimago) |
| snip | Decimal(7,3) | null | |
| classement_core | CharField(3) | blank | A*, A, B, C |

**MotCle** : `libelle` CharField(120), unique.

**Publication**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| type | CharField(10) | `JOURNAL`, `CONF_INT`, `CONF_NAT`, `CHAPITRE`, `OUVRAGE`, `RAPPORT` | |
| titre | CharField(700) | obligatoire | |
| annee | PositiveIntegerField | indexé | Année de publication (rattachement à la campagne) |
| resume | TextField | blank | |
| doi | CharField(255) | unique, null | |
| url | URLField | blank | |
| venue | FK → Venue | null, `PROTECT` | Journal ou conférence |
| volume, numero, pages | CharField(30) | blank | Selon le type (§3.7.1) |
| lieu, editeur, institution | CharField(255) | blank | |
| titre_ouvrage | CharField(500) | blank | Chapitre |
| isbn | CharField(20) | blank | |
| numero_rapport | CharField(60) | blank | Rapport technique |
| classement | CharField(4) | blank | Q1–Q4, A*, A, B, C |
| source_classement | CharField(40) | blank | |
| indexation | CharField(10) | blank ; `WOS_JCR`, `SCOPUS`, `AUTRE`, `AUCUNE` | |
| est_impactee | BooleanField | défaut `False` | Publication impactée (F7) |
| citations | PositiveIntegerField | null | |
| featured | BooleanField | défaut `False` | Mise en avant |
| axes | M2M → AxeRecherche | blank | |
| mots_cles | M2M → MotCle | blank | |
| statut | CharField(12) | `WorkflowStatut`, défaut `BROUILLON` | Modération / verrouillage |
| motif_rejet | TextField | blank | |
| cree_par, valide_par | FK → User | null, `SET_NULL` | |
| valide_le | DateTimeField | null | |
| cree_le / modifie_le | DateTimeField | auto | |

Index composite `(statut, annee)`.

**PublicationAuteur**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| publication | FK → Publication | `CASCADE`, related `auteurs` ; unique avec `ordre` | |
| ordre | PositiveSmallIntegerField | unique par publication | Rang d'auteur |
| membre | FK → Membre | null, `PROTECT` | Auteur interne |
| nom_externe | CharField(255) | blank | Auteur externe |

Contrainte CHECK `auteur_interne_xor_externe` : exactement un des deux champs `membre` / `nom_externe` est renseigné.

### 3.5 `reports` (Partie 2)

**Campagne**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| annee | PositiveIntegerField | unique | Année N du rapport |
| statut | CharField(16) | `PREPARATION` (défaut), `SAISIE_OUVERTE`, `REVUE`, `CLOTUREE` | |
| date_debut_saisie, date_echeance | DateField | null | |
| date_arrete_budget | DateField | null ; 31/10/N par défaut à la création | Date d'arrêté du budget F18 |
| doctorants_soutenus_dans_effectif | BooleanField | défaut `True` | Règle §15.6 paramétrable |
| ii3_inclut_articles_non_impactes | BooleanField | défaut `False` | Règle §15.6 |
| iii3_inclut_projets | BooleanField | défaut `True` | Règle §15.6 |
| soumis_bloquant | BooleanField | défaut `True` | Fiches SOUMIS bloquantes à la clôture |
| cree_le | DateTimeField | auto | |

**StructureIdentite** (F1, singleton `pk = 1`)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| universite, etablissement, denomination | CharField(255) | défauts fournis | Page de garde |
| code | CharField(20) | blank, format `LRnnESnn` (serializer) | Code de la structure |
| chef | FK → Membre | null, `SET_NULL` | Chef de structure |
| fonction_administrative | CharField(255) | blank | |
| telephone, fax | CharField(30) | blank | |
| email | EmailField | blank | |
| site_web | URLField | blank | |

**ResumeActivites** (F2) : `campagne` OneToOne → Campagne (`CASCADE`) ; `historique` TextField(500) ; `thematiques` TextField ; `bilan` TextField(500). Reporté de la campagne précédente à la création.

**LigneBudget** (F18)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| campagne | FK → Campagne | `CASCADE` ; unique avec `rubrique` | |
| rubrique | CharField(20) | 10 valeurs : `EQUIPEMENTS`, `SOUS_TRAITANCE`, `CONSOMMABLES`, `MISSIONS`, `STAGES`, `DEPLACEMENT`, `MANIFESTATIONS`, `VACATIONS`, `DOCUMENTATION`, `MAINTENANCE` | |
| credits_disponibles | Decimal(12,3) | défaut 0 | |
| credits_engages | Decimal(12,3) | défaut 0 | |
| reliquat | propriété calculée | — | disponibles − engagés |

**Fiche** (abstraite, champs communs §14.1 hérités par les 5 modèles suivants)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| annee | PositiveIntegerField | indexé | Campagne de rattachement |
| statut | CharField(12) | `WorkflowStatut`, défaut `BROUILLON` | |
| motif_rejet | TextField | blank | |
| cree_par, valide_par | FK → User | null, `SET_NULL` | |
| valide_le | DateTimeField | null | |
| cree_le / modifie_le | DateTimeField | auto | |

**Brevet** (F10, hérite de Fiche)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| type | CharField(10) | `INNORPI`, `PCT`, `AUTRE` | |
| reference | CharField(60) | unique | |
| intitule | CharField(500) | obligatoire | |
| inventeurs | M2M → Membre | related `brevets` | |
| inventeurs_externes | CharField(500) | blank | |
| etat | CharField(10) | blank ; `DEPOSE`, `DELIVRE` | |

**ObtentionVegetale** (F11, hérite de Fiche) : `titre` CharField(500) ; `reference` CharField(60) ; `obtenteurs` CharField(500) blank.

**Habilitation** (F12, hérite de Fiche) : `titre` CharField(500) ; `titulaire` FK → Membre (`PROTECT`) ; `encadreur` FK → Membre (`PROTECT`) ; `nature` CharField(15) `HABILITATION` | `AGREGATION_HU`.

**Convention** (F16, hérite de Fiche ; `annee` = année de signature ; API réservée aux admins)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| reference | CharField(255) | obligatoire | |
| type | CharField(20) | `SOCIO_ECONOMIQUE`, `COOP_INTERNATIONALE`, `AUTRE` | |
| partenaire | CharField(255) | blank | |
| pays | CharField(80) | blank | |
| secteur | CharField(120) | blank | |
| objet | TextField | blank | |
| date_debut, date_fin | DateField | null | |
| responsable | FK → Membre | null, `SET_NULL` | |
| fichier | CharField(255) | blank **[S]** | Chemin relatif sous `PRIVATE_ROOT`, accès admin |

**Projet** (F17, hérite de Fiche ; `annee` = année de début)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| intitule | CharField(500) | obligatoire | |
| coordinateur | FK → Membre | null, `SET_NULL` | |
| coordinateur_externe | CharField(255) | blank | |
| type | CharField(15) | `NATIONAL`, `INTERNATIONAL`, `CONTRAT` | |
| financeur | CharField(255) | blank | |
| date_debut, date_fin | DateField | null | |
| membres | M2M → Membre | blank | |
| axe | FK → AxeRecherche | null, `SET_NULL` | |

**TableCorrespondance** (§15.4) : `table` CharField(24) `GRADE_CORPS` | `INDEXATION_IMPACTEE` | `CONVENTION_RUBRIQUE` ; `cle` CharField(40) ; `valeur` CharField(40) ; unique `(table, cle)`.

**GabaritRapport** (§17.1) : `version` CharField(40) unique ; `structure` JSONField (sections, libellés, colonnes) ; `actif` BooleanField (défaut `True`) ; `cree_le`.

**RapportGenere**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| campagne | FK → Campagne | `PROTECT` | |
| version | PositiveIntegerField | incrémentée par campagne | |
| nature | CharField(10) | `PROVISOIRE`, `FINALE` | |
| avec_cin | BooleanField | défaut `False` | Version contenant les CIN (super-admin uniquement) |
| gabarit | FK → GabaritRapport | `PROTECT` | Gabarit utilisé |
| fichiers | JSONField | défaut `{}` | `{docx, pdf, zip: {path, nom, size, sha256}}` ; fichiers chiffrés si `avec_cin` **[S]** |
| snapshot | TextField | blank **[S]** | Copie immuable des données (versions finales), chiffrée Fernet si `avec_cin` |
| remplace | BooleanField | défaut `False` | Finale remplacée par une plus récente |
| genere_par | FK → User | null, `SET_NULL` | |
| genere_le | DateTimeField | auto | |

**TelechargementRapport** : `rapport` FK → RapportGenere (`CASCADE`) ; `utilisateur` FK → User (`SET_NULL`) ; `format` CharField(10) ; `telecharge_le` DateTimeField auto.

### 3.6 `documents` (Partie 3)

**Document**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| type | CharField(10) | `ARTICLE` (défaut), `CHAPITRE`, `THESE`, `MASTERE`, `RAPPORT` | |
| titre | CharField(700) | blank ; requis pour publier | |
| langue | CharField(5) | blank | ISO 639-1 (fr, en, ar), détectée |
| annee | PositiveIntegerField | null | |
| doi | CharField(255) | blank | |
| visibilite | CharField(15) | `PUBLIC`, `PUBLIC_RESUME`, `INTERNE`, `PRIVE` (défaut) | Niveau d'accès (§23) |
| visibilite_apres_embargo | CharField(15) | blank | Niveau appliqué automatiquement à la fin de l'embargo |
| date_fin_embargo | DateField | null | |
| statut | CharField(15) | `TELEVERSE` (défaut), `EN_TRAITEMENT`, `A_VERIFIER`, `PUBLIE`, `ECHEC`, `RETIRE` | |
| message_erreur | TextField | blank | Motif d'échec |
| resume_auteur_fr, resume_auteur_en | TextField | blank | Résumés extraits ou saisis |
| resume_auto | TextField | blank | Résumé extractif automatique |
| origine_resume | CharField(6) | `AUTEUR`, `AUTO`, `AUCUN` (défaut) | |
| nb_pages | PositiveIntegerField | null | |
| attestation_droits | BooleanField | défaut `False` | Attestation de droits de diffusion |
| attestation_le | DateTimeField | null | |
| version_pipeline | CharField(20) | blank | Version du pipeline ayant traité le document (`1.1`) |
| confiance | JSONField | défaut `{}` | Confiance par champ extrait : `vert` / `orange` / `rouge` |
| publication | OneToOne → Publication | null, `SET_NULL`, related `document` | |
| encadrement | FK → Encadrement | null, `SET_NULL` | Thèse ou mémoire |
| texte | TextField | non éditable **[S]** | Texte intégral, indexé, jamais sérialisé |
| bibliographie | TextField | non éditable **[S]** | Indexée (poids 0,2), jamais sérialisée |
| pages | JSONField | non éditable **[S]** | Texte par page, jamais sérialisé |
| auteurs_texte, mots_cles_texte | TextField | non éditables | Copies dénormalisées pour l'index BM25 |
| cree_par | FK → User | null, `SET_NULL` | Déposant |
| cree_le / modifie_le | DateTimeField | auto | |
| publie_le | DateTimeField | null | |
| embedding | `vector` (pgvector) | SQL brut (migration 0003), non mappé par l'ORM, sans dimension fixe | Vecteur titre + résumé |

Index : `(statut, visibilite)` ; index BM25 `documents_document_bm25` (migration 0002) sur `titre`, `mots_cles_texte`, résumés, `auteurs_texte`, `texte`, `bibliographie` (tokeniseur simple + ASCII folding), et `statut`, `visibilite`, `type`, `langue` en littéraux + `annee` pour filtrer dans l'index.

**DocumentFichier**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| document | FK → Document | `CASCADE`, related `fichiers` | |
| version | PositiveIntegerField | défaut 1 | |
| chemin | CharField(500) | relatif à `PRIVATE_ROOT` | |
| nom_original | CharField(255) | blank | |
| format | CharField(10) | défaut `pdf` | |
| taille_octets | PositiveBigIntegerField | ≤ 100 Mo (vue) | |
| sha256 | CharField(64) | indexé | Détection des doublons |
| est_courant | BooleanField | défaut `True` | Version courante |
| televerse_par | FK → User | null, `SET_NULL` | |
| televerse_le | DateTimeField | auto | |

**DocumentAuteur** : `document` FK (`CASCADE`) ; `ordre` PositiveSmallIntegerField (défaut 0) ; `membre` FK → Membre (null, `SET_NULL`) ; `nom_externe` CharField(255) ; `role` CharField(10) `AUTEUR` | `DIRECTEUR` | `ENCADRANT`.

**DocumentMotCle** : `document` FK (`CASCADE`) ; `mot_cle` FK → `publications.MotCle` (`CASCADE`) ; `origine` CharField(6) `AUTEUR` | `AUTO` | `MANUEL` ; `score` Float null ; unique `(document, mot_cle)`.

**DocumentAxe** : `document` FK (`CASCADE`) ; `axe` FK → AxeRecherche (`CASCADE`) ; `score` Float null ; `valide` BooleanField (défaut `False`, confirmé par un admin) ; unique `(document, axe)`.

**Passage**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| document | FK → Document | `CASCADE` | |
| ordre | PositiveIntegerField | | Position dans le document |
| section | CharField(255) | blank | |
| page_debut, page_fin | PositiveIntegerField | | Pages couvertes |
| langue | CharField(5) | blank | |
| texte | TextField | | Passage (~250 mots, chevauchement 45) |
| embedding | `vector` | SQL brut (migration 0003) | Vecteur du passage |

Index BM25 `documents_passage_bm25` sur `(id, texte, document_id)`.

**TraitementJob** (§25.8 — file de traitement et journal)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| document | FK → Document | `CASCADE`, related `jobs` | |
| etape | CharField(12) | `EXTRACTION` (défaut), `METADONNEES`, `PASSAGES`, `VECTEURS` | |
| statut | CharField(10) | `EN_ATTENTE` (défaut), `EN_COURS`, `TERMINE`, `ECHEC` | |
| tentative | PositiveSmallIntegerField | défaut 0, max 3 | |
| message | TextField | blank | Erreur |
| pas_avant | DateTimeField | défaut maintenant | Report en cas de nouvelle tentative |
| debut, fin | DateTimeField | null | |
| version_pipeline | CharField(20) | défaut `1.1` | |
| cree_le | DateTimeField | auto | |

Index `(statut, pas_avant)`.

**RequeteLog** (§27.4 — sans identité ni adresse IP)

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| date_heure | DateTimeField | auto, indexé | |
| texte | CharField(500) | | Requête |
| mode | CharField(10) | défaut `lexical` | `lexical`, `semantic`, `hybrid` |
| nb_resultats | PositiveIntegerField | | |
| duree_ms | PositiveIntegerField | | |
| clic | PositiveIntegerField | null | |

### 3.7 `events`

**Evenement**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| titre | CharField(300) | obligatoire | |
| slug | SlugField(300) | unique, généré | |
| type | CharField(12) | `CONFERENCE`, `JOURNEE`, `SEMINAIRE`, `ATELIER` | |
| date_debut | DateTimeField | obligatoire | |
| date_fin | DateTimeField | null | |
| lieu | CharField(255) | blank | |
| description, programme | TextField | blank | HTML assaini par liste blanche (`events/sanitize.py`) |
| programme_pdf | FileField | `evenements/programmes/`, blank | |
| image | ImageField | `evenements/`, blank | |
| organise_par_labo | BooleanField | défaut `True` | F15 |
| organisateurs | CharField(255) | défaut `LIMTIC` | F15 |

**Photo** : `evenement` FK (`CASCADE`) ; `image` ImageField ; `legende` CharField(255) ; `ordre` PositiveIntegerField.

**Intervenant** : `evenement` FK (`CASCADE`) ; `nom` CharField(255) ; `affiliation` CharField(255) ; `titre_intervention` CharField(500).

### 3.8 `contact`

**ContactMessage**

| Champ | Type | Contraintes | Description |
|---|---|---|---|
| nom | CharField(150) | obligatoire | |
| email | EmailField | obligatoire **[S]** | Donnée personnelle, lecture admin uniquement |
| sujet | CharField(200) | obligatoire | |
| message | TextField | max 5000 | |
| lu | BooleanField | défaut `False` | |
| recu_le | DateTimeField | auto | |

---

## 4. Conception de la sécurité

### 4.1 Rôles et permissions

L'autorisation est appliquée dans Django ; le menu du front (`components/espace/nav-*.ts`) ne fait que masquer les entrées.

| Classe de permission (`apps/accounts/permissions.py`) | Règle |
|---|---|
| `ReadPublicWriteAdmin` (défaut DRF) | Lecture pour tous, écriture `ADMIN` / `SUPER_ADMIN` |
| `IsStaffRole` | `CHERCHEUR`, `ADMIN`, `SUPER_ADMIN` |
| `IsAdminRole` | `ADMIN`, `SUPER_ADMIN` |
| `IsSuperAdmin` | `SUPER_ADMIN` |
| `CanUpload` (documents) | `CHERCHEUR`, `ADMIN`, `SUPER_ADMIN` |

| Fonction | Visiteur | Membre | Chercheur | Admin | Super-admin |
|---|:-:|:-:|:-:|:-:|:-:|
| Pages publiques, publications `VALIDE` ou `VERROUILLE` (`PUBLIC_STATUTS`), export BibTeX / CSV | ✓ | ✓ | ✓ | ✓ | ✓ |
| Documents `PUBLIC` / `PUBLIC_RESUME` publiés | ✓ | ✓ | ✓ | ✓ | ✓ |
| Documents `INTERNE` publiés | | ✓ | ✓ | ✓ | ✓ |
| Changer son mot de passe, double authentification (QR code, codes de secours), assistant de questions (bulle) | | ✓ | ✓ | ✓ | ✓ |
| Profil, publications, encadrements, fiches F10–F12/F17 (ses propres brouillons, page « Mes fiches d'activité ») | | | ✓ | ✓ | ✓ |
| Repasser sa publication validée en brouillon (« La corriger », hors campagne en revue ou clôturée) | | | ✓ | ✓ | ✓ |
| Lire les campagnes (liste, détail) | | | ✓ | ✓ | ✓ |
| Téléverser et corriger ses documents (non publiés) | | | ✓ | ✓ | ✓ |
| Fiche d'activité individuelle (`me/activity`, sans CIN) | | | ✓ | ✓ | ✓ |
| Valider / rejeter, membres (dont CIN), axes, événements, messages, F16 | | | | ✓ | ✓ |
| Publier / retirer un document, tous les documents | | | | ✓ | ✓ |
| Synthèse, contrôles, aperçu, versions **sans** CIN | | | | ✓ | ✓ |
| Inviter et gérer les comptes **chercheurs et membres** (sans suppression) | | | | ✓ | ✓ |
| Tous les comptes et rôles, suppression de compte, paramètres, journal d'audit | | | | | ✓ |
| Créer / modifier des campagnes et changer leur statut, F1, F2, F18, correspondances, gabarits | | | | | ✓ |
| Générer le rapport, version **avec** CIN, export CSV avec CIN | | | | | ✓ |

Les campagnes sont lisibles par `IsStaffRole` (le chercheur doit savoir laquelle est ouverte) ; toute écriture reste `IsSuperAdmin`. Les publications `VALIDE` et `VERROUILLE` (`PUBLIC_STATUTS`, `publications/models.py`) sont publiques : une campagne clôturée ne retire rien du site. Un chercheur ne voit que ses propres fiches (`cree_par = user`) et ne peut modifier une fiche que si elle est `BROUILLON` ; une fiche `VERROUILLE` est refusée à tous.

Les publications d'un utilisateur non administrateur sont celles qu'il a créées ou dont il est auteur (`own_publications_q`, `publications/gestion.py`). La clause « auteur » n'est ajoutée que si le compte est lié à une fiche membre : sans cette précaution, `auteurs__membre=None` correspondrait à toutes les publications ayant un auteur externe. Même règle pour les encadrements (aucun résultat sans fiche membre) et pour le tableau de bord. Un test couvre les rôles Chercheur et Membre sans fiche.

Un administrateur (`ADMIN`) ne voit et n'attribue que les rôles `CHERCHEUR` et `MEMBRE` (`STAFF_MANAGED_ROLES`, `accounts/gestion.py`) ; seul le super-administrateur supprime un compte. Une seule campagne peut être en `SAISIE_OUVERTE` ou `REVUE` à la fois (refus 400 sinon).

### 4.2 Session et CSRF

- Authentification DRF : `SessionAuthentication` uniquement (pas de jeton d'API).
- Cookie de session `HttpOnly`, `SameSite=Lax`, durée 8 h (`SESSION_COOKIE_AGE`).
- Cookie `csrftoken` `SameSite=Lax` posé par `GET /api/auth/csrf/` ; `browserApi` ajoute `X-CSRFToken` à toute requête non sûre ; `CsrfViewMiddleware` + `CSRF_TRUSTED_ORIGINS`.
- Même origine via Caddy : aucune configuration CORS.
- Le back-office `/espace` redirige vers `/connexion?next=…` si `GET /api/auth/me/` échoue (confort ; la sécurité reste côté API).

### 4.3 Limitation de débit et anti-spam

| Point d'accès | Mécanisme | Limite |
|---|---|---|
| `POST /api/auth/login/` | `ScopedRateThrottle`, scope `login` | 10/min |
| Demande et confirmation de réinitialisation du mot de passe | scope `login` | 10/min |
| Changement de mot de passe, configuration / activation / désactivation de la double authentification | scope `login` | 10/min |
| Questions-réponses (`POST /api/search/ask/`) | scope `qa` | 10/min |
| Modèle local : propositions de métadonnées, résumés générés (document et publication) | scope `llm` | 6/min |
| `POST` formulaire de contact | scope `contact` + champ piège `site_web` (honeypot, écriture seule, message ignoré s'il est rempli) | 5/min |

### 4.4 Chiffrement du CIN

| Élément | Mise en œuvre |
|---|---|
| Stockage | `Membre.cin_chiffre` = Fernet(`CIN_ENCRYPTION_KEY`) ; jamais en clair en base |
| Unicité | `Membre.cin_hash` = HMAC-SHA256(clé, CIN), contrainte `unique` |
| Écriture | uniquement `Membre.set_cin()` (validation 8 chiffres) |
| API | absent des serializers publics ; admin : écriture seule + `cin_masque` (4 derniers chiffres) |
| Journal d'audit | clés `cin`, `cin_chiffre`, `cin_hash`, `password` remplacées par `***` |
| Rapport | colonnes CIN retirées sauf `avec_cin` (super-admin) ; fichiers et `snapshot` alors chiffrés Fernet sur disque/en base, déchiffrés à la volée au téléchargement |
| Clé | variable d'environnement obligatoire (`docker-compose.yml` échoue si absente), jamais dans git |

### 4.5 Journal d'audit en ajout seul

- Écriture uniquement via `apps.core.audit.audit()` ; `AuditedViewSetMixin` journalise create / update (diff champ par champ) / delete.
- Actions journalisées notamment : `login`, `create`, `update`, `delete`, `upload`, `publish`, `withdraw`, `reprocess`, `visibility`, `download`, `generate`, `export`, `statut`, `reopen`, `soumis`, `valide`, `brouillon`.
- Migration `apps/core/migrations/0003_audit_append_only.py` : trigger PL/pgSQL `BEFORE UPDATE OR DELETE ON core_auditlog` qui lève `audit log is append-only`. Seule exception : un `UPDATE` qui ne fait que mettre `user_id` à NULL (suppression d'un compte, `on_delete=SET_NULL`).
- Consultation : `AuditLogViewSet` en lecture seule, `IsSuperAdmin`.

### 4.6 Fichiers privés et liens signés

- `MEDIA_ROOT` (images publiques) est servi par Caddy ; `PRIVATE_ROOT` (PDF, rapports, conventions) est un volume **non monté** dans Caddy.
- `private_path()` refuse tout chemin qui sort de `PRIVATE_ROOT`.
- Une vue DRF vérifie d'abord la permission (`can_download`, rôle, `avec_cin`), journalise, puis appelle `signed_url(path, user)` : jeton `django.core.signing` (sel `limtic.private-file`) contenant chemin, nom, indicateur de chiffrement et **identifiant du demandeur**.
- `PrivateFileView` (`/api/files/<token>/`) : expiré (> 10 min) → 403 ; signature invalide → 404 ; utilisateur différent du demandeur → 403. Un jeton sans utilisateur (demandeur anonyme) n'est émis que pour un fichier public.

### 4.7 Filtrage de visibilité dans SQL

- Tous les accès aux documents passent par `apps/documents/access.py` : `visible_documents()` (détail, fichier), `search_scope()` / `searchable_documents()` (recherche).

| Utilisateur | Documents visibles |
|---|---|
| Visiteur | `PUBLIE` et `PUBLIC` / `PUBLIC_RESUME` |
| Authentifié | + `INTERNE` ; + ses propres documents (déposant ou auteur) à tout statut |
| Admin | tous |

- La recherche BM25 filtre `statut = 'PUBLIE' AND (visibilite = ANY(niveaux) OR id = ANY(ids propres))` **dans la même requête SQL** que le classement ; ces colonnes sont indexées en littéraux dans l'index BM25, donc le filtre s'applique avant le classement (§23.3). La requête sémantique réutilise le même périmètre (`WITH scope AS …`).
- Fichier d'un document `PUBLIC_RESUME` : jamais téléchargeable (sauf admin ou propriétaire), extrait de passage jamais affiché.
- Modification du titre ou d'un résumé sur l'écran de vérification : `DocumentViewSet.partial_update` recalcule le vecteur du document (`enrichment.refresh_document_vector`), la recherche sémantique reste cohérente avec les corrections.
- Retrait d'un document : `RETIRE` (sort de l'index immédiatement, l'enregistrement est conservé).
- Texte de la requête utilisateur : jamais passé à un parseur de requêtes ; transformé en clauses, valeurs envoyées en paramètres liés.

### 4.8 NLP strictement local

- Embeddings : `sentence-transformers` exécuté en processus, sur CPU (`device="cpu"`), modèle `settings.EMBEDDING_MODEL` (par défaut `intfloat/multilingual-e5-small`), préfixes `query:` / `passage:`.
- Extraction (PyMuPDF), détection de langue (`lingua`), résumé extractif, mots-clés et suggestions d'axes : tous calculés localement par le `worker`.
- Aucun appel réseau vers une API externe pour le traitement des documents ; la seule conversion externe au processus est Gotenberg, conteneur local, pour le rapport DOCX → PDF.
- Les composants NLP sont désactivables par drapeau (`EMBEDDINGS_ENABLED`, `AUTO_SUMMARY_ENABLED`, `AUTO_KEYWORDS_ENABLED`, `AXE_SUGGESTION_ENABLED`) ; sans embeddings, la recherche retombe en mode lexical.

### 4.9 Autres mesures

| Mesure | Détail |
|---|---|
| Téléversement | PDF uniquement (signature `%PDF-`), ≤ 100 Mo, ≤ 20 fichiers par envoi, SHA-256 |
| HTML riche (événements) | assainissement par liste blanche de balises (`events/sanitize.py`, bibliothèque standard) |
| Mots de passe | validateurs Django (`AUTH_PASSWORD_VALIDATORS`), hachage Django ; changement en session (`POST /api/auth/mot-de-passe/`, ancien mot de passe exigé, session conservée par `update_session_auth_hash`, audité) |
| Double authentification | TOTP RFC 6238, secret chiffré Fernet, QR code SVG généré sur le serveur (`segno`), un code ne sert qu'une fois ; 8 codes de secours affichés une seule fois et stockés en SHA-256 (`User.totp_codes_secours`), chacun consommé à l'usage ; commande `desactiver_2fa` pour un téléphone perdu |
| Assistant de questions | historique conservé dans l'onglet du navigateur (`sessionStorage`), effacé à la déconnexion ; seules les 3 dernières **questions** sont transmises au modèle (pas les réponses), les faits viennent uniquement des passages de documents `PUBLIC` |
| Résumés générés | brouillon jamais enregistré ; toute phrase citant un nombre absent du document est retirée ; repli extractif sans modèle |
| Secrets | `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `CIN_ENCRYPTION_KEY` obligatoires via `.env` ; `db` et `mail` exposés sur `127.0.0.1` uniquement |
| Journal de recherche | `RequeteLog` sans identité ni IP |

---

## 5. Captures d'écran

### 5.0 Identité visuelle

L'interface suit une direction unique, « catalogue de bibliothèque » : chaque personne, publication et document du laboratoire est présenté comme une notice catalographique. Le détail (jetons, typographie, composants) est dans `DESIGN.md` à la racine du dépôt.

- **Couleurs du logo** : vert LIMTIC `#95BE0D` en aplat (onglets, cartouches, marques) et noir `#010101` sur fond blanc. Le vert du logo n'atteint pas le contraste AA comme texte sur blanc : les liens et textes verts utilisent un vert foncé `#4A6106`. Thème sombre disponible.
- **Typographie** : Jost pour les titres et les libellés de champs en petites capitales, Atkinson Hyperlegible Next pour la lecture (conçue pour la lisibilité), Red Hat Mono uniquement pour les cotes.
- **Notices** : une cote dans la marge (ex. `LIM·REV·2025·040`), des champs étiquetés (AUTEURS · SUPPORT · ANNÉE), un cartouche de classement carré (Q1 en vert sur noir). Les statuts de workflow sont des tampons dont le style de bordure indique l'état (brouillon en pointillés, validé en double trait, verrouillé plein).
- **Navigation** : onglets d'index verts posés sur un filet vert, comme les intercalaires d'un fichier ; la même barre de recherche « catalogue » sur l'accueil et sur `/recherche`.
- **Sobriété** : angles droits, filets fins, pas d'ombres ni de cartes en boîte.

Captures prises le 2026-12-06 à 1440 px de large, sur les données de démonstration (fictives) après `make seed`. Comptes : `admin@limtic.local` (super-admin), `chercheur@limtic.local` (chercheur). Les images sont dans `docs/livrables/captures/`.

### 5.1 Site public

| Fichier | Route | Contenu attendu |
|---|---|---|
| `01-accueil.png` | `/` | Page d'accueil : prochain rendez-vous, compteurs, fil d'actualités, agenda, encadré « Explorer » |
| `02-chercheurs.png` | `/chercheurs` | Annuaire des membres groupé par catégorie, filtres |
| `03-chercheur-profil.png` | `/chercheurs/[slug]` | Profil et publications d'un chercheur |
| `04-axes.png` | `/axes` et `/axes/[slug]` | Axes de recherche |
| `05-publications.png` | `/publications` | Liste filtrée, boutons « Exporter en BibTeX » / « Exporter en CSV » (conservent les filtres) |
| `06-evenements.png`, `06b-evenement.png` | `/evenements` et `/evenements/[slug]` | Agenda et détail d'un événement |
| `07-directeur.png` | `/directeur` | Mot du directeur |
| `08-contact.png` | `/contact` | Formulaire de contact |
| `09-recherche.png` | `/recherche` | Sélecteur de mode (hybride par défaut), facettes, extraits surlignés, panneau « Pourquoi ce résultat ? » |
| `10-thematiques.png` | `/thematiques` | Thématiques et mots-clés |
| `11-document.png` | `/documents/[id]` | Fiche d'un document, documents similaires |
| `12-connexion.png` | `/connexion`, `/mot-de-passe-oublie`, `/reinitialiser` | Authentification |
| `13-questions.png` | `/questions` | Assistant de questions : conversation, réponses citées sur les documents publics (§26.7, optionnel) |
| `14-publication.png` | `/publications/[id]` | Page d'une publication : résumé, auteurs, classement, BibTeX, lien éditeur |
| `15-statistiques.png` | `/statistiques` | Statistiques de production |

### 5.2 Back-office `/espace`

| Fichier | Route | Rôle minimal | Contenu attendu |
|---|---|---|---|
| `20-tableau-de-bord.png` | `/espace` | Admin | Tableau de bord : file « À traiter », campagne, chiffres du laboratoire |
| `35-tableau-chercheur.png` | `/espace` | Chercheur | Tableau de bord personnel : campagne, « À faire », « Mes chiffres » |
| `21-profil.png` | `/espace/profil` | Membre | « Mon profil » : fiche, mot de passe, double authentification |
| `22-publications.png` | `/espace/publications`, `/espace/publications/[id]` | Chercheur | Liste, formulaire, soumission / validation |
| `23-encadrements.png` | `/espace/encadrements` | Chercheur | Thèses et mastères |
| `23b-mes-fiches.png` | `/espace/mes-fiches` | Chercheur | « Mes fiches d'activité » : campagne ouverte, onglets brevets / obtentions / habilitations / projets, soumission |
| `24-documents.png` | `/espace/documents` | Chercheur | Téléversement, statut du traitement |
| `25-verification.png` | `/espace/documents/[id]/verifier` | Chercheur / Admin | Écran de vérification (confiance par champ), publication |
| `26-membres.png` | `/espace/membres`, `/espace/membres/[id]` | Admin | Gestion des membres, CIN masqué |
| `27-axes.png` | `/espace/axes` | Admin | Gestion des axes |
| `28-evenements.png` | `/espace/evenements`, `/espace/evenements/[slug]` | Admin | Gestion des événements |
| `29-messages.png` | `/espace/messages` | Admin | Messages de contact |
| `30-rapports.png` | `/espace/rapports` | Admin | Liste des campagnes |
| `31-rapport-annee.png` | `/espace/rapports/[annee]` | Admin | Vue d'ensemble, fiches, aperçu, versions et téléchargement |
| `32-comptes.png` | `/espace/comptes` | Admin | Comptes (l'admin gère chercheurs et membres, le super-admin tous les rôles) |
| `33-journal.png` | `/espace/journal` | Super-admin | Journal d'audit |
| `34-parametres.png` | `/espace/parametres` | Super-admin | Paramètres du site |
| `36-validation.png` | `/espace/publications/[id]` | Admin | Validation d'une publication soumise : rejet motivé, « Enregistrer et valider » |
| `37-assistant.png` | toutes les pages | Membre | Bulle « Questions » ouverte sur une conversation de deux questions |

### 5.3 Autres

| Fichier | URL | Contenu |
|---|---|---|
| `40-swagger.png` | `/api/docs/` | Documentation OpenAPI |
| `42-mailpit.png` | `http://localhost:8025` | E-mail « Document prêt à vérifier » |
