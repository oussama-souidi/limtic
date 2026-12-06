# Rapport de tests — plateforme LIMTIC

Date : 2026-12-06. Toutes les données de test sont fictives ou anonymisées. Aucun document réel du laboratoire n'est dans le dépôt.

## 1. Comment reproduire

```bash
docker compose up -d db              # Postgres 18 + pg_search + pgvector
make test-back                       # pytest (backend)
make test-front                      # eslint + tsc + next build
cd backend && uv run python ../eval/run_eval.py --details   # métriques du moteur (après make seed)
```

Les tests backend tournent sur une vraie base PostgreSQL (ParadeDB), pas sur SQLite : la recherche BM25, les colonnes pgvector et le déclencheur du journal d'audit sont donc testés pour de vrai. Le modèle d'embeddings est remplacé dans les tests par un vecteur « sac de mots » déterministe (`EMBEDDING_MODEL=hash`) : aucun téléchargement, même requêtes SQL.

## 2. Résultats globaux

| Suite | Résultat |
|---|---|
| pytest backend | **140 tests, 140 réussis, 0 échec** (≈ 47 s) |
| ESLint | 0 erreur |
| TypeScript (`tsc --noEmit`) | 0 erreur |
| `next build` (production) | réussi |
| Ruff (lint Python) | 0 erreur |

## 3. Détail par fichier

