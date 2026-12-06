# Guide d'installation — Plateforme LIMTIC

Ce guide explique comment lancer la plateforme en local avec Docker, charger les données de démonstration, lancer les tests et l'évaluation du moteur de recherche.

---

## 1. Prérequis

- Docker avec Docker Compose. C'est tout ce qu'il faut pour **lancer** l'application.
- `make` (facultatif : chaque commande `make` a son équivalent `docker compose` ci-dessous).
- Pour les **tests** et l'**évaluation** seulement : `uv` (Python) et Node.js avec `npm`.

---

## 2. Lancer l'application

Depuis la racine du dépôt :

1. Copiez le fichier d'environnement :
   ```bash
   cp .env.example .env
   ```
2. Construisez et démarrez tous les services :
   ```bash
   docker compose up -d --build
   ```
   (équivalent : `make up`). Le premier lancement prend plusieurs minutes : l'image du backend (`api` et `worker`) embarque le modèle d'embeddings `intfloat/multilingual-e5-small`, téléchargé une seule fois à la construction (environ 500 Mo).
3. Chargez les données de démonstration (fausses données) :
   ```bash
   make seed
   ```
   Cette commande lance `python manage.py seed` (axes, membres, publications, comptes de démonstration), puis `python manage.py seed_documents` (corpus de PDF générés, traités et publiés).
   Sans `make` :
   ```bash
   docker compose exec api python manage.py seed
   docker compose exec api python manage.py seed_documents
   ```
4. Ouvrez le site : http://localhost

### Adresses utiles

| Adresse | Contenu |
|---|---|
| http://localhost | site public et back-office (`/espace`) |
| http://localhost/api/docs/ | documentation de l'API (Swagger UI) |
| http://localhost/django-admin/ | administration Django (données brutes, super-administrateur) |
| http://localhost:8025 | Mailpit : boîte de réception des e-mails envoyés par l'application |

### Comptes de démonstration

| Rôle | E-mail | Mot de passe |
|---|---|---|
| Super-administrateur | `admin@limtic.local` | valeur de `SEED_PASSWORD` |
| Chercheur | `chercheur@limtic.local` | valeur de `SEED_PASSWORD` |

Avec le fichier `.env.example` fourni, `SEED_PASSWORD` vaut `limtic-dev-password`. Ces identifiants sont fictifs et réservés au développement. Les comptes administrateur et membre se créent ensuite depuis **Comptes** (`/espace/comptes`) : le super-administrateur invite n'importe quel rôle, un administrateur invite des chercheurs et des membres.

### Services Docker

| Service | Rôle |
|---|---|
| `proxy` | Caddy, point d'entrée unique sur le port 80 |
| `web` | frontend Next.js |
| `api` | backend Django ; applique les migrations au démarrage |
| `worker` | traitement des PDF déposés (extraction, passages, vecteurs) et levée automatique des embargos |
| `db` | PostgreSQL 18 (ParadeDB, avec `pg_search` et `pgvector`) |
| `gotenberg` | conversion DOCX vers PDF pour le rapport annuel |
| `mail` | Mailpit (serveur SMTP de test) |
| `llm` | optionnel (profil `llm`) : Ollama, modèle de langue local des questions-réponses |

Le service `llm` ne démarre qu'avec son profil. La première fois, téléchargez le modèle (~1 Go ; l'image Ollama pèse ~8,6 Go) :

```bash
docker compose --profile llm up -d
docker compose exec llm ollama pull qwen2.5:1.5b-instruct
```

Activez ensuite la fonction dans **Paramètres du site** (super-administrateur). L'assistant apparaît alors sur la page `/questions` et, pour les utilisateurs connectés, dans une bulle « Questions » en bas à droite de chaque page. Sans ce service, les questions-réponses affichent seulement les passages trouvés, et « Générer depuis le document » reprend les phrases clés du document. Variables : `LLM_URL` (vide = désactivé), `LLM_MODEL`, `LLM_TIMEOUT`, `QA_MIN_SIM`.

---

## 3. Variables d'environnement (`.env`)

