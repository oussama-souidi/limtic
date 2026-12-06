# Guide du visiteur — Site du laboratoire LIMTIC

Ce guide s'adresse à toute personne qui consulte le site public, sans compte.
Adresse locale : http://localhost

Le menu principal contient : **Accueil**, **Membres**, **Publications**, **Axes**, **Événements**, **Recherche**, **Contact**. Le bouton **Changer de thème** bascule entre le mode clair et le mode sombre. Le pied de page reprend ces liens et ajoute les pages secondaires : **Statistiques**, **Poser une question**, **Thématiques** et **Mot du directeur**.

Une adresse qui n'existe pas affiche la page **Page introuvable**, avec des liens vers la recherche documentaire et vers l'accueil. Au clavier, l'élément actif est entouré d'un cadre bien visible.

---

## 1. Page d'accueil

La page **Accueil** présente :
- une présentation du laboratoire et une barre **Rechercher** dans ses documents. Tapez une requête puis cliquez sur la flèche ; une barre vide ouvre la page **Recherche** ;
- le **Prochain rendez-vous** : le premier événement à venir, avec sa date, son type et son lieu ;
- les compteurs du laboratoire : enseignants-chercheurs, doctorants, publications, projets en cours et axes de recherche. Chaque compteur ouvre la liste correspondante. Le lien **Statistiques détaillées** ouvre la page **Statistiques** : publications validées par année, par type, par classement et par axe, et soutenances par année, sur dix ans. Chaque barre porte son année ; le classement est séparé en **Revues par quartile (Scimago)** et **Conférences par rang (CORE)**, et les lignes à zéro sont masquées. Sous chaque graphique, **Voir les chiffres** affiche le tableau des valeurs ;
- le **Fil d'actualités** : les dix dernières nouvelles, toutes sources confondues (publications validées, documents mis en ligne, soutenances de thèse ou de mastère, événements passés). Chaque ligne indique sa date et son type ; les publications affichent leur classement (Q1 à Q4, CORE) et leur année, les documents leurs auteurs et leur année. Le fil montre au plus deux nouveaux documents, pour qu'un dépôt en lot ne masque pas le reste. Un clic sur le titre d'une publication ouvre sa page (voir la section 4) ; Le lien **RSS** donne le flux des actualités, à suivre dans un lecteur de flux ;
- l'**Agenda** des événements à venir et la liste **Nos axes de recherche** ;
- l'encadré **Explorer**, qui renvoie vers **Statistiques de production**, **Poser une question aux documents**, **Thèmes du fonds documentaire** et **Mot du directeur**.

---

## 2. Consulter les membres

1. Cliquez sur **Membres** dans le menu. La page **Membres du laboratoire** s'affiche. Les membres sont regroupés par catégorie : **Enseignants-chercheurs**, **Cadres équivalents assistant**, **Doctorants** et **Mastériens**. Dans chaque groupe, le directeur du laboratoire vient en premier, puis les membres sont classés par grade. Les étudiants affichent **Doctorat** ou **Mastère de recherche**.
2. Pour chercher une personne, tapez un nom ou une spécialité dans le champ **Nom, spécialité…**.
3. Pour affiner la liste, choisissez une valeur dans les listes **Toutes les catégories**, **Tous les grades** et **Tous les axes**. La liste se met à jour dès que vous changez une valeur.
4. Après avoir tapé un nom, cliquez sur **Filtrer** (le bouton fonctionne aussi sans JavaScript).
5. Cliquez sur le nom d'un membre pour ouvrir sa fiche. La fiche a trois onglets, qui affichent chacun leur nombre d'éléments. Elle s'ouvre sur le premier onglet non vide, et l'onglet ouvert est conservé dans l'adresse (`?onglet=`), ce qui permet de partager le lien :
   - **Publications** : ses publications validées ;
   - **Encadrements** : les **Thèses** et **Mastères** qu'il encadre ;
   - **Profil** : biographie, **Coordonnées**, **Bureau** et **Profils externes** (ORCID, Google Scholar…).

   Sous les coordonnées, **Co-auteurs au laboratoire** liste les membres avec qui il a signé des publications validées, et leur nombre.

La page **Mot du directeur** est accessible depuis l'encadré **Explorer** de l'accueil, depuis le pied de page, ou à l'adresse `/directeur`.

---

## 3. Consulter les axes de recherche

1. Cliquez sur **Axes**. La page **Axes de recherche** liste les thématiques du laboratoire.
2. Cliquez sur un axe pour voir ses **Responsables**, ses **Membres** et les **Publications de l'axe**.
3. Cliquez sur **Toutes les publications de l'axe** pour ouvrir la liste des publications filtrée sur cet axe.

