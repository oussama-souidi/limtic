# Guide de l'administrateur — Back-office LIMTIC

Ce guide s'adresse aux rôles **Administrateur** et **Super-administrateur**. Le back-office se trouve dans **Mon espace** (`/espace`).

Le menu latéral est regroupé :
- **Mon espace** : **Tableau de bord**, **Mon profil** ;
- **Laboratoire** : **Publications**, **Encadrements**, **Membres**, **Axes de recherche**, **Documents**, **Événements**, **Messages** ;
- **Campagne** : **Rapport d'activité** ;
- **Administration** : **Comptes** ; **Journal d'audit** et **Paramètres** pour le super-administrateur.

Un compteur apparaît à côté de **Publications**, **Documents** et **Messages** : publications soumises, documents à vérifier, messages non lus.

Le **Tableau de bord** regroupe dans **À traiter** une seule file : publications soumises (avec auteurs et déposant), documents à vérifier et fiches d'activité soumises, chacun avec un lien. Une carte de campagne propose **Ouvrir la campagne**. **Dernières modifications** est en français, sans connexions ni téléchargements.

Compte de démonstration (fausses données, environnement de développement uniquement) :
- e-mail : `admin@limtic.local` (variable `SEED_ADMIN_EMAIL` du fichier `.env`), rôle **Super-administrateur** ;
- mot de passe : valeur de `SEED_PASSWORD` dans `.env`, soit `limtic-dev-password` avec le fichier `.env.example` fourni.

Le jeu de démonstration ne crée pas de compte **Administrateur** simple. Pour tester ce rôle, le super-administrateur invite un compte (section 2).

La connexion et le mot de passe oublié fonctionnent comme pour les chercheurs (voir `guide-chercheur.md`, sections 1 et 2).

---

## 1. Rôles et droits

