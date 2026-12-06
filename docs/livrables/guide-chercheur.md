# Guide du chercheur — Espace membre LIMTIC

Ce guide s'adresse aux comptes de rôle **Chercheur**. Il décrit l'espace réservé (`/espace`).

Compte de démonstration (fausses données, environnement de développement uniquement) :
- e-mail : `chercheur@limtic.local` (variable `SEED_CHERCHEUR_EMAIL` du fichier `.env`) ;
- mot de passe : valeur de `SEED_PASSWORD` dans `.env`, soit `limtic-dev-password` avec le fichier `.env.example` fourni.

Le menu de gauche d'un chercheur contient : **Tableau de bord**, **Ma fiche**, **Mes fiches d'activité**, **Publications**, **Encadrements**, **Documents**.

---

## 1. Se connecter et se déconnecter

1. Cliquez sur **Connexion** en haut du site, ou ouvrez `http://localhost/connexion`.
2. Saisissez votre **Adresse e-mail** et votre **Mot de passe**.
3. Cliquez sur **Se connecter**. Vous arrivez sur le **Tableau de bord** de **Mon espace**.
4. Pour quitter, cliquez sur **Déconnexion**.

Si vous avez activé la double authentification (voir § 4), un champ **Code de vérification** apparaît après le mot de passe : saisissez le code à 6 chiffres de votre application, puis cliquez à nouveau sur **Se connecter**.

Si les identifiants sont faux, le message « Identifiants invalides. » s'affiche. Après 10 tentatives par minute, la connexion est temporairement bloquée.

### Premier accès (invitation)

Un compte est créé par le super-administrateur. Vous recevez alors un e-mail d'invitation.
1. Ouvrez le lien de l'e-mail. La page **Choisir un mot de passe** s'affiche.
2. Saisissez le **Nouveau mot de passe**, puis **Confirmer le mot de passe**.
3. Validez. Le message « Mot de passe enregistré. Vous pouvez vous connecter. » s'affiche.

Règle : « Au moins 8 caractères, pas uniquement des chiffres. »

---

## 2. Réinitialiser son mot de passe

1. Sur la page **Connexion**, cliquez sur **Mot de passe oublié ?**.
2. Saisissez votre adresse e-mail.
3. Cliquez sur **Envoyer le lien**.
4. Ouvrez l'e-mail reçu et cliquez sur le lien. En développement, les e-mails arrivent dans Mailpit : http://localhost:8025
5. Sur la page **Choisir un mot de passe**, saisissez et confirmez le nouveau mot de passe.

Le lien est valable 3 jours. Un lien expiré affiche « Lien invalide ou expiré. »

---

## 3. Tableau de bord

Le **Tableau de bord** affiche :
- **Mes brouillons** : vos publications pas encore soumises ;
- **Thèses au-delà de 3 ans** : les thèses que vous encadrez, en cours depuis plus que la durée normale du doctorat (affiché seulement s'il y en a) ;
- **Événements à venir** ;
- **Dernières modifications**.

Le bouton **Voir ma page publique** ouvre votre fiche sur le site public.

---

## 4. Modifier sa fiche

1. Cliquez sur **Ma fiche**.
2. Modifiez les champs : **Spécialité**, **Photo** (JPEG ou PNG, 5 Mo maximum), **E-mail**, **Téléphone**, **Bureau**, **ORCID**, **Google Scholar**, **ResearchGate**, **LinkedIn**, **Biographie**.
3. Cliquez sur **Enregistrer**.

Ces informations apparaissent sur votre page publique. Le nom, la catégorie, le grade et les axes sont gérés par un administrateur.

Si la page affiche « Aucune fiche membre n'est liée à votre compte. Contactez un administrateur. », demandez à un administrateur de lier votre compte à votre fiche.

---

### Double authentification

En bas de la page **Ma fiche**, la section **Double authentification** ajoute un code à 6 chiffres au mot de passe :
1. Installez une application d'authentification sur votre téléphone (Aegis, FreeOTP, Google Authenticator…).
2. Cliquez sur **Configurer**.
3. Dans l'application, ajoutez un compte avec la clé affichée. Sur téléphone, le lien **Ou ouvrir le lien dans l'application** le fait directement.
4. Saisissez le code affiché par l'application, puis cliquez sur **Activer**.

Pour la désactiver, saisissez un code actuel et cliquez sur **Désactiver**. Si vous perdez votre téléphone, demandez à l'administrateur du serveur de la désactiver (voir le guide d'installation).