| Variable | Valeur dans `.env.example` | Rôle |
|---|---|---|
| `DJANGO_SECRET_KEY` | `change-me-dev-only-secret-key-please` | clé secrète Django (obligatoire) |
| `DJANGO_DEBUG` | `false` | mode debug de Django |
| `POSTGRES_PASSWORD` | `limtic-dev-db` | mot de passe de la base (obligatoire) |
| `CIN_ENCRYPTION_KEY` | clé de développement | clé Fernet qui chiffre les numéros CIN (obligatoire) |
| `SEED_ADMIN_EMAIL` | `admin@limtic.local` | e-mail du super-administrateur de démonstration |
| `SEED_CHERCHEUR_EMAIL` | `chercheur@limtic.local` | e-mail du chercheur de démonstration |
| `SEED_PASSWORD` | `limtic-dev-password` | mot de passe des deux comptes de démonstration |
| `HTTP_PORT` | `80` | port du site sur la machine |
| `DB_PORT` | `5433` | port de la base sur la machine (127.0.0.1) |

Variables facultatives :
- `SITE_URL` : adresse publique utilisée dans les liens des e-mails (défaut `http://localhost`) ;
- `GOTENBERG_URL` : fixée par Compose au service `gotenberg`. Vide, la génération PDF du rapport est ignorée (DOCX et ZIP restent produits) ;
- `EMBEDDINGS_ENABLED` : active le calcul des vecteurs (défaut `true`). Sans vecteurs, seule la recherche lexicale donne des résultats ;
- `EMBEDDING_MODEL` : modèle sentence-transformers (défaut `intfloat/multilingual-e5-small`). Le modèle tourne localement ; aucun texte ne sort du serveur ;
- `SEARCH_DEFAULT_MODE` : mode de recherche par défaut de l'API, `lexical`, `semantic` ou `hybrid` (défaut `hybrid`) ;
- `SEARCH_SEMANTIC_MIN_SIM` : similarité minimale pour qu'un document soit retenu en recherche sémantique (défaut `0.82`, calibré avec `eval/`) ;
- `SEARCH_HYBRID_EXTRA_MIN_SIM` : en mode hybride, un résultat trouvé seulement par le sens et sous ce seuil est classé après les résultats par mots, sous « Résultats apparentés » (défaut `0.84`) ;
- `DUPLICATE_MIN_SIM` : similarité minimale (titre et résumé) pour signaler un quasi-doublon à la vérification (défaut `0.95`) ;
- `CROSSREF_URL` : API utilisée par l'import par DOI (défaut `https://api.crossref.org`). Seul le DOI est envoyé ;
- `LLM_URL` : modèle de langue local (profil Compose `llm`). Il sert aux questions-réponses, aux propositions de métadonnées, aux résumés générés depuis un document et au brouillon du bilan F2. Sans modèle, ces fonctions reviennent à leur comportement sans IA.

### Désactiver la double authentification d'un compte

Si un utilisateur perd son téléphone :

```bash
docker compose exec api python manage.py desactiver_2fa utilisateur@exemple.tn
```