| Rôle | Peut faire |
|---|---|
| **Membre** | se connecter ; voir le **Tableau de bord** (qui rappelle l'accès aux documents **Interne**, avec un lien vers la recherche) ; gérer son **Mot de passe** et sa **Double authentification** dans **Mon profil** |
| **Chercheur** | gérer son profil, ses publications, ses encadrements, ses dépôts de PDF et ses fiches du rapport annuel (**Mes fiches d'activité**) |
| **Administrateur** | tout ce que fait un chercheur, plus : **Comptes** (inviter et gérer les comptes **Chercheur** et **Membre**), **Membres**, **Axes de recherche**, validation des **Publications**, tous les **Encadrements**, publication des **Documents**, **Événements**, **Messages**, consultation du **Rapport d'activité** |
| **Super-administrateur** | tout ce que fait un administrateur, plus : tous les comptes et tous les rôles, suppression des comptes, **Journal d'audit**, **Paramètres**, pilotage des campagnes du rapport, génération des rapports, données CIN |

Actions réservées au **Super-administrateur** :
- attribuer les rôles **Administrateur** et **Super-administrateur**, et **supprimer** un compte ;
- menus **Journal d'audit** et **Paramètres** ;
- création d'une campagne et tous ses changements de statut ;
- saisie des formulaires F1, F2 et F18 ;
- **Générer un rapport** et **Historique des téléchargements** ;
- versions du rapport **avec CIN** ;
- colonne CIN dans l'export CSV des membres.

---

## 2. Comptes utilisateurs

Le menu **Comptes** (groupe **Administration**) est ouvert aux administrateurs et au super-administrateur. Un administrateur ne voit que les comptes **Chercheur** et **Membre**, et ne peut leur donner que ces deux rôles. Le super-administrateur gère tous les comptes.

### Inviter un utilisateur

1. Cliquez sur **Comptes**. La page **Comptes utilisateurs** s'affiche.
2. Cliquez sur **Inviter un utilisateur**.
3. Remplissez **E-mail**, **Prénom** et **Nom**.
4. Choisissez le **Rôle** : Chercheur ou Membre ; le super-administrateur dispose aussi d'Administrateur et de Super-administrateur.
5. Choisissez la **Fiche membre liée** (une fiche ne peut être liée qu'à un seul compte).
6. Laissez **Actif** coché.
7. Cliquez sur **Enregistrer**. Le message « Invitation envoyée par e-mail. » s'affiche.

Raccourci : à côté d'un membre sans compte, le lien **Créer son compte** ouvre ce formulaire déjà rempli (e-mail, nom, fiche liée). Il se trouve dans la liste des **Membres**, sur la page d'un membre et dans l'onglet **Complétude** d'une campagne.

L'utilisateur reçoit un lien pour choisir son mot de passe. Le lien est valable 3 jours. En développement, l'e-mail arrive dans Mailpit (http://localhost:8025).

### Gérer un compte

1. Cliquez sur une ligne du tableau.
2. Selon le besoin :
   - changez le **Rôle** ou la **Fiche membre liée**, puis cliquez sur **Enregistrer** ;
   - décochez **Actif** pour bloquer le compte, ou cochez-le pour le réactiver, puis cliquez sur **Enregistrer** ;
   - cliquez sur **Renvoyer l'invitation** si le lien a expiré ;
   - **Supprimer** (super-administrateur uniquement) supprime le compte.

Garde-fou : vous ne pouvez pas désactiver, rétrograder ni supprimer votre propre compte.

Chaque compte peut activer la **double authentification** depuis **Mon profil** (voir le guide du chercheur, § 4). Elle est recommandée pour les administrateurs. **Configurer** affiche un QR code à scanner (la clé reste affichée) ; après l'activation, 8 **Codes de secours** sont montrés une seule fois (**Copier les codes**) : chacun remplace une fois le code de l'application. Si un utilisateur perd son téléphone et ses codes, un administrateur système désactive la double authentification avec `docker compose exec api python manage.py desactiver_2fa <email>`.

Le tableau affiche aussi la **Dernière connexion** (« Jamais » si l'utilisateur ne s'est jamais connecté).

---

## 3. Membres du laboratoire

### Créer ou modifier un membre

1. Cliquez sur **Membres**.
2. Filtrez si besoin par **Catégorie** et par **Statut** (**Actif** par défaut), ou cherchez un nom. Le menu **Trier par** propose : Nom (A → Z), Nom (Z → A), Catégorie, Grade, Arrivée la plus récente. Le tableau affiche aussi l'**E-mail**.
3. Cliquez sur **Nouveau**, ou sur une ligne existante.
4. Remplissez les blocs **Identité**, **Situation** et **Coordonnées et profils** :
   **Nom**, **Prénom**, **N° CIN**, **Photo**, **Catégorie**, **Grade**, **Spécialité**, **Statut**, **Établissement**, **Date d'entrée**, **Date de sortie**, **Directeur du laboratoire**, **Axes de recherche**, **E-mail**, **Téléphone**, **Bureau**, ORCID, Google Scholar, ResearchGate, LinkedIn, **Biographie**, **Mot du directeur**.
5. Cliquez sur **Enregistrer**.

Le formulaire n'affiche que les champs utiles :
- **Grade** : seulement pour les enseignants-chercheurs et les cadres assimilés ;
- **Mot du directeur** : seulement quand **Directeur du laboratoire** est coché. Il s'affiche sur la page publique `/directeur`.

### Numéro CIN

- Format : 8 chiffres.
- Le CIN est **chiffré** en base de données. Il n'apparaît jamais sur le site public ni dans l'API publique.
- Le formulaire ne réaffiche jamais le CIN complet. Il montre une version masquée : « Actuel : ****1234 — laisser vide pour ne pas modifier. »
- Pour changer le CIN, saisissez la nouvelle valeur. Pour le garder, laissez le champ vide.
- Deux membres ne peuvent pas avoir le même CIN.

### Exporter et importer en CSV

1. Cliquez sur **Exporter CSV** pour télécharger la liste (filtrée par la catégorie choisie). La colonne CIN n'est incluse que pour le super-administrateur. Chaque export est journalisé.
2. Pour importer, cliquez sur **Importer CSV** et choisissez un fichier. Les colonnes sont celles de l'export ; le séparateur `;` ou `,` est détecté.
3. Lisez le **Rapport d'import** : une ligne par ligne du fichier, avec son résultat. Une ligne en erreur n'arrête pas l'import.

---

## 4. Axes de recherche

1. Cliquez sur **Axes de recherche**.
2. Cliquez sur **Nouveau**, ou sur un axe existant.
3. Remplissez **Intitulé**, **Description**, **Description pour la classification automatique**, **Responsables**, **Membres**, **Ordre d'affichage** et **Actif**.
4. Cliquez sur **Enregistrer**.

Le champ **Description pour la classification automatique** sert à rattacher automatiquement les documents PDF à cet axe.

---

## 5. Encadrements

1. Cliquez sur **Encadrements**. L'administrateur voit tous les encadrements.
2. Cliquez sur **Nouveau**, ou sur une ligne.
3. Remplissez **Type**, **Étudiant**, **Sujet**, **Encadrants**, **Année de 1re inscription**, **Promotion**, **Statut**, **Date de soutenance** et **Mention**.
4. Cliquez sur **Enregistrer**, ou sur **Supprimer**.

Une thèse en cours depuis plus de 3 ans porte la mention **Au-delà de 3 ans** dans la liste. Le **Tableau de bord** les regroupe dans **Thèses au-delà de 3 ans**.

---

## 6. Validation des publications

1. Cliquez sur **Publications**. L'onglet **À valider** liste les publications **Soumis**, avec leur nombre. Le **Tableau de bord** les montre aussi, dans **À traiter**.
2. Pour valider plusieurs publications d'un coup, cochez-les (ou **Tout sélectionner**) puis cliquez sur **Valider la sélection (n)**.
3. Sinon, ouvrez une publication : le bandeau indique « Soumise par … le … ». Corrigez-la si besoin.
4. Pour l'accepter, cliquez sur **Valider**, ou sur **Enregistrer et valider** (enregistre vos corrections puis valide). Elle devient **Validé** et s'affiche sur le site public.
5. Pour la refuser :
   1. saisissez le **Motif du rejet** (3 caractères minimum) ;
   2. cliquez sur **Rejeter**.
   La publication revient en **Brouillon**. L'auteur voit le motif.

Une publication que vous créez vous-même passe directement en **Validé** quand vous cliquez sur **Valider**. Vous pouvez aussi cocher **Comptée comme publication impactée (rapport annuel)** et **Mise en avant sur l'accueil**.

**Supprimer** se trouve en bas de la page.

Une publication **Verrouillé** (campagne clôturée) n'est modifiable que par le super-administrateur. Elle reste affichée sur le site public et comptée dans les chiffres ; la page indique pourquoi elle est verrouillée (« Verrouillée : la campagne de l'année est clôturée. »).

---

## 7. Documents PDF

Le dépôt et la vérification sont décrits dans `guide-chercheur.md`, section 7. L'administrateur voit tous les documents et dispose de deux boutons de plus.

### Publier

1. Cliquez sur **Documents**. Filtrez par **Statut** = **À vérifier**.
2. Cliquez sur **Vérifier**.
3. Contrôlez les métadonnées, la **Visibilité** et l'attestation de droits.
   - Le traitement a pu ajouter un **Résumé automatique (extractif)** (PDF sans résumé d'auteur) et des mots-clés automatiques (auteur sans mots-clés). Corrigez-les si besoin.
   - Dans **Axes de recherche**, le système suggère jusqu'à 2 axes. Ils affichent un score entre parenthèses et ne sont pas validés. Cochez les axes à confirmer, décochez les autres.
4. Cliquez sur **Enregistrer le brouillon**.
5. Cliquez sur **Publier**. Le message « Document publié. » s'affiche.

Conditions : le document doit avoir un **Titre** et être au statut **À vérifier**, **Retiré** ou **Publié**. Le niveau **Public** exige l'attestation de droits.

### Retirer

1. Ouvrez un document **Publié** avec **Vérifier**.
2. Cliquez sur **Retirer**.
3. Le message « Document retiré des index. » s'affiche.

Le document quitte immédiatement la recherche. Sa fiche est conservée ; vous pouvez le publier de nouveau.

### Relancer le traitement

Sur un document en **Échec**, cliquez sur **Relancer le traitement**. Le traitement reprend à l'étape qui a échoué. Le **Journal de traitement** affiche chaque étape et son statut : Extraction du texte, Métadonnées et résumé, Découpage en passages, Vecteurs et enrichissement.

L'étape **Vecteurs et enrichissement** calcule les vecteurs de la recherche sémantique avec un modèle local : aucun texte n'est envoyé à l'extérieur.

Les changements de visibilité, publications, retraits et relances sont inscrits au journal d'audit.

---

## 8. Événements

1. Cliquez sur **Événements**.
2. Cliquez sur **Nouvel événement**, ou sur **Modifier** pour un événement existant.
3. Remplissez **Titre**, **Type**, **Début**, **Fin (facultatif)**, **Lieu**, **Description**, **Programme (texte)**, **Organisé par le laboratoire** et **Organisateurs**. La description utilise un éditeur (gras, italique, titres, listes, citation).
4. Cliquez sur **Enregistrer**.
5. Après le premier enregistrement, ajoutez les fichiers (avant, la page affiche « Enregistrez l'événement avant d'ajouter des fichiers et des photos. ») :
   - **Image de couverture** et **Programme (PDF)** : choisissez le fichier ; il est envoyé dès la sélection ;
   - **Intervenants** : cliquez sur **Ajouter un intervenant**, remplissez **Nom**, **Affiliation**, **Titre de l'intervention** ; ordonnez avec **Déplacer avant** / **Déplacer après** ;
   - **Photos** : cliquez sur **Ajouter des photos**, saisissez une **Légende**, glissez les photos pour changer leur ordre.
6. Pour supprimer un événement, cliquez sur **Supprimer** et confirmez.

---

## 9. Messages de contact

1. Cliquez sur **Messages**. Les messages reçus via le formulaire **Contact** s'affichent.
2. Cochez **Non lus uniquement** pour filtrer.
3. Pour chaque message :
   - **Répondre** ouvre votre logiciel de messagerie avec l'objet « Re: … » ;
   - **Marquer comme lu** / **Marquer comme non lu** ;
   - **Supprimer** efface le message.

---

## 10. Paramètres du site (super-administrateur)

1. Cliquez sur **Paramètres**. La page **Paramètres du site** s'affiche.
2. Modifiez les blocs :
   - **Identité** : **Sigle du laboratoire**, **Nom complet**, **Logo** (sélecteur de fichier avec aperçu) ;
   - **Référencement (SEO)** : **Titre**, **Description**, **Mots-clés** ;
   - **Contact et réseaux** : **Adresse postale**, **Téléphone**, **E-mail de contact**, **Site web**, Facebook, LinkedIn.
3. Cliquez sur **Enregistrer**.

Le serveur SMTP n'est pas modifiable ici : il est configuré par variables d'environnement. La page affiche seulement son nom.

### Questions-réponses (fonction optionnelle)

Le bloc **Fonctions optionnelles** contient la case **Activer les questions-réponses sur les documents publics**. Une fois cochée et enregistrée :
- la page **Poser une question** (`/questions`) devient accessible, et un lien apparaît sur la page **Recherche** ;
- les visiteurs posent une question ; un modèle de langue **local** rédige une réponse à partir des passages des documents **publics** uniquement, avec ses sources (document et page) et l'avertissement « Réponse générée automatiquement : vérifier dans les sources. » ;
- sans passage assez proche, le service refuse de répondre ;
- si le modèle n'est pas démarré, la page affiche les passages les plus proches, sans réponse rédigée.

Les documents Interne, Privé, en embargo, non publiés ou « résumé seul » ne sont jamais utilisés. Le modèle se démarre côté serveur (voir le guide d'installation, service `llm`). Un modèle de cette taille peut ajouter des détails absents des sources : l'avertissement est là pour cela.

---

## 11. Journal d'audit (super-administrateur)

1. Cliquez sur **Journal d'audit**.
2. Le tableau affiche **Date**, **Utilisateur**, **Action**, **Élément** et **Détail**.
3. Utilisez le champ de recherche pour retrouver une action. Les actions et les types d'élément sont en français.
4. Filtrez par **Action** et par date (**Du** / **Au**). La case **Masquer connexions et téléchargements** est cochée par défaut : décochez-la pour les voir.

Sont journalisés, entre autres : créations, modifications et suppressions dans le back-office, validations et rejets, exports, imports, publications et retraits de documents, changements de statut des campagnes, générations et téléchargements de rapports.

---

## 12. Rapport d'activité annuel

### 12.1 Campagnes

1. Cliquez sur **Rapport d'activité**. La liste des **Campagnes** s'affiche.
2. Super-administrateur : saisissez l'**Année de référence** et cliquez sur **Créer la campagne {année}**. La campagne est créée en **Préparation** ; la saisie s'ouvre ensuite depuis sa page. Les formulaires F2 (historique repris de l'année précédente) et F18 (budget) sont préparés automatiquement.
3. Cliquez sur une campagne pour l'ouvrir.

Une seule campagne est active à la fois. Tant qu'une campagne est en **Saisie ouverte** ou en **Revue**, la liste affiche un avertissement et l'ouverture de la saisie d'une autre campagne est refusée : clôturez d'abord la première.

La page d'une campagne montre une frise **Préparation → Saisie ouverte → Revue → Clôturée**, avec une phrase qui explique l'étape en cours et l'échéance. L'onglet affiché reste dans l'adresse de la page.

Statuts et transitions (boutons en haut de la page, super-administrateur) :

| Statut | Boutons disponibles |
|---|---|
| **Préparation** | **Ouvrir la saisie** |
| **Saisie ouverte** | **Passer en revue**, **Revenir en préparation** |
| **Revue** | **Clôturer et verrouiller**, **Rouvrir la saisie** |
| **Clôturée** | **Rouvrir la campagne** |

- **Clôturer et verrouiller** n'est possible que sans contrôle bloquant. La clôture verrouille toutes les fiches et publications validées de l'année (statut **Verrouillé**).
- **Rouvrir la campagne** déverrouille ces fiches. La réouverture est journalisée ; une nouvelle clôture produira une nouvelle version.

### 12.2 Onglets d'une campagne

| Onglet | Contenu |
|---|---|
| **Récapitulatif et contrôles** | **Tableau récapitulatif (calculé)** et **Contrôles avant génération** : **Bloquants** et **Avertissements** |
| **Identité, résumé, budget** | **F1 — Identité de la structure**, **F2 — Résumé des activités**, **F18 — Reliquat du budget** (modifiables par le super-administrateur, campagne non clôturée ; sinon un bandeau explique pourquoi la saisie est en lecture seule) |
| **Fiches** | **F10 — Brevets**, **F11 — Obtentions végétales**, **F12 — Habilitations / agrégations**, **F16 — Conventions**, **F17 — Projets** |
| **Aperçu** | les tableaux du rapport, avec un bouton **CSV** par tableau |
| **Versions et téléchargements** | génération et téléchargement des rapports |
| **Complétude** | pour chaque **Chercheur** : **Publications**, **En attente**, **Compte** (lien **Créer son compte** s'il n'en a pas) |
| **Correspondances** | tables de correspondance (**Table**, **Clé**, **Valeur**), modifiables par le super-administrateur |

Dans **F2**, le bouton **Utiliser la proposition** reprend le texte proposé automatiquement. Le bouton **Rédiger avec le modèle local** demande un brouillon du **Bilan global** au modèle de langue du serveur, à partir des seuls chiffres de l'année (aucun nom). Les chiffres cités dans le brouillon sont comparés aux chiffres calculés ; si l'un ne correspond pas, la proposition automatique est reprise et un message l'indique. Un nombre écrit en lettres (« un prix ») ne peut pas être vérifié. Relisez le texte, puis cliquez sur **Enregistrer** : rien n'est enregistré avant. Le code de la structure suit le format `LRnnESnn`.

### 12.3 Saisir et valider les fiches

Les chercheurs saisissent leurs brevets, obtentions, habilitations et projets dans **Mes fiches d'activité**, pendant que la campagne est en **Saisie ouverte**. Leurs fiches arrivent en **Soumis** dans l'onglet **Fiches** de la campagne. Les conventions (F16) sont saisies uniquement par les administrateurs.


1. Ouvrez l'onglet **Fiches**, puis le type de fiche.
2. Cliquez sur **Nouveau**, remplissez le formulaire, cliquez sur **Enregistrer**.
3. Sur une fiche **Brouillon** ou **Soumis**, cliquez sur **Valider**.
4. Pour rejeter une fiche **Soumis** ou **Validé** : saisissez le **Motif du rejet** (3 caractères minimum), puis cliquez sur **Rejeter**. Elle revient en **Brouillon** et le chercheur voit le motif.

Une fiche **Verrouillé** n'est plus modifiable.

### 12.4 Contrôles

Ouvrez **Récapitulatif et contrôles** avant de clôturer ou de générer.
- **Bloquants** : à corriger. Ils empêchent la clôture et la version finale.
- **Avertissements** : à vérifier, ils ne bloquent pas.

Chaque contrôle porte un libellé en clair (Identité, Résumé, CIN, Établissement, Corps A/B, Publication, Non validé, Doublon, Budget, Thèse…), un message et un lien **Corriger** qui mène à l'endroit où corriger le problème. Les nombres sont en format français (22 000).

### 12.5 Générer le rapport (super-administrateur)

1. Ouvrez **Versions et téléchargements**.
2. Dans **Générer un rapport**, cochez les options :
   - **Version finale** : uniquement campagne clôturée et sans contrôle bloquant ;
   - **Inclure les numéros de CIN** ;
   - **Inclure les fiches soumises (provisoire)**.
3. Cliquez sur **Générer un rapport**. Le message « Rapport généré. » s'affiche.

Chaque génération crée une nouvelle version (v1, v2…), **Version finale** ou « Provisoire ». Une nouvelle version finale marque l'ancienne comme « remplacée ».

Fichiers produits pour chaque version :
- **DOCX** : le rapport Word ;
- **PDF** : seulement si le service de conversion Gotenberg est configuré ;
- **ZIP** : le DOCX, le PDF et un fichier **XLSX** par tableau (dossier `tableaux/`).

Chaque fichier affiche sa taille et son empreinte **SHA-256**.

### 12.6 Télécharger

1. Dans la liste des versions, cliquez sur le bouton du format : **DOCX**, **PDF** ou **ZIP**.
2. Le téléchargement démarre.

Règles de sécurité :
- Le lien de téléchargement est valable **10 minutes**.
- Il ne fonctionne **que pour la personne qui l'a demandé**. Transmis à une autre personne, il renvoie « Lien réservé à la personne qui l'a demandé. »
- Les versions **avec CIN** ne sont visibles et téléchargeables que par le super-administrateur. Elles sont chiffrées sur le disque.
- Chaque téléchargement est enregistré. Le super-administrateur le voit dans l'**Historique des téléchargements** et dans le journal d'audit.

### 12.7 Rappels

Pour envoyer les rappels d'échéance de la campagne, lancez chaque jour (par exemple avec cron) :

```bash
docker compose exec api python manage.py rappels_campagne
```