| Fichier | Tests | Ce qui est vérifié |
|---|---|---|
| `test_foundation.py` | 9 | CIN chiffré et absent de l'API publique ; format CIN ; seules les publications validées (ou verrouillées) sont publiques ; écriture anonyme refusée ; connexion session + CSRF ; masquage des champs sensibles dans l'audit ; liens signés (falsifié → 404, expiré) ; **journal d'audit en ajout seul** (UPDATE/DELETE refusés par un déclencheur SQL) ; **lien de téléchargement lié au demandeur** (anonyme et autre utilisateur → 403). |
| `test_gestion.py` | 16 | Création de membre avec CIN masqué et audité ; un chercheur ne peut pas administrer les membres ; modification de son propre profil sans pouvoir changer son grade ; import CSV avec erreurs ligne par ligne ; invitation et réinitialisation du mot de passe ; compte désactivé → accès coupé immédiatement ; workflow des publications ; auteur interne obligatoire ; export BibTeX et CSV ; page directeur et détail d'axe ; la page paramètres affiche le serveur SMTP (configuration `MAILERS`), **absent de l'API publique** ; **thèse au-delà de 3 ans signalée** (tableau de bord de l'admin et de l'encadrant, liste des encadrements) ; **co-auteurs** d'un membre comptés sur les seules publications validées ; **tableau de bord** : une seule file « À traiter » (publications, documents, fiches) avec liens, sans connexions ni téléchargements dans les dernières modifications, éléments personnels du chercheur ; **un admin invite des chercheurs et des membres** mais ne peut ni créer un admin, ni voir les comptes admin, ni supprimer un compte ; **compte sans fiche membre** : ne voit aucune publication d'autrui (auteurs externes) ni aucun encadrement, ne peut pas « corriger » une publication validée d'un autre ; une publication validée repassée en brouillon par son auteur (« La corriger »). |
| `test_reports.py` | 19 | Partie 2 : synthèse calculée à partir des fiches ; contrôles bloquants puis levés ; clôture → verrouillage + génération finale ; version provisoire avec filigrane et sans CIN ; lien expiré refusé ; budget et workflow des fiches (brouillon → soumis → validé), **lecture des campagnes par un chercheur sans droit de modification** ; rappels d'échéance ; **Annexe E** ; import avec lignes erronées ; fiche d'activité personnelle ; **réutilisation automatique (§15.5)** : soutenance → fiche de thèse pré-remplie, chef du LR = directeur par défaut, thématiques F2 = axes actifs ; **brouillon du bilan F2 par le modèle local** : les chiffres cités sont comparés aux chiffres calculés, sinon retour à la proposition fixe (chiffre faux, chiffre inventé, chiffre repris pour un autre objet, chiffre en lettres sur un objet compté, texte trop long, modèle absent) ; aucun nom de membre dans le prompt ; rien n'est enregistré ; chaque contrôle renvoie le lien de la page où le corriger ; **une seule campagne active à la fois** (ouverture de la saisie refusée tant qu'une autre est ouverte ou en revue). |
| `test_documents_pipeline.py` | 9 | Téléversement réservé aux rôles autorisés ; contrôle du type réel (octets magiques) et de la taille ; pipeline complet (texte, métadonnées, passages, vecteurs) ; ordre de lecture sur deux colonnes ; PDF protégé ou corrompu → message clair ; nouvelle tentative puis reprise à l'étape échouée ; levée automatique de l'embargo ; vérification (la réponse renvoie les mots-clés et axes à jour), publication, retrait, téléchargement. |
| `test_documents_search.py` | 14 | Opérateurs (ET, OU, SAUF, "expression", troncature*, champ:valeur) ; utilisation effective de l'index BM25 (plan EXPLAIN) ; pondération des champs ; accents et fautes de frappe ; extrait avec page et surlignage ; échappement HTML ; facettes et pagination ; journal des requêtes sans identité ; suggestions et « Vouliez-vous dire » ; thématiques ; mots vides et repli OU. |
| `test_documents_nlp.py` | 10 | Recherche hybride (fusion RRF) et « Pourquoi ce résultat ? » ; recherche sémantique qui respecte SAUF et le seuil de similarité ; passage le plus proche (avec page), jamais pour un document « résumé seul » ; documents similaires par vecteurs, filtrés par visibilité ; résumé extractif, mots-clés automatiques et axe suggéré (non validé) ; repli lexical quand le NLP est désactivé ; en hybride, les résultats trouvés seulement par le sens et trop éloignés sont classés après les résultats par mots et marqués « apparentés ». |
| `test_documents_arxiv.py` | 7 | Pipeline complet sur six vrais articles arXiv (CC BY 4.0) : titre, premier auteur, nombre de pages, langue, résumé, passages ; le tampon arXiv vertical n'est jamais pris pour le titre ; page de garde sans titre → confiance non verte ; mots-clés et DOI d'auteur. Ces fichiers ont révélé deux défauts, corrigés : le tampon arXiv pris pour titre, et des octets NUL refusés par PostgreSQL. |
| `test_documents_qa.py` | 12 | Questions-réponses (§26.7) : désactivées par défaut ; réponse citée avec l'avertissement ; **aucun texte Privé, Interne, « résumé seul », non publié ou en embargo n'atteint le modèle** (test bloquant, vérifié en retirant le filtre) ; refus sans passage assez proche ; refus si le modèle répond « je ne sais pas » ; retour aux passages si le modèle est absent ou ne cite aucune source valide ; question validée ; aucun appel réseau sans `LLM_URL` ; **conversation** : une question de suite est cherchée avec la question précédente et le modèle reçoit les questions précédentes (pas les anciennes réponses) ; historique borné (10 échanges au plus, 3 transmis au modèle). Le modèle est simulé. |
| `test_actualites.py` | 5 | Fil d'actualités de l'accueil : quatre sources mêlées et triées par date, brouillons, documents privés et événements futurs exclus ; compteur des projets en cours (validés, commencés, non terminés) ; **page Statistiques** (publications validées seulement, dix années listées) ; **flux RSS** sans brouillon ; **agenda iCalendar** conforme RFC 5545 (échappement, lignes de 75 octets au plus, UID, événements anciens exclus) et export d'un seul événement. |
| `test_documents_experts.py` | 5 | **Recherche d'experts** : membres classés selon leur document le plus proche ; **un document Privé, Interne ou non publié ne révèle jamais son auteur à un visiteur** (test bloquant, avec un témoin public qui prouve que la requête trouve bien le sujet) ; membres partis masqués ; **quasi-doublons** (titre et résumé presque identiques) signalés seulement parmi les documents visibles par le vérificateur ; **les doublons par fichier, DOI ou titre ne montrent jamais le titre d'un document privé d'un autre membre**. |
| `test_doi_import.py` | 5 | **Import par DOI** (Crossref simulé, aucun appel réseau) : brouillon rempli (titre, année, type, revue retrouvée par ISSN, auteurs rapprochés des membres), rien n'est enregistré ; User-Agent sans adresse e-mail ; DOI déjà présent signalé ; DOI inconnu ou Crossref injoignable → message sur le champ ; format invalide et accès anonyme refusés. |
| `test_documents_summary.py` | 4 | **Résumé généré depuis le document** : les phrases du modèle qui citent un chiffre absent du document sont retirées ; sans modèle, résumé extractif (phrases reprises telles quelles, dans la langue du document) ; rien n'est enregistré ; réservé aux personnes qui peuvent modifier le document ; depuis une publication, le document lié est utilisé (404 sans document). |
| `test_documents_llm_metadata.py` | 6 | **Propositions de métadonnées par le modèle local** : seules les valeurs écrites en première page sont gardées (titre, auteurs, année, DOI) ; valeurs inventées supprimées ; modèle absent ou réponse illisible gérés ; réservé aux personnes qui peuvent modifier le document ; rien n'est enregistré ; appels au modèle limités à 6 par minute. |
| `test_totp.py` | 8 | **Double authentification** : vecteurs de la RFC 6238 ; activation seulement après un code valide ; secret chiffré en base ; connexion en deux étapes (pas de session sans code) ; **un code ne sert qu'une fois** ; désactivation exigeant un code actuel ; commande de secours `desactiver_2fa` ; **le formulaire de connexion de l'admin Django renvoie vers la connexion du site**, sans ouvrir de session ; **QR code** fourni à la configuration ; **8 codes de secours** stockés hachés, chacun utilisable une seule fois ; **changement de mot de passe** (ancien mot de passe vérifié, règles de robustesse, session conservée). |
| `test_documents_leak.py` | 6 | **Test de fuite bloquant** (voir § 5), dans les 3 modes de recherche. |
| `test_events.py` | 1 | CRUD des événements, galerie, nettoyage du HTML (XSS). |
| `test_contact.py` | 4 | Message enregistré et envoyé par courriel ; champ piège anti-robots ; limite de fréquence ; lecture réservée aux admins. |