L'action est inscrite au journal d'audit. L'utilisateur peut aussi se connecter avec l'un de ses **codes de secours** (affichés une seule fois à l'activation), puis désactiver la double authentification depuis **Mon profil**.

### Remplacer les textes de démonstration

Les premières versions des données de démonstration contenaient des phrases aléatoires (biographies, mot du directeur, résumés, descriptions d'événements). Pour les remplacer par des textes lisibles sans toucher au reste :

```bash
docker compose exec api python manage.py seed --refresh-texts
```

### Recalculer les vecteurs

Après un changement de modèle, ou pour des documents déposés avant l'activation des vecteurs :

```bash
docker compose exec api python manage.py reindex_vectors        # documents sans vecteurs
docker compose exec api python manage.py reindex_vectors --all  # tous les documents
```

La commande met l'étape **Vecteurs et enrichissement** en file d'attente. Le service `worker` la traite.

Pour générer une vraie clé CIN :
```bash
python3 -c "import base64,os;print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
```

Ne versionnez jamais le fichier `.env`.

---

## 4. Lancer les tests

### Tests backend (pytest)

1. Démarrez la base :
   ```bash
   docker compose up -d db
   ```
2. Lancez les tests :
   ```bash
   make test-back
   ```
   Équivalent :
   ```bash
   cd backend && POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db uv run pytest -q
   ```

Le test `backend/tests/test_documents_leak.py` est bloquant : il vérifie qu'aucun document privé, interne ou « résumé seul » ne fuit vers un visiteur anonyme.

### Tests frontend

1. Installez les dépendances (une fois) :
   ```bash
   cd frontend && npm install
   ```
2. Lancez lint, vérification de types et build de production :
   ```bash
   make test-front
   ```

`make test` lance les deux.

---

## 5. Évaluation du moteur de recherche

Le script `eval/run_eval.py` mesure la qualité de la recherche : nDCG@10 et P@10, par mode, par langue de requête et par catégorie.

Fichiers :
- `eval/corpus.csv` : le corpus de démonstration (PDF générés) ;
- `eval/queries.csv` : les requêtes de test ;
- `eval/qrels.csv` : les jugements de pertinence (2 = très pertinent, 1 = pertinent).

Étapes :
1. Démarrez la pile et chargez les données (section 2). Le corpus doit être chargé par `seed_documents`.
2. Lancez le script depuis `backend/` :
   ```bash
   cd backend
   POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db uv run python ../eval/run_eval.py
   ```
3. Pour le détail par requête (analyse d'erreurs), ajoutez `--details` :
   ```bash
   POSTGRES_PORT=5433 POSTGRES_PASSWORD=limtic-dev-db uv run python ../eval/run_eval.py --details
   ```

Le script affiche des tableaux Markdown. Il mesure les configurations `lexical-AND`, `+OR-fallback`, `+fuzzy`, `semantic` et `hybrid`. Les modes `semantic` et `hybrid` chargent le modèle d'embeddings localement. Les résultats commentés sont dans `docs/EVALUATION.md`.

---

## 6. Commandes utiles

| Commande | Effet |
|---|---|
| `make logs` | suivre les journaux de tous les services |
| `make shell` | shell Django dans le conteneur `api` |
| `make reset` | supprimer les données du laboratoire et les recharger (`seed --reset`) |
| `make schema` | régénérer `backend/schema.yml` et `frontend/lib/api/schema.d.ts` après un changement d'API |
| `make down` | arrêter les services |
| `docker compose exec api python manage.py reindex_vectors [--all]` | recalculer les vecteurs des documents |
| `docker compose exec api python manage.py rappels_campagne` | envoyer les rappels d'échéance du rapport annuel (à lancer chaque jour) |

---

## 7. Dépannage

| Problème | Solution |
|---|---|
| Le port 80 est déjà utilisé | Mettez `HTTP_PORT=8080` dans `.env`, relancez `docker compose up -d`, puis ouvrez http://localhost:8080 |
| `docker compose up` échoue avec « set … in .env » | Le fichier `.env` manque ou est incomplet : refaites `cp .env.example .env` |
| Le site ne répond pas juste après le démarrage | Le service `api` attend la base et applique les migrations. Attendez, puis vérifiez avec `docker compose ps` et `docker compose logs api` |
| Les PDF restent « Téléversé » ou « En traitement » | Vérifiez le worker : `docker compose logs worker`. Relancez-le avec `docker compose restart worker` |
| Un document est en « Échec » | Ouvrez-le dans **Documents** > **Vérifier**, lisez le message d'erreur, puis cliquez sur **Relancer le traitement** |
| Aucun e-mail reçu (invitation, mot de passe oublié) | Les e-mails ne partent pas sur Internet en développement. Ouvrez Mailpit : http://localhost:8025 |
| La recherche sémantique ou « Documents similaires » ne renvoie rien | Vérifiez `EMBEDDINGS_ENABLED`, puis lancez `docker compose exec api python manage.py reindex_vectors` |
| Pas de PDF dans les versions du rapport | Vérifiez que le service `gotenberg` tourne : `docker compose ps gotenberg` |
| `make test-back` ne se connecte pas à la base | Lancez d'abord `docker compose up -d db`. La base écoute sur le port 5433 de la machine |
| Connexion impossible avec les comptes de démonstration | Vérifiez que `make seed` a été lancé, et utilisez la valeur `SEED_PASSWORD` du fichier `.env` |
| Tout réinitialiser | `docker compose down -v` (supprime la base et les fichiers déposés), puis `docker compose up -d --build`, puis `make seed` |