La page `/thematiques` (**Thématiques**) montre les axes avec leur nombre de documents, les **Thèmes fréquents** et les **Documents récents** du corpus documentaire.

---

## 4. Consulter les publications

1. Cliquez sur **Publications**.
2. Tapez un titre, un auteur ou un mot-clé dans le champ **Titre, auteur, mot-clé…**.
3. Choisissez si besoin un type (**Tous les types**), une année (**Toutes les années**) et un axe (**Tous les axes**).
4. Choisissez l'ordre : **Plus récentes**, **Plus anciennes** ou **Plus citées**.
5. Cliquez sur **Filtrer**.

Seules les publications validées par un administrateur sont visibles.

### La page d'une publication

Cliquez sur le titre d'une publication, dans une liste ou dans le fil de l'accueil, pour ouvrir sa page. Elle affiche :
- le titre, les auteurs (un lien vers la fiche si l'auteur est membre du laboratoire), le support (revue ou conférence, volume, numéro, pages) et l'année ;
- le **Résumé** ;
- sur le côté : le **Classement**, l'**Indexation**, les **Citations**, le **DOI**, les **Axes de recherche** (avec un lien) et les **Mots-clés**.

Trois boutons peuvent apparaître :
- **Lire le texte intégral**, si un document est lié à la publication : il ouvre la fiche du document ;
- **Lien éditeur**, si la publication a un DOI : il ouvre la page de l'éditeur ;
- **BibTeX** : il télécharge la référence de cette seule publication.

Le lien **Toutes les publications** ramène à la liste.

### Exporter en BibTeX ou en CSV

1. Appliquez d'abord les filtres voulus (recherche, type, année, axe, tri), puis cliquez sur **Filtrer**.
2. Cliquez sur **Exporter en BibTeX** ou sur **Exporter en CSV**.
3. Le fichier `publications.bib` ou `publications.csv` se télécharge. Il contient les publications de la liste filtrée.

L'export contient au plus 5 000 publications.

Les publications d'une année dont le rapport annuel est clôturé (statut **Verrouillé**) restent affichées sur le site et comptées dans les chiffres.

---

## 5. Consulter les événements

1. Cliquez sur **Événements**.
2. La page sépare les événements **À venir** et **Passés**.
3. Cliquez sur un événement pour voir sa **Date**, son **Lieu**, ses **Intervenants**, son **Programme** et sa **Galerie** de photos.
4. Si un programme PDF existe, cliquez sur **Télécharger le programme (PDF)**.
5. Cliquez sur **Tous les événements** pour revenir à la liste.

Pour suivre l'agenda dans votre calendrier (Google Agenda, Outlook, Thunderbird) :
- sur la page **Événements**, cliquez sur **S'abonner à l'agenda (iCal)** ;
- sur la page d'un événement, cliquez sur **Ajouter à mon agenda**.

---

## 6. Envoyer un message (formulaire de contact)

1. Cliquez sur **Contact**. La page affiche l'**Adresse**, le **Téléphone**, l'**E-mail**, les **Réseaux** et un **Plan d'accès** (carte OpenStreetMap).
2. Dans le bloc **Envoyer un message**, remplissez **Nom**, **E-mail**, **Objet** et **Message**.
3. Cliquez sur **Envoyer**.
4. Le message « Merci ! Votre message a bien été envoyé. » confirme l'envoi.

Limite : 5 messages par minute. Au-delà, le site affiche « Trop de messages envoyés. Réessayez dans une minute. »

---

## 7. Moteur de recherche documentaire

La page **Recherche** (`/recherche`) cherche dans le **texte intégral** des articles, thèses et rapports du laboratoire.

### 7.1 Lancer une recherche

1. Cliquez sur **Recherche** dans le menu.
2. Tapez votre requête dans le champ. Pendant la saisie, des **Suggestions** apparaissent (titres, mots-clés, auteurs, thèmes).
3. Choisissez si besoin le **Tri** : **Pertinence**, **Année (récent)** ou **Titre**.
4. Choisissez le nombre de résultats **Par page** : 10, 20 ou 50.
5. Cliquez sur la flèche au bout de la barre de recherche, ou appuyez sur Entrée.

Le nombre de résultats et le temps de réponse s'affichent au-dessus de la liste, par exemple « 12 résultats · 18 ms ».

Sur la première page de résultats, l'encadré **Chercheurs proches de ce sujet** s'intercale après les premiers résultats. Il montre jusqu'à quatre membres dont un document est proche de votre recherche, avec ce document. Seuls les documents que vous avez le droit de voir comptent.

En mode **Hybride**, les documents trouvés seulement par le sens, sans les mots de la recherche, et dont la proximité est faible, sont rangés après les résultats par mots, sous le titre **Résultats apparentés** : « Trouvés par le sens seulement, sans les mots de la recherche : à vérifier. »

### 7.2 Syntaxe de la requête

| Écriture | Effet | Exemple |
|---|---|---|
| plusieurs mots | ET implicite : le document doit contenir tous les mots | `segmentation glioma` |
| `OR` ou `OU` | l'un ou l'autre des mots | `glioma OR tumeur` |
| `-mot`, `NOT mot` ou `SAUF mot` | exclut les documents qui contiennent le mot | `segmentation -IRM` |
| `"expression exacte"` | les mots, dans cet ordre | `"image encryption"` |
| `préfixe*` | troncature : tous les mots qui commencent ainsi (2 lettres minimum) | `crypt*` |
| `auteur:Nom` | documents de cet auteur | `auteur:Mejri` |
| `annee:AAAA` ou `annee:AAAA-AAAA` | année ou intervalle d'années | `annee:2020-2024` |
| `type:CODE` | type de document | `type:THESE` |
| `langue:code` | langue du document | `langue:fr` |
| `axe:nom` | axe de recherche | `axe:vision` |

Valeurs de `type:` : `ARTICLE` (Article), `CHAPITRE` (Chapitre d'ouvrage), `THESE` (Thèse de doctorat), `MASTERE` (Mémoire de mastère), `RAPPORT` (Rapport technique).
Valeurs de `langue:` : `fr` (Français), `en` (Anglais), `ar` (Arabe).

Remarques :
- `AND` et `ET` sont acceptés, mais inutiles : le ET est implicite.
- Les mots vides (« le », « de », « the »…) sont ignorés, sauf entre guillemets.
- Les accents sont ignorés : `modelisation` trouve « modélisation ».
- On peut combiner : `segmentation "deep learning" auteur:Mejri annee:2020-2024 -survey`.

### 7.3 Filtres (facettes)

La colonne **Filtres** à gauche affiche des facettes avec le nombre de documents :
**Type**, **Année**, **Langue**, **Axe de recherche**, **Auteur**.

1. Cliquez sur une valeur pour filtrer les résultats.
2. Cliquez de nouveau sur la même valeur pour retirer ce filtre.
3. Cliquez sur **Effacer les filtres** pour tout retirer.

Une facette qui n'a qu'une seule valeur n'est pas affichée. Sur téléphone, les facettes s'ouvrent avec le bouton **Filtres**.

### 7.4 Modes de recherche

1. Choisissez le mode dans la liste placée dans la barre de recherche (**Hybride** par défaut).
2. Cliquez sur la flèche.

| Mode | Fonctionnement |
|---|---|
| **Hybride** (par défaut) | combine les mots exacts et le sens ; les deux classements sont fusionnés |
| **Lexicale** | mots exacts uniquement ; classement par pertinence (BM25), avec un poids plus fort pour le titre, les mots-clés, les résumés et les auteurs |
| **Sémantique** | documents proches par le sens, même s'ils n'emploient pas les mêmes mots |

La recherche sémantique fonctionne d'une langue à l'autre : une requête en français trouve des documents en anglais, et inversement. Exemple : la requête `chiffrement d'images` peut trouver un article anglais sur l'« image encryption ».

Sous le nombre de résultats, une phrase rappelle le mode utilisé, par exemple « Recherche hybride : mots exacts et sens combinés. »

Les opérateurs (guillemets, exclusion, champs `auteur:`, `annee:`…) s'appliquent dans tous les modes.

Le modèle de langue tourne sur le serveur du laboratoire. Aucune requête n'est envoyée à un service extérieur.

### 7.5 Lire un résultat

Chaque résultat affiche :
- le titre, avec les mots trouvés surlignés ;
- les auteurs (un lien vers la fiche du chercheur si l'auteur est membre du laboratoire) ;
- un extrait du texte avec les mots surlignés. L'extrait indique la page (**p. 4**) ou **Extrait du résumé** ;
- si le document a été trouvé par le sens, sans mot commun avec la requête, l'extrait porte la mention **Passage le plus proche** et sa page ;
- l'année, le type, la langue et les axes. Un document **Interne** porte l'étiquette **Interne** ; il n'apparaît que pour les membres connectés. Un clic sur un axe relance la recherche sur cet axe ;
- les liens **Voir la fiche** et **Documents similaires**.

### Pourquoi ce résultat ?

Cliquez sur **Pourquoi ce résultat ?** sous un résultat. Le détail s'ouvre :
- **Termes trouvés** : les mots de la requête présents dans le document. Sinon : « Aucun terme exact : retrouvé par le sens. » ;
- le rang en recherche par mots, par exemple « 3ᵉ en recherche par mots » ;
- le rang par le sens et la similarité, par exemple « 2ᵉ par le sens (similarité 87 %) » ;
- la **Part du score**, par exemple « Part du score : 60 % mots, 40 % sens ».

Cliquez de nouveau pour refermer le détail.

### 7.6 Aides quand la recherche échoue

- **Vouliez-vous dire … ?** : le moteur propose une orthographe corrigée. Cliquez sur la proposition pour relancer la recherche.
- « Aucun document ne contient tous les termes : résultats contenant une partie des termes. » : le moteur a remplacé le ET par un OU.
- « Aucun résultat exact : résultats approchés (tolérance aux fautes de frappe). » : le moteur a toléré une ou deux fautes de frappe.
- « Aucun document ne correspond à votre recherche. » : suivez les conseils affichés, ou cliquez sur **Explorer les thématiques**.

### 7.7 Fiche d'un document

1. Cliquez sur le titre ou sur **Voir la fiche**. Si vous venez d'une recherche, le lien **Retour aux résultats** en haut de la fiche ramène à la liste.
2. La fiche affiche le type, l'année, la langue, le nombre de pages, les auteurs et le **Résumé** (onglets Français / Anglais si les deux existent ; un résumé dans une seule langue s'affiche sans onglets). La ligne **Origine** indique d'où vient le résumé.
3. Cliquez sur **Télécharger le PDF** si le fichier est téléchargeable.
4. Cliquez sur **BibTeX** ou **Copier la référence** pour copier la citation dans le presse-papiers.
5. La section **Documents similaires** liste les documents les plus proches par le sens. Si aucun n'existe, la fiche affiche « Aucun document similaire. »

Le lien de téléchargement du PDF est valable 10 minutes.

### 7.8 Documents « résumé seul »

Un document de niveau **Public – résumé seul** apparaît dans la recherche, mais :
- seuls ses métadonnées et son résumé sont affichés ; l'extrait porte la mention **Extrait du résumé**. Aucun passage du texte intégral n'est jamais montré, même en recherche sémantique ;
- le PDF n'est pas téléchargeable. La fiche affiche « PDF non téléchargeable (accès sur demande). »

Ce niveau sert aux textes dont l'éditeur interdit la diffusion libre. Pour obtenir le texte, contactez l'auteur ou le laboratoire via la page **Contact**.

Les documents **Interne** ne sont visibles qu'après connexion, avec l'étiquette **Interne**. Les documents **Privé / embargo** ne sont jamais visibles des visiteurs.

### 7.9 Poser une question

Si le laboratoire l'a activée, la page **Recherche** affiche le lien **Poser une question aux documents**. La page **Poser une question** est aussi accessible depuis l'encadré **Explorer** de l'accueil et depuis le pied de page. Si la fonction est désactivée, la page affiche « Les questions-réponses ne sont pas activées sur ce site. »

La page est une **conversation** :
1. Tapez votre question en français ou en anglais. Appuyez sur Entrée pour l'envoyer ; Maj+Entrée passe à la ligne. Vous pouvez aussi cliquer sur la flèche.
2. Une ligne de progression indique l'étape (« Recherche des passages pertinents… », puis « Rédaction de la réponse à partir des passages trouvés… ») et le nombre de secondes écoulées.
3. La **Réponse** s'affiche, avec le nombre de sources. Chaque numéro entre crochets, par exemple **[1]**, renvoie à la source correspondante : titre du document, page et extrait.
4. Posez ensuite une question de suite dans le champ **Une autre question, ou une précision…**. Les questions suivantes tiennent compte des précédentes : après une question sur la segmentation, « et pour l'IRM ? » est comprise dans ce contexte.
5. Cliquez sur **Nouvelle conversation** pour tout effacer et repartir de zéro.

La réponse est rédigée automatiquement : vérifiez-la toujours dans les sources. Seuls les documents publics sont utilisés. Si aucun document public ne répond assez précisément, la page le dit au lieu d'inventer une réponse ; si le modèle de langue n'est pas disponible, elle affiche les **Passages les plus proches** de votre question. Le nombre de questions est limité : au-delà, la page affiche « Trop de questions en peu de temps. Réessayez dans une minute. »

### 7.10 La bulle « Questions » (personnes connectées)

Quand vous êtes connecté et que les questions-réponses sont activées, une bulle **Questions** apparaît en bas à droite de chaque page, sauf sur la page **Poser une question** et sur les pages de connexion.
1. Cliquez sur la bulle (**Ouvrir l'assistant documentaire**) : le panneau de conversation s'ouvre. Il fonctionne comme la page **Poser une question**.
2. Cliquez sur **Ouvrir en pleine page** pour continuer sur la page **Poser une question**, avec la même conversation.
3. Cliquez sur **Fermer l'assistant**, ou appuyez sur Échap, pour refermer le panneau.

La conversation vous suit d'une page à l'autre dans le même onglet du navigateur. Elle est effacée à la déconnexion.
