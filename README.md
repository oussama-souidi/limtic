# LIMTIC — Site web du laboratoire

Site web et plateforme de travail du **LIMTIC** (Laboratoire de recherche en Informatique, Modélisation et Traitement de l'Information et de la Connaissance), Institut Supérieur d'Informatique, Université de Tunis El Manar.

La plateforme couvre les trois parties du *Cahier des charges LIMTIC v3.0* :

| Partie | Rôle |
|---|---|
| **1. Site public et back-office** | Présente le laboratoire (membres, axes de recherche, publications, événements, mot du directeur, statistiques). Les membres tiennent leurs fiches à jour dans `/espace` ; les administrateurs les valident. |
| **2. Rapport d'activité annuel** | Gère la campagne annuelle : les chercheurs saisissent leurs fiches, les administrateurs valident, le directeur clôture la campagne. Le rapport officiel (DOCX, PDF, XLSX) est ensuite généré à partir des données validées, sans ressaisie. |
| **3. Moteur de recherche documentaire** | Les chercheurs déposent des PDF. Ceux-ci sont traités localement (texte, métadonnées, passages, vecteurs), puis interrogés par mots-clés, par le sens ou par les deux. Les documents ont quatre niveaux de visibilité, les résultats expliquent pourquoi ils correspondent, et un modèle local répond aux questions en citant ses sources. |

L'interface et les données sont en français. Les identifiants du code reprennent les noms métier français du cahier des charges (`Membre`, `Publication`, `annee`) ; les commentaires du code et la documentation de développement sont en anglais.

---

## Sommaire

- [Technologies](#technologies)
- [Lancer l'application](#lancer-lapplication)
- [Développer](#développer)
- [Tests et qualité](#tests-et-qualité)
- [Organisation du dépôt](#organisation-du-dépôt)
- [Architecture](#architecture)
- [Acteurs et rôles](#acteurs-et-rôles)
- [Cas d'utilisation](#cas-dutilisation)
- [Principaux flux de travail](#principaux-flux-de-travail)
- [Modèle du domaine](#modèle-du-domaine)
- [Moteur de recherche et IA locale](#moteur-de-recherche-et-ia-locale)
- [Sécurité](#sécurité)
- [API](#api)

- [Documentation](#documentation)
- [Règles](#règles)

---

## Technologies

| Couche | Technologie | Raison |
|---|---|---|
| Frontend | **Next.js 16.4** (App Router), **React 19.3**, **TypeScript 5** | Les pages publiques sont rendues côté serveur (SEO, rapidité) ; `/espace` utilise des Client Components |
| Interface | **Tailwind CSS 4.3**, **shadcn/ui** sur **Base UI**, lucide-react, sonner, next-themes, TipTap (texte riche) | Un seul système de design fondé sur des tokens ; modes clair et sombre |
| Validation côté client | **zod 4** | Reprend les règles du serveur ; erreurs affichées sous chaque champ |
| Client d'API | **openapi-fetch** + types issus d'**openapi-typescript** | Le front et le back partagent un même contrat généré |
| Backend | **Django 6.1** + **Django REST Framework 3.18**, django-filter, **drf-spectacular** (OpenAPI 3) | Authentification, sessions, CSRF, migrations, admin et réinitialisation de mot de passe sont fournis. Python est de toute façon nécessaire pour le NLP |
| Serveur d'application | **gunicorn** (2 workers × 4 threads), whitenoise | Le modèle d'embeddings est préchargé dans chaque worker |
| Base de données | **PostgreSQL 18** via **ParadeDB 0.27.1** avec `pg_search` (BM25) et `pgvector` | Données, classement plein texte et vecteurs dans un seul moteur : aucun index de recherche externe à synchroniser |
| File de jobs | Table Postgres + `SELECT … FOR UPDATE SKIP LOCKED` (service `worker`) | Ni Redis ni broker nécessaire |
| Traitement des PDF | **PyMuPDF**, **lingua** (détection de langue) | Texte par page, métadonnées, bibliographie |
| Embeddings | **sentence-transformers** + **torch** (CPU), modèle `intfloat/multilingual-e5-small` | Fonctionne localement et hors ligne ; recherche interlingue FR/EN |
| Modèle de langue local | **Ollama** avec `qwen2.5:1.5b-instruct` (profil optionnel `llm`) | Questions-réponses citées, propositions de métadonnées, brouillon du bilan du rapport |
| Génération du rapport | **python-docx**, **openpyxl**, **Gotenberg 8** (LibreOffice, DOCX → PDF) | Gabarit Word conservé à l'identique dans le PDF |
| Bibliothèques de sécurité | **cryptography** (Fernet pour le CIN et les secrets), **segno** (QR code de la 2FA) | |
| Proxy inverse | **Caddy 2** | Point d'entrée unique, zstd/gzip, sert les médias publics |
| E-mail de développement | **Mailpit** | Intercepte tous les e-mails envoyés par l'application |
| Empaquetage | **Docker Compose**, **uv** (Python), **npm** | Une seule commande lance toute la pile |

---

## Lancer l'application

Prérequis : Docker avec Compose. Rien d'autre n'est nécessaire.

```bash
cp .env.example .env
docker compose up -d --build
make seed            # ou : docker compose exec api python manage.py seed
```

La première construction télécharge le modèle d'embeddings (environ 500 Mo) dans l'image ; ensuite, les conteneurs fonctionnent hors ligne.

Modèle de langue local, facultatif (questions-réponses, propositions, brouillon du bilan) :

```bash
docker compose --profile llm up -d
```

```bash
docker compose exec llm ollama pull qwen2.5:1.5b-instruct
```

| URL | Contenu |
|---|---|
| http://localhost | Site (public + back-office `/espace`) |
| http://localhost/api/docs/ | Swagger UI |
| http://localhost/django-admin/ | Administration Django (données brutes, super-administrateur uniquement) |
| http://localhost:8025 | Mailpit (e-mails envoyés par l'application) |

Comptes de démonstration (données fictives, développement uniquement), tous avec le mot de passe `SEED_PASSWORD` du fichier `.env` :
- `admin@limtic.local` : super-administrateur.
- `chercheur@limtic.local` : chercheur.

Les comptes administrateur et membre peuvent être invités depuis `/espace/comptes`.

Variables d'environnement (voir `.env.example`) :

| Variable | Valeur par défaut | Rôle |
|---|---|---|
| `HTTP_PORT` | `80` | Port de Caddy sur la machine hôte |
| `SITE_URL` | `http://localhost` | URL publique utilisée dans les liens des e-mails |
| `GOTENBERG_URL` | fixée par Compose | DOCX → PDF ; si la variable est vide, le PDF n'est pas généré |
| `LLM_URL` | `http://llm:11434` | Adresse d'Ollama |
| `EMBEDDINGS_ENABLED` | `true` | Active ou désactive la recherche sémantique |
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | Intégré à l'image. Après un changement : `docker compose up -d --build`, puis `manage.py reindex_vectors --all` |
| `SEARCH_DEFAULT_MODE` | `hybrid` | `hybrid`, `lexical` ou `semantic` |
| `SEARCH_SEMANTIC_MIN_SIM` | `0.82` | Seuil sémantique (calibré dans `eval/`) |
| `SEARCH_HYBRID_EXTRA_MIN_SIM` | `0.84` | Sous ce seuil, les résultats trouvés seulement par le sens sont présentés comme résultats apparentés |

Tout réinitialiser (cette opération supprime la base de données et les fichiers déposés) :
1. Lancez `docker compose down -v`.
2. Lancez `docker compose up -d --build`.
3. Lancez `make seed`.

---

## Développer

Backend avec rechargement à chaud, hors Docker :

```bash
docker compose up -d db
cd backend
uv sync
POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db \
  CIN_ENCRYPTION_KEY=ZGV2LW9ubHkta2V5LWNoYW5nZS1tZS0zMi1ieXRlcyE= DJANGO_DEBUG=true \
  uv run python manage.py runserver
```

Frontend avec rechargement à chaud :

```bash
cd frontend
npm install
API_INTERNAL_URL=http://localhost:8000 npm run dev
```

Les appels du navigateur vers `/api` exigent la même origine. Le plus simple est de garder toute la pile dans Docker et de reconstruire le service modifié :

```bash
docker compose up -d --build web
```

Next.js 16 diffère des versions précédentes : lisez `frontend/AGENTS.md` et `frontend/node_modules/next/dist/docs/` avant d'écrire du code Next.

Commandes utiles :

| Commande | Effet |
|---|---|
| `make up` / `make down` / `make logs` | Démarrer, arrêter, suivre les journaux |
| `make seed` | Charger des données fictives : membres, axes, publications, événements, PDF et comptes de démonstration |
| `make reset` | Vider la base de données et recharger les données de démonstration |
| `make schema` | Régénérer `backend/schema.yml` et `frontend/lib/api/schema.d.ts` |
| `docker compose exec api python manage.py rappels_campagne` | Envoyer les rappels d'échéance du rapport (à lancer chaque jour, par exemple avec cron) |
| `docker compose exec api python manage.py reindex_vectors --all` | Recalculer les vecteurs après un changement de modèle |
| `docker compose exec api python manage.py desactiver_2fa <email>` | Désactiver la double authentification d'un utilisateur qui a perdu son téléphone |

---

## Tests et qualité

| Commande | Effet |
|---|---|
| `make test-back` | pytest : 134 tests (nécessite `docker compose up -d db`). Les embeddings utilisent un modèle déterministe `hash`, donc sans téléchargement |
| `make test-front` | ESLint + `tsc` + build de production |
| `cd backend && uv run python ../eval/run_eval.py` | Mesures de la recherche (nDCG@10, P@10) par mode, langue et type de requête |

Le rapport de tests se trouve dans [`docs/livrables/rapport-tests.md`](docs/livrables/rapport-tests.md). La revue UX des quatre rôles en 1920×1080, avec chaque correction, se trouve dans [`docs/UX-REVIEW.md`](docs/UX-REVIEW.md).

---

## Organisation du dépôt

```
backend/                 projet Django (uv)
  config/                settings, urls, gestion_urls, pagination, gunicorn
  apps/core              journal d'audit, fichiers privés signés, paramètres du site, tableau de bord, client LLM
  apps/accounts          User (rôles), authentification par session, 2FA TOTP, changement/réinitialisation du mot de passe, gestion des comptes
  apps/lab               Membre, Etablissement, AxeRecherche, Encadrement, fil d'actualités, statistiques, seed
  apps/publications      Publication, PublicationAuteur, Venue, MotCle, import DOI via Crossref, exports
  apps/events            Evenement, Photo, Intervenant, iCal
  apps/contact           ContactMessage
  apps/documents         Partie 3 : dépôt, pipeline, enrichissement, recherche, experts, questions-réponses, règles d'accès
  apps/reports           Partie 2 : campagnes, formulaires, règles/contrôles, génération DOCX/PDF/XLSX, rappels
  tests/                 suite pytest
  schema.yml             contrat OpenAPI généré
frontend/                application Next.js
  app/                   routes : pages publiques, /connexion, back-office /espace, not-found
  components/site        composants publics (notices, navigation, graphiques, onglets dans l'URL)
  components/espace      structure du back-office, barre latérale (nav.ts), formulaires, tableaux, onglets du rapport
  components/documents   recherche, résultats, facettes, questions-réponses, dépôt
  components/ui          primitives shadcn/ui (Base UI)
  messages/fr            tous les textes de l'interface, un fichier par domaine
  lib/api                clients typés : server.ts (Server Components), browser.ts (Client Components)
infra/caddy/             configuration du proxy inverse
eval/                    évaluation de la recherche : corpus, requêtes, jugements, script de mesure
docs/                    plan, listes de tâches, évaluation, revue UX, livrables
  livrables/             rapport de conception, guides utilisateur, guide d'installation, rapport de tests, diagrammes, diapositives
```

---

## Architecture

### Services

```mermaid
flowchart LR
    B["Navigateur"] -->|"HTTP :80"| P["proxy<br/>Caddy 2"]
    P -->|"/api/*, /django-admin/*, /static/*"| A["api<br/>Django 6 + DRF<br/>(gunicorn)"]
    P -->|"/media/* (lecture seule)"| M[("volume media")]
    P -->|"tout le reste"| W["web<br/>Next.js 16 (SSR)"]
    W -->|"fetch côté serveur<br/>http://api:8000"| A
    A --> D[("db<br/>ParadeDB · Postgres 18<br/>pg_search + pgvector")]
    K["worker<br/>même image que api<br/>process_jobs"] --> D
    A -->|"SMTP"| L["mail<br/>Mailpit"]
    K -->|"SMTP"| L
    A -->|"DOCX → PDF"| G["gotenberg 8"]
    A -->|"questions-réponses, propositions"| O["llm<br/>Ollama (optionnel)"]
    A --- PR[("volume private")]
    K --- PR
    A --- M
```

| Service | Image / build | Rôle | Exposition |
|---|---|---|---|
| `proxy` | `caddy:2-alpine` | Point d'entrée et routage ; sert `/media` directement | `${HTTP_PORT:-80}` |
| `web` | `./frontend` | Next.js : Server Components pour les pages publiques, Client Components pour `/espace` | interne (3000) |
| `api` | `./backend` | API REST, sessions, admin Django, Swagger ; exécute les migrations au démarrage | interne (8000), healthcheck sur `/api/stats/` |
| `worker` | `./backend` (même image) | `manage.py process_jobs` : pipeline documentaire, levée des embargos échus | aucune |
| `db` | `paradedb/paradedb:0.27.1-pg18` | Données relationnelles, index BM25, vecteurs, table de jobs | `127.0.0.1:5433` uniquement |
| `gotenberg` | `gotenberg/gotenberg:8` | Convertit le rapport annuel de DOCX en PDF | interne |
| `mail` | `axllent/mailpit:v1.29` | SMTP de développement + interface web | `127.0.0.1:8025` uniquement |
| `llm` | `ollama/ollama` (profil `llm`) | Modèle de langue local ; jamais exposé | interne |

Volumes :
- `pgdata` : la base de données.
- `media` : images publiques ; monté **en lecture seule** dans Caddy.
- `private` : PDF et rapports générés ; monté uniquement dans `api` et `worker`, jamais dans Caddy.
- `ollama` : poids du modèle.

### Parcours des requêtes

| Requête | Chemin |
|---|---|
| Page publique (ex. `/chercheurs`) | Navigateur → Caddy → `web` (Server Component) → `http://api:8000/api/...` → HTML rendu côté serveur |
| Action du back-office (ex. valider une fiche) | Navigateur (`/espace`) → `browserApi` (ajoute `X-CSRFToken`) → Caddy → `api` |
| Image publique | Navigateur → Caddy → volume `media` (sans passer par Django) |
| Fichier privé (PDF, rapport) | Vue DRF avec contrôle des permissions → lien signé `/api/files/<token>/`, valable 10 min et uniquement pour l'utilisateur demandeur → `PrivateFileView` |
| Document déposé | `api` enregistre le PDF et met un `TraitementJob` en file d'attente → `worker` le traite |

Le site et l'API partagent la même origine (tout passe par Caddy) : pas de CORS. L'authentification repose sur un cookie de session ; aucun jeton n'est conservé dans `localStorage`.

### Structure du frontend

- **Pages publiques** (`app/*`) : Server Components asynchrones qui récupèrent les données avec `api` de `lib/api/server.ts`.
- **Back-office** (`app/espace/*`) : structure en Client Component (`components/espace/shell.tsx`) :
  - il utilise `browserApi` de `lib/api/browser.ts` ;
  - sa barre latérale est regroupée en *Mon espace · Laboratoire · Campagne · Administration* et filtrée par rôle.
- **Textes** : ils se trouvent dans `messages/fr/<area>.ts` et sont lus via `t.<area>`.
- **Couleurs** : elles viennent des tokens de `app/globals.css`. L'univers graphique est « le catalogue du laboratoire » : notices à filets, cotes, onglets intercalaires vert LIMTIC, angles droits (voir `DESIGN.md`).
- **Largeur de page** : toutes les pages partagent un même cadre de 96rem ; les textes longs gardent leur propre largeur de lecture (`max-w-measure`).

---

## Acteurs et rôles

Les rôles applicatifs viennent de `User.Role` (`backend/apps/accounts/models.py`). Chaque rôle hérite des droits du précédent.

| Acteur | `role` | Hérite de | Qui |
|---|---|---|---|
| **Visiteur** | anonyme | — | Étudiants, établissements partenaires, évaluateurs, autres chercheurs |
| **Membre** | `MEMBRE` | Visiteur | Membre du laboratoire authentifié, sans profil de recherche |
| **Chercheur** | `CHERCHEUR` | Membre | Enseignants-chercheurs, doctorants et étudiants en master dont le compte est lié à leur fiche `Membre` |
| **Administrateur** | `ADMIN` | Chercheur | Personnel du laboratoire qui valide les contenus et assure la gestion courante |
| **Super-administrateur** | `SUPER_ADMIN` | Administrateur | Le directeur du laboratoire : campagnes, rapport final, comptes, paramètres |

Il n'existe pas de rôle « Directeur » distinct. Le directeur utilise `SUPER_ADMIN` ; `Membre.est_directeur` ne sert qu'à l'affichage (page du directeur, chef de structure dans le rapport).

Acteurs système :

| Acteur | Rôle |
|---|---|
| **Worker** | Traite les PDF déposés (extraction → métadonnées → passages → vecteurs) et lève les embargos échus |
| **Modèle de langue local (Ollama)** | Rédige des réponses citées, propose des métadonnées à partir de la première page d'un document, rédige le brouillon du bilan du rapport |
| **Serveur SMTP** | Invitations, réinitialisations de mot de passe, avis de traitement, rappels de campagne, messages de contact |
| **Gotenberg** | Convertit en PDF le rapport DOCX généré |
| **Crossref** (externe, lecture seule) | Pré-remplit une publication à partir de son DOI. Seul le DOI est envoyé |

### Matrice des permissions

L'autorisation est appliquée dans Django (`apps/accounts/permissions.py`) ; le frontend ne fait que masquer des entrées.

| Fonction | Visiteur | Membre | Chercheur | Admin | Super-admin |
|---|:-:|:-:|:-:|:-:|:-:|
| Pages publiques, publications validées, export BibTeX/CSV, statistiques, RSS, iCal | ✓ | ✓ | ✓ | ✓ | ✓ |
| Recherche et questions-réponses sur les documents `PUBLIC` / `PUBLIC_RESUME` publiés | ✓ | ✓ | ✓ | ✓ | ✓ |
| Documents `INTERNE` publiés | | ✓ | ✓ | ✓ | ✓ |
| Changer son mot de passe, double authentification (TOTP + codes de secours) | | ✓ | ✓ | ✓ | ✓ |
| Son profil, ses publications, ses encadrements, ses fiches d'activité (F10–F12, F17) | | | ✓ | ✓ | ✓ |
| Déposer des PDF, corriger ses propres documents non publiés | | | ✓ | ✓ | ✓ |
| Télécharger sa fiche d'activité (sans CIN) | | | ✓ | ✓ | ✓ |
| Valider / rejeter les publications et les fiches (une par une ou en lot) | | | | ✓ | ✓ |
| Gérer les membres (dont CIN chiffré, import CSV), axes, événements, messages | | | | ✓ | ✓ |
| Publier / retirer des documents, voir tous les documents | | | | ✓ | ✓ |
| Inviter et gérer les comptes **chercheurs et membres** | | | | ✓ | ✓ |
| Synthèse du rapport, contrôles, aperçu, versions **sans** CIN | | | | ✓ | ✓ |
| Gérer **tous** les comptes et rôles, paramètres du site, journal d'audit | | | | | ✓ |
| Campagnes et leurs étapes, F1, F2, F18, tables de correspondance, gabarits | | | | | ✓ |
| Générer le rapport final, version **avec** CIN | | | | | ✓ |

---

## Cas d'utilisation

Le diagramme UML complet (PlantUML, avec `<<include>>` / `<<extend>>`) se trouve dans [`docs/livrables/diagrammes/cas-utilisation.puml`](docs/livrables/diagrammes/cas-utilisation.puml). Les diagrammes ci-dessous présentent le même modèle en Mermaid, pour que GitHub puisse l'afficher.

### Vue d'ensemble

```mermaid
flowchart LR
    V(["👤 Visiteur"])
    MB(["👤 Membre"])
    CH(["👤 Chercheur"])
    AD(["👤 Administrateur"])
    SA(["👤 Super-administrateur"])
    MB -. hérite .-> V
    CH -. hérite .-> MB
    AD -. hérite .-> CH
    SA -. hérite .-> AD

    subgraph P1["Partie 1 — Site public et back-office"]
        U1["Consulter accueil, membres, axes,<br/>publications, événements, statistiques"]
        U2["Exporter les publications<br/>(BibTeX, CSV)"]
        U3["Envoyer un message de contact"]
        U4["S'authentifier, changer son mot de passe,<br/>activer la double authentification"]
        U5["Modifier son profil"]
        U6["Saisir et soumettre ses publications<br/>(import DOI) et encadrements"]
        U7["Valider / rejeter les publications"]
        U8["Gérer membres, axes, événements, messages,<br/>comptes chercheurs"]
        U9["Gérer tous les comptes, paramètres,<br/>journal d'audit"]
    end

    subgraph P2["Partie 2 — Rapport d'activité"]
        R1["Saisir ses fiches d'activité<br/>(brevets, habilitations, projets…)"]
        R2["Valider / rejeter les fiches"]
        R3["Suivre la complétude et les contrôles"]
        R4["Créer une campagne, changer son étape,<br/>clôturer / rouvrir"]
        R5["Générer le rapport DOCX / PDF / XLSX<br/>(avec ou sans CIN)"]
    end

    subgraph P3["Partie 3 — Recherche documentaire"]
        D1["Rechercher (lexical, sémantique, hybride)<br/>+ « Pourquoi ce résultat ? »"]
        D2["Poser une question<br/>(réponse citée)"]
        D3["Consulter les documents internes"]
        D4["Déposer des PDF, vérifier<br/>les métadonnées extraites"]
        D5["Publier / retirer un document,<br/>gérer visibilité et embargo"]
    end

    V --- U1 & U2 & U3 & D1 & D2
    MB --- U4 & D3
    CH --- U5 & U6 & R1 & D4
    AD --- U7 & U8 & R2 & R3 & D5
    SA --- U9 & R4 & R5
```

### Acteurs système

```mermaid
flowchart LR
    W(["⚙ Worker"])
    L(["⚙ Modèle local (Ollama)"])
    S(["⚙ Serveur SMTP"])
    G(["⚙ Gotenberg"])
    X(["⚙ Crossref"])

    E1["Extraire texte, métadonnées,<br/>passages et vecteurs"]
    E2["Lever les embargos échus"]
    E3["Rédiger une réponse citée,<br/>proposer des métadonnées,<br/>esquisser le bilan F2"]
    E4["Notifier par courriel<br/>(invitation, échec, rappel, contact)"]
    E5["Convertir le rapport DOCX en PDF"]
    E6["Pré-remplir une publication<br/>depuis son DOI"]

    W --- E1 & E2
    L --- E3
    S --- E4
    G --- E5
    X --- E6
    E1 -. include .-> E4
```

### Cas d'utilisation par acteur

| Acteur | Principaux cas d'utilisation | Écrans |
|---|---|---|
| Visiteur | Parcourir le fil d'accueil, l'agenda et les compteurs. Consulter les membres (regroupés par catégorie), les axes, les publications (filtres, rangs Q1–Q4 / CORE, page de détail), les événements (iCal), les statistiques. Rechercher des documents, poser une question, contacter le laboratoire | `/`, `/chercheurs`, `/axes`, `/publications`, `/publications/[id]`, `/evenements`, `/statistiques`, `/recherche`, `/documents/[id]`, `/questions`, `/thematiques`, `/directeur`, `/contact` |
| Membre | Tout ce qui précède, plus les documents internes (marqués *Interne*). Gérer son mot de passe et sa 2FA | `/espace`, `/espace/profil` |
| Chercheur | Tableau de bord personnel (à faire, ses propres chiffres, campagne ouverte). Profil, publications (brouillon → soumise, import DOI, « La corriger »), encadrements, fiches d'activité, dépôt de PDF et vérification des métadonnées | `/espace/publications`, `/espace/encadrements`, `/espace/mes-fiches`, `/espace/documents` |
| Administrateur | Une seule file pour les publications, documents et fiches en attente, avec validation en lot. Membres, axes, événements, messages. Comptes chercheurs et membres. Suivi de la campagne (complétude, contrôles liés aux corrections) | `/espace/membres`, `/espace/axes`, `/espace/evenements`, `/espace/messages`, `/espace/comptes`, `/espace/rapports` |
| Super-administrateur | Étapes de la campagne (préparation → saisie → revue → clôture), F1/F2/F18, rapport final avec ou sans CIN, tous les comptes, paramètres du site (dont l'activation des questions-réponses), journal d'audit | `/espace/rapports/[annee]`, `/espace/parametres`, `/espace/journal` |

---

## Principaux flux de travail

### Modération des publications (Partie 1)

```mermaid
stateDiagram-v2
    [*] --> BROUILLON: le chercheur crée (ou importe un DOI)
    BROUILLON --> SOUMIS: « Enregistrer et soumettre »
    SOUMIS --> VALIDE: l'admin valide (à l'unité ou en lot)
    SOUMIS --> BROUILLON: l'admin rejette avec un motif
    VALIDE --> BROUILLON: auteur « La corriger » (refusé tant que la campagne de l'année est en revue)
    VALIDE --> VERROUILLE: campagne clôturée
    VERROUILLE --> VALIDE: campagne rouverte
    note right of VALIDE: publique sur le site (VALIDE et VERROUILLE)
```

Une saisie faite par un administrateur passe directement à `VALIDE`. Les chercheurs ne modifient que des brouillons ; une fiche verrouillée ne peut être modifiée par personne.

### Pipeline documentaire (Partie 3)

```mermaid
stateDiagram-v2
    [*] --> TELEVERSE: dépôt (PDF uniquement, ≤ 100 Mo, ≤ 20 fichiers, contrôle des doublons par SHA-256)
    TELEVERSE --> EN_TRAITEMENT: le worker prend le job
    EN_TRAITEMENT --> A_VERIFIER: EXTRACTION → METADONNEES → PASSAGES → VECTEURS
    EN_TRAITEMENT --> ECHEC: erreur d'extraction ou 3e échec (e-mail au déposant)
    A_VERIFIER --> PUBLIE: l'admin publie (visibilité, embargo facultatif)
    PUBLIE --> RETIRE: retiré (sort de l'index, notice conservée)
    RETIRE --> PUBLIE
    ECHEC --> EN_TRAITEMENT: relance du traitement
```

Niveaux de visibilité :

| Niveau | Qui voit quoi |
|---|---|
| `PUBLIC` | Tout le monde voit tout |
| `PUBLIC_RESUME` | Résumé seul ; le fichier et les passages ne sont jamais affichés |
| `INTERNE` | Membres connectés |
| `PRIVE` | Embargo ; levé automatiquement à sa date de fin |

### Campagne du rapport annuel (Partie 2)

```mermaid
stateDiagram-v2
    [*] --> PREPARATION: le super-admin crée la campagne de l'année
    PREPARATION --> SAISIE_OUVERTE: ouverture de la saisie (une seule campagne active à la fois)
    SAISIE_OUVERTE --> PREPARATION
    SAISIE_OUVERTE --> REVUE: saisie fermée, correction des contrôles bloquants
    REVUE --> SAISIE_OUVERTE
    REVUE --> CLOTUREE: plus aucun contrôle bloquant → fiches validées verrouillées
    CLOTUREE --> REVUE: réouverture (auditée, déverrouille)
    CLOTUREE --> [*]: rapport final généré (DOCX, PDF, XLSX, téléchargement signé)
```

Les contrôles avant génération portent notamment sur :
- **F1** : identité de la structure.
- **F2** : bilan, dont les chiffres sont comparés aux décomptes calculés.
- **CIN, établissement, corps A/B** : pour chaque membre.
- **F7** : auteur interne et indexation de chaque publication.
- **Fiches en attente**, doublons, **F18** : budget.
- **F13** : thèses.

Chaque contrôle renvoie à la page où le corriger. La commande `rappels_campagne` envoie un e-mail aux chercheurs 14 jours, 7 jours et 1 jour avant l'échéance.

### Recherche hybride (Partie 3)

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant W as web /recherche
    participant A as api SearchView
    participant DB as db (pg_search + pgvector)
    U->>W: requête + mode (hybride par défaut)
    W->>A: GET /api/search/?q=…&mode=hybrid
    A->>A: analyse de la requête (AND, OR, -, "phrase", trunc*, auteur:, annee:…)
    A->>A: search_scope(user): niveaux autorisés + ses propres documents
    A->>DB: BM25 avec le filtre de visibilité dans le même SQL
    A->>DB: similarité cosinus sur passages et documents, même périmètre
    A->>A: fusion RRF (k = 60), résultats faibles trouvés seulement par le sens en dernier
    A->>DB: facettes, extraits, journal des requêtes (sans utilisateur ni IP)
    A-->>W: résultats classés + « Pourquoi ce résultat ? » + experts proches
```

---

## Modèle du domaine

| App | Principales entités |
|---|---|
| `accounts` | `User` (connexion par e-mail, `role`, lien facultatif vers `Membre`, secret TOTP chiffré, codes de secours hachés) |
| `core` | `AuditLog` (ajout seul, imposé par un trigger Postgres), `SiteSettings`, fonctions partagées (`audit()`, `signed_url()`, `llm.chat()`), tableau de bord |
| `lab` | `Membre` (catégorie, grade, CIN chiffré + HMAC pour l'unicité), `Etablissement`, `AxeRecherche`, `Encadrement` (thèse / master, encadrants, soutenance) |
| `publications` | `Publication` (type, venue, rang, indexation, statut de validation), `PublicationAuteur` (ordonné, membre interne ou nom externe), `Venue`, `MotCle` |
| `events` | `Evenement` (texte riche assaini), `Photo`, `Intervenant` |
| `contact` | `ContactMessage` (champ piège, débit limité) |
| `documents` | `Document` (type, visibilité, embargo, statut, confiance de l'extraction), `DocumentFichier` (PDF versionnés), `DocumentAuteur`, `Passage` (fragments de texte + vecteur), `DocumentAxe`, `DocumentMotCle`, `TraitementJob`, `RequeteLog` |
| `reports` | `Campagne`, `StructureIdentite` (F1), `ResumeActivites` (F2), `LigneBudget` (F18), fiches `Brevet` (F10), `ObtentionVegetale` (F11), `Habilitation` (F12), `Convention` (F16), `Projet` (F17), `TableCorrespondance`, `GabaritRapport`, `RapportGenere`, `TelechargementRapport` |

```mermaid
erDiagram
    USER |o--o| MEMBRE : "est lié à"
    MEMBRE }o--o{ AXE_RECHERCHE : "appartient à"
    MEMBRE }o--|| ETABLISSEMENT : "travaille à"
    ENCADREMENT }o--|| MEMBRE : "étudiant"
    ENCADREMENT }o--o{ MEMBRE : "encadrants"
    PUBLICATION ||--|{ PUBLICATION_AUTEUR : "auteurs ordonnés"
    PUBLICATION_AUTEUR }o--o| MEMBRE : "auteur interne"
    PUBLICATION }o--o| VENUE : "publiée dans"
    DOCUMENT ||--|{ PASSAGE : "découpé en"
    DOCUMENT ||--o{ DOCUMENT_AUTEUR : "auteurs"
    DOCUMENT }o--o| PUBLICATION : "texte intégral de"
    CAMPAGNE ||--o{ RAPPORT_GENERE : "versions"
    USER ||--o{ AUDIT_LOG : "actions"
```

Les diagrammes de classes, les diagrammes de séquence et le dictionnaire de données complet se trouvent dans [`docs/livrables/rapport-conception.md`](docs/livrables/rapport-conception.md).

---

## Moteur de recherche et IA locale

| Fonction | Fonctionnement |
|---|---|
| Recherche lexicale | BM25 de `pg_search` avec pondération par champ, neutralisation des accents et mots vides. Repli sur OR, puis sur une correspondance floue. Prend en charge les opérateurs et les champs `auteur:` / `annee:` / `type:` / `axe:` / `langue:` |
| Recherche sémantique | Vecteurs `multilingual-e5-small` des passages et du couple titre + résumé dans `pgvector`, cosinus ≥ `SEARCH_SEMANTIC_MIN_SIM` (0.82) |
| Hybride (par défaut) | Fusion par rangs réciproques (RRF). Les résultats trouvés seulement par le sens et sous `SEARCH_HYBRID_EXTRA_MIN_SIM` (0.84) sont conservés, mais placés après les correspondances de mots |
| Explications | « Pourquoi ce résultat ? » montre les termes trouvés, les rangs lexical et sémantique, la similarité et la part de chacun dans le score |
| Facettes, documents similaires, « Vouliez-vous dire », carte thématique | Calculés dans le périmètre de visibilité de l'utilisateur |
| Recherche d'experts | Chercheurs classés selon leur document le plus proche. Un document privé ne révèle jamais son auteur |
| Quasi-doublons | Similarité des embeddings, affichée uniquement pour les documents que le vérificateur peut voir |
| Enrichissement | Résumé extractif, mots-clés, axes suggérés (`apps/documents/enrichment.py`) |
| Questions-réponses citées (`/questions`) | Récupère uniquement des passages de documents `PUBLIC`, puis le modèle local répond avec des citations `[n]`. Sans modèle, les passages sont affichés tels quels |
| Propositions de métadonnées | Le modèle lit la page 1. Les valeurs qui ne figurent pas sur la page sont écartées ; seules les valeurs différentes sont proposées à la vérification |
| Brouillon du bilan du rapport | Le modèle rédige un brouillon de F2, conservé uniquement si ses chiffres correspondent aux décomptes calculés |

Toutes les étapes de NLP s'exécutent localement : aucun texte de document ne quitte le serveur. Options d'activation : `EMBEDDINGS_ENABLED`, `AUTO_SUMMARY_ENABLED`, `AUTO_KEYWORDS_ENABLED`, `AXE_SUGGESTION_ENABLED`, et `qa_active` dans les paramètres du site.

Évaluation (corpus synthétique de 15 PDF, 36 requêtes, pertinence graduée), mode hybride : **nDCG@10 = 0,929**. La méthode et les limites sont décrites dans [`docs/EVALUATION.md`](docs/EVALUATION.md) ; pour reproduire la mesure, utilisez `eval/run_eval.py`.

---

## Sécurité

| Domaine | Mesure |
|---|---|
| Authentification | Sessions Django uniquement (`HttpOnly`, `SameSite=Lax`, 8 h) + jeton CSRF à chaque écriture. Double authentification TOTP facultative avec QR code et 8 codes de secours à usage unique. Téléphone perdu : `manage.py desactiver_2fa <email>`. La connexion à l'admin Django ne permet pas de contourner la 2FA |
| Mots de passe | Validateurs et hachage de Django. Changement en autonomie pour tous les rôles ; réinitialisation par lien envoyé par e-mail |
| Limites de débit | Connexion, réinitialisation du mot de passe, 2FA, changement de mot de passe : 10/min. Contact : 5/min + champ piège. Import DOI et propositions de métadonnées également limités |
| CIN (carte d'identité nationale) | Chiffré avec Fernet (`CIN_ENCRYPTION_KEY`) + HMAC pour l'unicité. Défini uniquement via `Membre.set_cin()`, jamais présent dans les serializers publics, masqué dans l'admin et le journal d'audit. Les rapports **avec** CIN sont chiffrés sur disque et réservés au super-administrateur |
| Fichiers privés | Hors de portée de Caddy. Servis par une vue Django après contrôle des permissions, via un lien signé valable 10 minutes et lié à l'utilisateur demandeur |
| Visibilité des documents | Un seul jeu de règles (`apps/documents/access.py`), appliqué dans le même SQL que le classement BM25 et la recherche vectorielle |
| Propriété | Un chercheur ne voit que ce qu'il a créé ou ce dont il est auteur. Pour un compte sans fiche membre liée, le filtre par auteur ne renvoie aucun résultat (`own_publications_q`) |
| Audit | Actions critiques journalisées via `audit()` ; un trigger Postgres rend `core_auditlog` accessible en ajout seul |
| Dépôts de fichiers | Contrôle de la signature PDF, limites de taille et de nombre, traversée de chemin refusée. Texte riche assaini par une liste blanche de balises |
| Secrets | `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `CIN_ENCRYPTION_KEY` sont obligatoires et lus depuis `.env` (ignoré par git). `db` et `mail` écoutent uniquement sur `127.0.0.1` |

---

## API

Swagger UI : http://localhost/api/docs/ · Schéma OpenAPI : `/api/schema/` (versionné dans `backend/schema.yml`).

| Préfixe | Contenu |
|---|---|
| `/api/auth/` | `csrf`, `login`, `logout`, `me`, `mot-de-passe` (changement), `2fa/configurer`, `2fa/activer`, `2fa/desactiver`, `password-reset` |
| `/api/membres/`, `/api/axes/`, `/api/etablissements/`, `/api/publications/`, `/api/venues/`, `/api/evenements/` | Points d'accès publics en lecture (export BibTeX/CSV, iCal) |
| `/api/stats/`, `/api/statistiques/`, `/api/actualites/` (+ `rss/`), `/api/directeur/`, `/api/parametres/` | Compteurs de l'accueil, statistiques, fil d'actualités, directeur, paramètres publics |
| `/api/gestion/` | Back-office : `tableau-de-bord`, `membres`, `encadrements`, `axes`, `etablissements`, `comptes`, `publications` (`soumettre`, `valider`, `rejeter`, `corriger`, `doi`), `venues`, `journal`, `moi/membre`, paramètres |
| `/api/documents/`, `/api/search/` (`suggest`, `experts`, `ask`), `/api/themes/` | Partie 3 : dépôt, vérification, publication, recherche, questions-réponses |
| `/api/report/` | Partie 2 : `campagnes` (+ `statut`), `identite`, `<annee>/resume`, `budget`, `summary`, `checks`, `preview`, `completude`, `generate`, `versions`, `fiches/*`, `files/<id>/download`, `me/activity` |
| `/api/contact/` | Formulaire de contact (POST public) et messages (admin) |
| `/api/files/<token>/` | Téléchargement signé d'un fichier privé |

Les types du frontend sont générés : lancez `make schema` après tout changement de serializer ou d'URL.

---

## Documentation

Livrables, en français :

| Fichier | Contenu |
|---|---|
| [`docs/livrables/rapport-conception.md`](docs/livrables/rapport-conception.md) | Architecture, UML (cas d'utilisation, classes, séquences), dictionnaire de données, conception de la sécurité, captures d'écran |
| [`docs/livrables/diagrammes/cas-utilisation.puml`](docs/livrables/diagrammes/cas-utilisation.puml) | Diagramme de cas d'utilisation (PlantUML) |
| [`docs/livrables/guide-installation.md`](docs/livrables/guide-installation.md) | Guide d'installation |
| [`docs/livrables/guide-visiteur.md`](docs/livrables/guide-visiteur.md) | Guide du visiteur |
| [`docs/livrables/guide-chercheur.md`](docs/livrables/guide-chercheur.md) | Guide du chercheur |
| [`docs/livrables/guide-administrateur.md`](docs/livrables/guide-administrateur.md) | Guide de l'administrateur |
| [`docs/livrables/rapport-tests.md`](docs/livrables/rapport-tests.md) | Rapport de tests |
| [`docs/EVALUATION.md`](docs/EVALUATION.md) | Évaluation de la recherche |
| [`PRODUCT.md`](PRODUCT.md), [`DESIGN.md`](DESIGN.md) | Contexte produit et système de design |

---

## Règles

- **Ne versionnez jamais de vraies données personnelles.** Le rapport d'activité 2025 contient des numéros de CIN. Les données de test doivent être fictives ou anonymisées.
- **Aucun secret dans git.** Utilisez `.env`, qui est ignoré par git.
- **Les textes de l'interface vont dans `frontend/messages/fr/*`.** Les couleurs viennent uniquement des tokens de `app/globals.css`, jamais de valeurs hexadécimales dans les composants.
- **Après toute modification d'un serializer ou d'un endpoint, lancez `make schema`.** Versionnez les fichiers régénérés.
- **L'autorisation se fait dans Django, pas dans le frontend.** Chaque endpoint d'écriture exige une classe de permission explicite. Par défaut, tout le monde peut lire et seuls les administrateurs peuvent écrire.