## 4. Recette Partie 2 — Annexe E

`test_annexe_e_import_reproduces_2025_totals` importe un jeu **anonymisé** construit à partir de la structure du rapport 2025 (`backend/apps/reports/fixtures/annexe_e/*.csv`, généré par `make_annexe_e.py` : noms et CIN inventés). Il vérifie que la synthèse calculée reproduit les totaux attendus de l'Annexe E. Résultat : **réussi**.

`test_checks_block_then_pass` vérifie que les contrôles bloquants du §15.3 empêchent la clôture, puis la laissent passer une fois corrigés.

`test_close_locks_records_and_final_generation` vérifie la suite du scénario :
- la clôture verrouille les publications de l'année ;
- la version finale DOCX contient les bons totaux et les CIN ;
- un admin simple ne voit ni ne télécharge la version avec CIN ;
- le lien de téléchargement est réservé au demandeur ;
- le fichier est chiffré au repos, et son SHA-256 (calculé sur le clair) ne change pas si un membre est modifié après la clôture.

## 5. Confidentialité (Partie 3, §23.3)

Le test de fuite place un jeton unique dans des documents privés, internes et en brouillon, et dans le corps d'un document « résumé seul ». Il interroge ensuite, en anonyme, toutes les voies de lecture : résultats, compteurs, facettes, extraits, recherche approchée, suggestions, « Vouliez-vous dire », thématiques, liste, documents similaires, fiche et téléchargement. Il le fait dans les modes **lexical, sémantique et hybride**.

Résultat : **0 fuite**. Un membre connecté voit les documents internes mais jamais les privés ; l'auteur et l'admin voient les privés ; les brouillons ne sont jamais indexés.

## 6. Évaluation du moteur de recherche (§31)

Détail complet : `docs/EVALUATION.md`. Corpus de démonstration : 15 PDF générés, 36 requêtes (FR/EN), jugements gradués.

| Configuration | nDCG@10 |
|---|---|
| Lexical (BM25, ET strict) | 0,508 |
| + repli OU | 0,766 |
| + tolérance aux fautes | 0,849 |
| Sémantique seul (e5 multilingue, local) | 0,924 |
| **Hybride (par défaut)** | **0,929** |

Requêtes inter-langues (FR → EN) : 0,778 en lexical, 0,937 en hybride. Temps de réponse : médiane 19 ms, p95 39 ms (mesure en processus).

**Limites** : corpus synthétique de 15 documents (le cahier demande ≥ 100 documents réels et 2 annotateurs) ; seuil de similarité calibré sur les mêmes requêtes que celles rapportées. P@10 n'est pas comparable au seuil de 0,60 car la plupart des requêtes n'ont qu'un document pertinent.

## 7. Vérifications manuelles