---

## 5. Publications

### 5.1 Cycle de vie

| Statut | Signification | Qui peut modifier |
|---|---|---|
| **Brouillon** | en cours de saisie | vous |
| **Soumis** | envoyé pour vérification | un administrateur |
| **Validé** | visible sur le site public | un administrateur |
| **Verrouillé** | année du rapport annuel clôturée ; reste visible sur le site public | personne (sauf super-administrateur) |

Une publication rejetée revient en **Brouillon** avec le motif du rejet.

### 5.2 Ajouter une publication

1. Cliquez sur **Publications**. La page **Mes publications** s'affiche.
2. Cliquez sur **Nouveau**.
   Si la publication a un DOI, saisissez-le dans **Remplir depuis un DOI** et cliquez sur **Importer** : le formulaire se remplit avec les métadonnées publiques de Crossref (titre, année, type, revue, pages, résumé, auteurs ; les auteurs du laboratoire sont reconnus). Vérifiez chaque champ. Si la publication existe déjà, un lien **ouvrir la fiche existante** s'affiche. Les DOI arXiv (`10.48550/arXiv…`) ne sont pas enregistrés chez Crossref : saisissez ces prépublications à la main.
3. Choisissez le **Type** : Article de journal, Conférence internationale, Conférence nationale, Chapitre d'ouvrage, Ouvrage ou Rapport technique. Les champs du formulaire s'adaptent au type.
4. Remplissez **Année** et **Titre**.
5. Choisissez la **Revue / conférence**. Si elle n'existe pas, saisissez son nom dans **Ajouter une revue ou conférence** et cliquez sur **Nouveau**.
6. Dans **Auteurs (dans l'ordre)** :
   - cliquez sur **Ajouter un membre** pour un auteur du laboratoire ;
   - cliquez sur **Ajouter un auteur externe** pour un auteur extérieur ;
   - utilisez **Monter**, **Descendre** et **Retirer** pour ordonner la liste.
7. Remplissez les champs utiles : **Volume**, **Numéro**, **Pages**, **DOI** (format `10.xxxx/…`), **URL**, **Citations**, **Classement** (Q1–Q4 ou A*, A, B, C), **Source du classement**, **Indexation**, **Mots-clés** (séparés par des virgules), **Résumé**, **Axes**.
8. Cliquez sur **Enregistrer**. La publication est un **Brouillon**.

Règles vérifiées à l'enregistrement :
- au moins un auteur doit être membre du laboratoire ;
- un même auteur ne peut pas apparaître deux fois ;
- un titre identique à une publication existante est refusé (« Doublon probable (même titre). ») ;
- les champs obligatoires dépendent du type (par exemple **Titre de l'ouvrage** et **Éditeur** pour un chapitre).

### 5.3 Soumettre une publication

1. Ouvrez la publication dans l'onglet **Brouillon**.
2. Cliquez sur **Soumettre**.
3. La publication passe en **Soumis**. Un administrateur la vérifie puis la valide ou la rejette.

Après soumission, vous ne pouvez plus la modifier. Si elle est rejetée, le motif s'affiche en haut du formulaire (« Rejetée : … »). Corrigez-la puis soumettez-la de nouveau.

Les onglets **Tous**, **Brouillon**, **Soumis** et **Validé** filtrent votre liste.

---

## 6. Encadrements

1. Cliquez sur **Encadrements**. La liste montre les encadrements dont vous êtes encadrant.
2. Cliquez sur **Nouveau** pour en ajouter un.
3. Remplissez **Type**, **Étudiant**, **Sujet**, **Encadrants**, **Année de 1re inscription**, **Promotion** (mastère), **Statut**, **Date de soutenance**, **Mention**.
4. Cliquez sur **Enregistrer**.

Dans la colonne **Statut**, un encadrement en cours indique l'année d'études (par exemple « 2e année »). Une thèse en cours depuis plus de 3 ans porte la mention **Au-delà de 3 ans**.

---

## 7. Documents PDF (moteur de recherche documentaire)

### 7.1 Téléverser des PDF

1. Cliquez sur **Documents**.
2. Choisissez le **Type de document** : Article, Chapitre d'ouvrage, Thèse de doctorat, Mémoire de mastère ou Rapport technique.
3. Glissez vos fichiers dans la zone « Glissez-déposez jusqu'à 20 PDF ici, ou cliquez pour choisir. », ou cliquez dessus pour les choisir.
4. Attendez le message « N documents envoyés. ».

Limites : PDF uniquement, 100 Mo maximum par fichier, 20 fichiers par envoi. Un fichier identique à un document existant est accepté, avec un avertissement.

### 7.2 Statuts de traitement

Après l'envoi, un traitement automatique s'exécute en quatre étapes :
1. extraction du texte ;
2. extraction des métadonnées (titre, auteurs, année, DOI, résumés…) ;
3. découpage en passages, avec leur numéro de page ;
4. **Vecteurs et enrichissement** :
   - calcul des vecteurs pour la recherche sémantique et les documents similaires. Le modèle tourne sur le serveur ; rien n'est envoyé à l'extérieur ;
   - si le PDF n'a pas de résumé d'auteur, un **Résumé automatique (extractif)** est construit à partir de phrases du texte ;
   - si l'auteur n'a donné aucun mot-clé, des mots-clés sont proposés automatiquement ;
   - jusqu'à 2 axes de recherche sont suggérés, sans être validés.

| Statut | Signification |
|---|---|
| **Téléversé** (`TELEVERSE`) | fichier reçu, en attente de traitement |
| **En traitement** (`EN_TRAITEMENT`) | extraction en cours |
| **À vérifier** (`A_VERIFIER`) | extraction terminée ; les métadonnées attendent votre vérification |
| **Échec** (`ECHEC`) | le traitement a échoué ; le message d'erreur s'affiche sur l'écran de vérification |
| **Publié** | publié par un administrateur |
| **Retiré** | retiré des index par un administrateur |

Pour retrouver vos fichiers, cochez **Mes dépôts uniquement**. Vous pouvez aussi filtrer par **Statut**, **Type** et **Année**.

### 7.3 Vérifier un document

1. Dans la liste, cliquez sur **Vérifier**. L'écran **Vérification du document** s'affiche.
2. À gauche, l'**Aperçu du PDF**. À droite, les **Métadonnées** extraites.
3. Chaque champ porte un indicateur : **Confiance élevée**, **À vérifier** ou **Non trouvé**. Corrigez en priorité les deux derniers.
4. Si le titre ou les auteurs sont mal extraits, cliquez sur **Proposer avec le modèle local**. Le modèle de langue du serveur lit la première page et propose titre, auteurs, année et DOI. Seules les valeurs écrites sur la page sont gardées. Cliquez sur **Appliquer les propositions**, puis vérifiez. Le PDF ne quitte pas le serveur. Sans modèle démarré, un message l'indique.
5. Vérifiez **Titre**, **Type**, **Année**, **Langue**, **DOI**, **Auteurs (un par ligne)**, **Résumé (français)**, **Résumé (anglais)**, **Mots-clés** et **Axes de recherche**.
   - Le champ **Résumé automatique (extractif)** est rempli par le système quand le PDF n'a pas de résumé d'auteur.
   - Dans **Axes de recherche**, les axes suggérés affichent un score entre parenthèses. Ils ne sont validés que si la case est cochée ; un administrateur les confirme avant publication.
6. Si un encadré **Doublons possibles** apparaît, ouvrez le document indiqué pour comparer (fichier identique, même DOI, même titre, ou titre et résumé presque identiques, par exemple une prépublication et la version finale).
7. Cliquez sur **Enregistrer le brouillon**.

En cas d'**Échec**, cliquez sur **Relancer le traitement**. Le **Journal de traitement**, en bas de page, montre chaque étape.

Seul un administrateur peut cliquer sur **Publier**. Une fois le document publié, vous ne pouvez plus le modifier.

### 7.4 Visibilité et embargo

Le champ **Visibilité** fixe qui peut voir le document :

| Niveau | Visiteurs | Membres connectés |
|---|---|---|
| **Public** | fiche, recherche et PDF | fiche, recherche et PDF |
| **Public – résumé seul** | fiche et recherche ; PDF non téléchargeable | idem |
| **Interne** | rien | fiche, recherche et PDF |
| **Privé / embargo** | rien | rien (sauf auteurs, déposant et administrateurs) |

Un nouveau document est en **Privé / embargo** par défaut.

**Attestation de droits.** Pour choisir **Public**, cochez « J'atteste avoir le droit de diffuser ce fichier. ». Sans cette case, l'enregistrement est refusé. La date de l'attestation s'affiche ensuite (« Attestation enregistrée le … »).

**Embargo.**
1. Laissez la **Visibilité** sur **Privé / embargo**.
2. Saisissez la **Fin d'embargo** (date).
3. Choisissez la **Visibilité à la fin de l'embargo**. **Public** exige aussi l'attestation.
4. Cliquez sur **Enregistrer le brouillon**.

À la date choisie, le système applique automatiquement la nouvelle visibilité.

---

## 8. Rapport d'activité annuel — Mes fiches d'activité

Pendant une campagne en **Saisie ouverte**, vous saisissez vos fiches pour le rapport annuel.

Vos **Publications** et **Encadrements** se saisissent dans leurs propres pages (sections 5 et 6). Les conventions (F16) sont saisies par les administrateurs.

### 8.1 Saisir une fiche

1. Cliquez sur **Mes fiches d'activité**.
2. Chaque campagne ouverte s'affiche sous le titre **Campagne AAAA**. Si aucune n'est ouverte, la page affiche « Aucune campagne n'est ouverte à la saisie pour le moment. »
3. Choisissez l'onglet du type de fiche :
   - **F10 — Brevets** ;
   - **F11 — Obtentions végétales** ;
   - **F12 — Habilitations / agrégations** ;
   - **F17 — Projets**.
4. Cliquez sur **Nouveau**.
5. Remplissez le formulaire (**Année**, puis les champs du type de fiche).
6. Cliquez sur **Enregistrer**. La fiche est un **Brouillon**.

Vous ne voyez que vos propres fiches.

### 8.2 Soumettre une fiche

1. Cliquez sur la fiche dans le tableau.
2. Cliquez sur **Soumettre**. La fiche passe en **Soumis**.
3. Un administrateur la valide (**Validé**) ou la rejette.

Après soumission, vous ne pouvez plus la modifier. Une fiche rejetée revient en **Brouillon** ; le motif s'affiche en haut du formulaire (« Rejetée : … »). Corrigez-la, puis soumettez-la de nouveau.

Un **Brouillon** peut être supprimé avec **Supprimer**. À la clôture de la campagne, les fiches validées passent en **Verrouillé**.

### 8.3 Télécharger sa fiche individuelle

1. Cliquez sur **Ma fiche**.
2. Cliquez sur **Fiche d'activité AAAA** (année en cours).
3. Un fichier Word (DOCX) se télécharge. Il liste vos contributions validées de l'année. C'est un document personnel : il ne fait pas partie du rapport officiel.