- Pile Docker reconstruite (`docker compose up -d --build`), puis `reindex_vectors` : les 15 documents de démonstration ont leurs vecteurs.
- Navigateur : recherche hybride sur `/recherche` avec « Pourquoi ce résultat ? ».
- API en tant que chercheur de démonstration : lecture de la campagne ouverte et des fiches (`/api/report/campagnes/`, `/api/report/fiches/projets/`) ; export BibTeX filtré.
- Revue UX des quatre rôles à 1920×1080 (visiteur, membre, chercheur, admin) : 48 constats, tous corrigés et revérifiés à l'écran (`docs/UX-REVIEW.md`).
- Assistant de questions (bulle flottante) avec le modèle local réel, en tant que chercheur : question initiale (méthode de segmentation des gliomes, citée), question de suite « Quelle fonction de perte est utilisée pour l'entraîner ? » (comprise, réponse Dice loss citée), changement de sujet (parole arabe, document correct), question hors sujet (refus). **Trois défauts trouvés et corrigés** : plantage de la bulle à l'envoi (effet React qui renvoyait une promesse), changement de sujet refusé (recherche fusionnée : question seule + question avec contexte), faits d'une ancienne réponse recopiés (seules les questions précédentes sont désormais transmises). La bulle est absente pour un visiteur et après déconnexion.
- Bouton « Générer depuis le document » sur la page de vérification, avec le modèle local : résumé français cohérent, non enregistré.
- À refaire avant la soutenance : installation complète sur une base vide (`docker compose down -v && docker compose up -d --build && make seed`).

## 8. Scénario de bout en bout — Annexe G

Joué le 2026-12-06 sur la pile Docker en marche, par l'API publique (comme le navigateur), avec une thèse **synthétique** générée pour l'occasion (11 pages, résumé FR, abstract EN, 8 mots-clés, bibliographie, en-tête répété). Aucun document réel.

| Étape | Résultat |
|---|---|
| 1. Un admin téléverse la thèse, visibilité « Privé » | Réussi : document créé, visibilité `PRIVE`. |
| 2. Contrôles et traitement asynchrone | Réussi : un faux PDF est refusé ; le second dépôt du même fichier est signalé comme doublon ; statut `TELEVERSE` puis traitement par le worker. Pas d'antivirus (ClamAV hors périmètre, voir PLAN). |
| 3. Extraction, langue | Réussi : texte extrait page par page, langue détectée `fr`. |
| 4. Résumé, abstract, mots-clés, auteurs, axes | Réussi : résumé FR et abstract EN repérés ; 8 mots-clés ; le doctorant rapproché de sa fiche membre ; deux axes proposés avec un score (0,84 et 0,83), non validés. |
| 5. Passages, vecteurs, « À vérifier », courriel | Réussi en 9 s : les 4 étapes du pipeline terminées, statut `A_VERIFIER`, courriel « Document prêt à vérifier » reçu dans Mailpit. |
| 6. Vérification par l'admin | Réussi : titre corrigé, mot-clé ajouté, axe « Intelligence artificielle » validé, « Public – résumé seul » pendant 12 mois puis « Public », attestation de droits cochée. **Défaut trouvé et corrigé :** la réponse de l'enregistrement renvoyait les anciens mots-clés et axes (test ajouté). |
| 7. Publication, indexation en moins d'une minute | Réussi : trouvé par la recherche 0,2 s après la publication. |
| 8. Recherche d'un visiteur | Réussi : « allocation dynamique des ressources dans le cloud » → la thèse au 1er rang (mode hybride), extrait surligné ; téléchargement du PDF refusé (403). **Écart voulu :** l'extrait vient du résumé, sans numéro de page, car un document « résumé seul » ne montre jamais son texte intégral (§23.3, test de fuite). |
| 9. Fiche et documents similaires | Réussi : titre corrigé et résumé affichés ; 5 documents similaires. |
| 10. Fin de l'embargo | Réussi : avec une date de fin passée, la visibilité devient « Public » et le visiteur télécharge le PDF par un lien signé. |

Le script du scénario n'est pas dans le dépôt (il lit les identifiants de démonstration du fichier `.env`).

## 9. Non couvert par des tests automatiques

- Tests de bout en bout dans un navigateur (Playwright) : non écrits ; les parcours ont été vérifiés à la main.
- Tests de charge.
- OCR des PDF numérisés : hors périmètre (un PDF sans texte échoue avec un message explicite).
- Qualité des résumés et mots-clés automatiques : demande un jugement humain sur de vrais documents.
- Qualité des réponses du modèle local (questions-réponses) : vérifiée à la main sur cinq questions (FR et EN), toutes citées, en 1,5 à 6,6 s sur CPU ; une réponse ajoutait un détail absent de la source. Le modèle 1,5B traduit parfois mal un terme technique (« MRI » rendu par un néologisme) malgré la consigne : l'avertissement « vérifier dans les sources » reste affiché. Les tests automatiques simulent le modèle.
