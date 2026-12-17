# Gestion des congés

Application web de démonstration pour gérer les demandes de congé d’une administration organisée en services. Un utilisateur peut consulter ses soldes, déposer et suivre ses demandes. Selon son rôle, il peut aussi examiner les demandes du service, valider des absences, consulter un planning ou désigner un intérimaire.

Ce guide explique l’installation, le démarrage et l’utilisation de toutes les fonctions présentes dans le projet. Il s’adresse aussi aux personnes qui découvrent les applications web.

## Sommaire

- [1. Ce qu’il faut avoir installé](#1-ce-quil-faut-avoir-installé)
- [2. Télécharger et lancer l’application](#2-télécharger-et-lancer-lapplication)
- [3. Se connecter avec les comptes de démonstration](#3-se-connecter-avec-les-comptes-de-démonstration)
- [4. Comprendre les rôles](#4-comprendre-les-rôles)
- [5. Utiliser les écrans](#5-utiliser-les-écrans)
- [6. Comprendre les règles de congé](#6-comprendre-les-règles-de-congé)
- [7. Scénarios guidés pour essayer l’application](#7-scénarios-guidés-pour-essayer-lapplication)
- [8. Données et base locale](#8-données-et-base-locale)
- [9. Lancer les tests](#9-lancer-les-tests)
- [10. Réglages](#10-réglages)
- [11. Dépannage](#11-dépannage)
- [12. Structure du projet et choix techniques](#12-structure-du-projet-et-choix-techniques)
- [13. Limites connues et hypothèses](#13-limites-connues-et-hypothèses)

## 1. Ce qu’il faut avoir installé

Sur l’ordinateur, installer :

1. **Python 3.11 ou une version plus récente** ;
2. **Node.js 20 ou une version plus récente**. npm est inclus avec Node.js ;
3. **Git**, si le projet est téléchargé depuis GitHub.

Pour vérifier dans PowerShell que Python et Node.js sont disponibles :

```powershell
python --version
node --version
npm --version
```

Les commandes doivent afficher les versions installées. Si `python` n’est pas reconnu sous Windows, essayer `py --version`. Il faut ensuite lancer le script avec `py run.py`.

## 2. Télécharger et lancer l’application

### Télécharger le projet depuis GitHub

Sur la page du dépôt GitHub, cliquer sur **Code**, puis **Download ZIP**. Décompresser le fichier ZIP dans un dossier facile à retrouver. Il est aussi possible de cloner le dépôt avec Git :

```powershell
git clone ADRESSE_DU_DEPOT
cd gestion-conges
```

Remplacer `ADRESSE_DU_DEPOT` par l’adresse affichée sur GitHub. Avec le ZIP, ouvrir PowerShell dans le dossier décompressé qui contient `run.py`.

### Démarrage normal

À la racine du projet, lancer :

```powershell
python run.py
```

Au premier démarrage, le script prépare automatiquement l’environnement Python et installe les dépendances Python et JavaScript. Cette première installation nécessite une connexion Internet et peut prendre quelques minutes. Les démarrages suivants sont plus rapides ; le script ne réinstalle que les dépendances modifiées.

Quand le message **Application prête** apparaît :

- ouvrir l’interface : http://127.0.0.1:3000 ;
- ouvrir la documentation interactive de l’API : http://127.0.0.1:8000/docs ;
- vérifier que l’API répond : http://127.0.0.1:8000/sante.

La page de bienvenue mène à la page de connexion. Pour arrêter l’interface et l’API, revenir dans le terminal où `python run.py` tourne et appuyer sur **Ctrl+C**.

### Autres commandes de lancement

Toutes ces commandes se lancent à la racine du projet :

| Commande | Utilité |
| --- | --- |
| `python run.py` | Lance l’API et l’interface en mode développement. C’est la commande recommandée pour utiliser l’application. |
| `python run.py --prod` | Compile l’interface puis lance l’API et la version compilée du frontend. |
| `python run.py --backend-seulement` | Lance uniquement l’API ; utile pour tester l’API sans interface. |
| `python run.py --tests` | Lance les tests automatisés du backend. |

Si Windows reconnaît Python par `py` plutôt que par `python`, remplacer le début de la commande : par exemple `py run.py` ou `py run.py --tests`.

## 3. Se connecter avec les comptes de démonstration

Les comptes sont créés automatiquement au premier démarrage si la base de données est vide. Ils utilisent tous le même mot de passe de démonstration :

```text
Conges2026!
```

| Rôle | Adresse e-mail | Service | Personne |
| --- | --- | --- | --- |
| Gestionnaire RH | `rh1@conges.tg` | Ressources humaines | Efua Kpodar |
| Gestionnaire RH | `rh2@conges.tg` | Ressources humaines | Mawuli Johnson |
| Chef de service | `chef.etatcivil@conges.tg` | État civil | Kossi Mensah |
| Agent | `agent1.etatcivil@conges.tg` | État civil | Ama Agbodjan |
| Agent | `agent2.etatcivil@conges.tg` | État civil | Yawo Amegah |
| Agent | `agent3.etatcivil@conges.tg` | État civil | Akossiwa Dogbé |
| Chef de service | `chef.compta@conges.tg` | Comptabilité | Komlan Tchalla |
| Agent | `agent1.compta@conges.tg` | Comptabilité | Afi Lawson |
| Agent | `agent2.compta@conges.tg` | Comptabilité | Edem Ayivi |

Sur l’écran de connexion, choisir un compte de démonstration si le raccourci est proposé, ou saisir son adresse et le mot de passe ci-dessus. Pour tester plusieurs rôles, se déconnecter depuis le menu latéral puis ouvrir une session avec un autre compte.

**Il n’y a pas de formulaire d’inscription publique.** Les rôles et les services doivent rester attribués de façon contrôlée ; un visiteur ne peut donc pas créer lui-même un compte chef ou RH depuis l’interface.

## 4. Comprendre les rôles

Chaque compte possède un rôle et appartient à un service. Tous les rôles peuvent aussi déposer des demandes pour eux-mêmes.

### Agent

Peut consulter son tableau de bord, déposer une demande, suivre ses demandes et leur historique, et annuler une demande avant le début du congé. Il ne peut ni valider une demande ni consulter le planning de son service, sauf lorsqu’il agit comme intérimaire pendant une période de remplacement active.

### Chef de service

Peut déposer ses propres demandes, traiter celles des autres personnes de son service à l’étape chef, consulter le planning de son service et désigner un agent comme intérimaire pendant son absence. Il ne peut pas décider de sa propre demande ; celle-ci est envoyée directement à la RH.

### Gestionnaire RH

Peut déposer ses propres demandes, consulter les demandes et les plannings, donner l’accord final aux demandes qui lui sont soumises, consulter les congés en cours et enregistrer un retour anticipé. Il ne peut pas décider de sa propre demande : un autre gestionnaire RH doit le faire.

### Intérimaire

Un intérimaire est un agent ordinaire désigné temporairement par le chef de son service. Pendant les dates de remplacement, il peut voir et traiter les demandes qui attendent l’étape chef, et consulter le planning de son service. Il ne peut pas traiter sa propre demande ni donner l’accord RH final.

## 5. Utiliser les écrans

Une fois connecté, le menu se trouve dans la barre latérale sur un grand écran. Sur un téléphone ou une petite fenêtre, utiliser le bouton de menu en haut à gauche. Les éléments visibles dépendent du rôle.

### Tableau de bord

Le tableau de bord affiche :

- les jours disponibles pour les congés annuels ;
- la dotation annuelle restante, le report et les jours en attente ;
- le quota restant de permissions exceptionnelles ;
- les dernières demandes ;
- pour un responsable ou un intérimaire actif, le nombre de demandes à traiter.

Cliquer sur une demande pour voir son détail. Les demandes en attente réservent déjà le solde disponible.

### Nouvelle demande

1. Choisir **Congé annuel** ou **Permission exceptionnelle**.
2. Choisir le premier et le dernier jour.
3. Choisir si le congé commence le matin ou l’après-midi, et s’il se termine le matin ou l’après-midi.
4. Ajouter un motif si nécessaire ; ce champ est facultatif pour déposer une demande.
5. Lire l’aperçu de la durée calculée par le serveur, puis cliquer sur **Déposer la demande**.

Une demande d’agent part au chef du service. Une demande de chef ou de gestionnaire RH part directement à la RH. Si une règle n’est pas respectée, l’application affiche le motif du blocage.

### Mes demandes

La liste contient uniquement les demandes de la personne connectée. Utiliser le filtre pour afficher toutes les demandes, celles en attente, validées, refusées, ou annulées/interrompues. Ouvrir une ligne pour consulter les dates, le statut et l’historique.

En cas de refus, le détail met en évidence le motif, le nom du décideur, son rôle et la date de décision. Une demande peut être annulée par son auteur tant que sa période n’a pas commencé. L’annulation est définitive et libère les jours réservés.

### Validations

La file affiche les demandes que la personne connectée est autorisée à décider :

- chef : demandes de son service à l’étape chef ;
- intérimaire actif : mêmes demandes, pendant sa période de remplacement ;
- RH : demandes à l’étape RH, y compris celles transmises directement à la RH.

Ouvrir une demande pour examiner son détail, puis choisir **Approuver** ou **Refuser**. Un refus nécessite un motif. Après la décision, la fenêtre reste ouverte sur le détail mis à jour ; le refus et son motif sont visibles immédiatement. Une approbation du chef transmet la demande à la RH ; un accord RH finalise la décision. Un refus termine le circuit.

### Planning

Les chefs et les intérimaires voient les demandes de leur service ; la RH voit les services réunis. Les boutons précédent/suivant changent le mois. La grille affiche une ligne par personne et une colonne par jour : vert signifie absence validée, jaune demande en attente et gris week-end. Le total quotidien des absences validées apparaît en bas. La liste sous la grille permet d’ouvrir le détail d’une demande.

### Intérim

Cette page est réservée au chef de service. Choisir un agent de son service et les dates de remplacement, puis cliquer sur **Désigner l’intérimaire**. La période complète doit être couverte par une demande d’absence enregistrée du chef, et aucun autre intérim du service ne doit chevaucher ces dates. Les intérims à venir et ceux en cours sont listés à droite.

### Congés en cours

Cette page est réservée à la RH. Elle liste les congés validés dont la période inclut la date du jour. Ouvrir un congé pour enregistrer une date de retour anticipé. La date choisie correspond au premier jour de reprise, le matin ; les jours qui la précèdent sont décomptés et les jours suivants sont restitués. La RH ne peut pas interrompre son propre congé ; un autre compte RH doit le faire.

## 6. Comprendre les règles de congé

Toutes ces règles sont vérifiées par le backend, même si un utilisateur essaie d’envoyer une requête sans passer par les formulaires de l’interface.

### Congé annuel et report

- La dotation est de **25 jours par année**.
- Au plus **10 jours non pris** de la dotation précédente sont reportés à l’année suivante.
- Les jours reportés sont utilisés en premier uniquement pour les congés pris avant ou le **31 mars**. Le reliquat du report est perdu après cette date.
- Une demande en attente réserve les jours, pour éviter de déposer plusieurs demandes qui dépasseraient le solde.
- Le solde est calculé depuis les demandes enregistrées ; il n’est pas saisi manuellement.

Exemple : si 7 jours sont reportés et qu’aucun n’est pris avant le 31 mars, ces 7 jours expirent après cette date. La dotation de l’année en cours reste calculée séparément.

### Permission exceptionnelle

La permission exceptionnelle correspond aux événements familiaux. Elle n’est pas soustraite du congé annuel et son plafond est de **10 jours par année civile**. Elle peut commencer le jour même de la demande, mais ne peut pas commencer dans le passé. Le plafond tient compte des demandes en attente et déjà validées.

### Jours ouvrés et demi-journées

- Les jours du lundi au vendredi sont comptés ; les samedis et dimanches ne le sont pas.
- Une demande peut commencer l’après-midi ou finir le matin. Une demi-journée vaut la moitié d’un jour.
- Une période qui ne contient aucun jour ouvré est refusée.
- Les dates de la période sont incluses, sous réserve des choix matin/après-midi.

Exemple : du mercredi après-midi au vendredi après-midi représente 4,5 jours ouvrés.

### Préavis et chevauchements

- Le congé annuel doit être demandé au moins **5 jours ouvrés à l’avance**. Le backend autorise le début à partir de la date obtenue en avançant de cinq jours ouvrés depuis la date de demande. Exemple : une demande faite un lundi peut commencer au plus tôt le lundi suivant.
- La permission exceptionnelle peut être demandée le jour même.
- Une personne ne peut pas déposer deux demandes dont les périodes se chevauchent. Cela concerne les congés annuels et les permissions exceptionnelles.

### Circuit de validation et refus

- **Demande d’un agent :** chef du service, puis RH.
- **Demande d’un chef :** directement RH, pour éviter l’auto-validation.
- **Demande d’un gestionnaire RH :** un autre gestionnaire RH doit la traiter.
- Personne ne peut décider de sa propre demande.
- Chaque refus doit contenir un motif. Le statut, l’auteur, l’action, l’heure et le commentaire sont conservés dans l’historique.

### Continuité du service

Au plus la moitié de l’effectif du service peut être absente un même jour. Une demi-journée compte comme une absence pour cette règle. Le contrôle est réalisé à l’approbation du chef et à nouveau lors de l’accord final de la RH, pour tenir compte des autres demandes qui auraient été approuvées entre-temps. Par hypothèse, un service composé d’une seule personne est exempté ; sinon, personne ne pourrait s’y absenter.

### Annulation et retour anticipé

- L’auteur peut annuler une demande en attente ou validée si la date de début n’est pas encore arrivée. Les jours réservés sont alors restitués.
- Après le début d’un congé validé, seule la RH peut l’interrompre.
- Pour l’interruption, la date saisie est le premier jour de reprise (le matin). Seuls les jours pris avant cette date sont décomptés.

## 7. Scénarios guidés pour essayer l’application

Les scénarios suivants utilisent la base locale et les comptes de démonstration. Les demandes créées apparaîtront ensuite dans les listes et modifieront les soldes de ces comptes.

### Déposer et approuver une demande d’agent

1. Connectez-vous comme `agent1.etatcivil@conges.tg`.
2. Déposez un congé annuel à une date située au moins cinq jours ouvrés plus tard ; par exemple, choisissez une période future cohérente avec la date du jour.
3. Dans **Mes demandes**, ouvrez la demande : son statut initial doit être **En attente du chef**.
4. Déconnectez-vous puis connectez-vous comme `chef.etatcivil@conges.tg`.
5. Ouvrez **Validations**, examinez la demande et approuvez-la. Elle passe à l’étape RH.
6. Déconnectez-vous puis connectez-vous comme `rh1@conges.tg`.
7. Ouvrez **Validations** et donnez l’accord final. La demande devient validée.
8. Revenez au compte agent pour consulter le nouveau statut et l’historique.

### Tester un refus

Ouvrir une demande en attente depuis **Validations**, saisir un motif, puis cliquer sur **Refuser**. Le détail montre immédiatement le motif et l’identité du décideur. En se reconnectant avec l’auteur de la demande, la demande apparaît dans **Mes demandes → Refusées**, avec le même motif dans le détail et l’historique.

### Tester les demandes du gestionnaire RH

1. Connectez-vous comme `rh1@conges.tg` et déposez une demande.
2. Connectez-vous comme `rh2@conges.tg`.
3. Dans **Validations**, `rh2` peut approuver ou refuser cette demande ; `rh1` ne peut pas prendre la décision sur sa propre demande.

### Tester l’intérim

1. Connectez-vous comme chef et déposez pour vous-même une demande d’absence couvrant des dates futures.
2. Depuis **Intérim**, désignez un agent de votre service sur une période entièrement incluse dans cette absence.
3. Connectez-vous comme l’agent désigné pendant les dates d’intérim. Son menu indique qu’il est intérimaire, et **Validations** lui présente les demandes du service à l’étape chef.

### Tester l’annulation et l’interruption

- Pour tester l’annulation, déposez une demande future puis annulez-la depuis son détail avant sa date de début. Vérifiez que son statut passe à annulé.
- Pour tester l’interruption, faites approuver une demande qui couvre la date du jour. Connectez-vous à la RH, ouvrez **Congés en cours** et enregistrez une date de reprise comprise dans la période du congé. Le détail indique les jours réellement pris.

## 8. Données et base locale

L’application utilise une base SQLite locale située dans `backend/conges.db`. Elle est créée au démarrage et ignorée par Git. Les demandes et décisions que vous créez pendant vos essais restent donc sur votre ordinateur ; elles ne sont pas envoyées avec le dépôt GitHub. Une personne qui télécharge le dépôt crée sa propre base au premier lancement.

Les comptes de démonstration sont insérés seulement si la base ne contient encore aucun utilisateur. Ainsi, si vous avez déjà commencé à utiliser une base, le démarrage ne la réinitialise pas et ne recrée pas automatiquement les comptes manquants.

Pour préserver vos essais, gardez ce fichier. Pour repartir de zéro, arrêtez d’abord les serveurs, faites une copie de sauvegarde de `backend/conges.db`, puis supprimez le fichier : il sera recréé au prochain démarrage avec les comptes de démonstration. Cette opération efface toutes les demandes et décisions stockées dans cette base.

## 9. Lancer les tests

À la racine du projet :

```powershell
python run.py --tests
```

Les tests vérifient les calculs du calendrier et des soldes, les dépôts, les chevauchements, le circuit d’approbation, les refus, les droits d’accès, l’intérim, la limite d’absences, l’annulation, l’interruption et plusieurs routes HTTP. Chaque test utilise une base SQLite temporaire ; les données des essais réels ne sont pas modifiées.

Pour contrôler le frontend manuellement, depuis le dossier `frontend` :

```powershell
npm install
npm run lint
npm run build
```

## 10. Réglages

La configuration backend est définie dans `backend/app/config.py`. Les variables d’environnement portent le préfixe `CONGES_`. Un fichier `.env` peut être placé dans le dossier `backend` ; il ne doit jamais être ajouté au dépôt.

| Variable | Valeur par défaut | Description |
| --- | --- | --- |
| `CONGES_DATABASE_URL` | `sqlite:///./conges.db` | Adresse de la base. Avec le lancement fourni, le fichier se trouve dans `backend/conges.db`. |
| `CONGES_SECRET_KEY` | Clé de développement | Clé utilisée pour signer les jetons de connexion. Pour tout déploiement exposé, la remplacer par une longue valeur privée. |
| `CONGES_ALGORITHM` | `HS256` | Algorithme de signature JWT. |
| `CONGES_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Durée de validité d’une session avant reconnexion. |
| `CONGES_ANNEE_DEMARRAGE` | `2026` | Première année utilisée pour calculer l’historique de report. |
| `CONGES_ORIGINES_AUTORISEES` | `http://localhost:3000`, `http://127.0.0.1:3000` | Origines frontend autorisées par l’API. Une liste définie par variable d’environnement doit respecter le format JSON attendu par Pydantic Settings. |
| `CONGES_COMPTES_DE_TEST` | `true` | Crée les comptes de démonstration lorsque la base est vide. À désactiver hors démonstration. |

Le frontend utilise `NEXT_PUBLIC_API_URL` pour connaître l’adresse de l’API. Le script `run.py` la définit automatiquement à `http://127.0.0.1:8000` pendant le lancement local.

## 11. Dépannage

### « fatal: not a git repository » ou fichier `run.py` introuvable

Le terminal n’est probablement pas dans le dossier du projet. Revenir à la racine, là où se trouvent `run.py`, `README.md`, `backend` et `frontend` :

```powershell
cd C:\chemin\vers\gestion-conges
```

Remplacer le chemin d’exemple par le véritable emplacement du dossier.

### Le navigateur n’arrive pas à ouvrir l’application

Laisser le terminal de `python run.py` ouvert pendant l’utilisation. Vérifier qu’il affiche **Application prête**, puis ouvrir exactement http://127.0.0.1:3000. La page API http://127.0.0.1:8000/sante doit répondre `{"statut":"ok"}`.

### Le port 3000 ou 8000 est déjà utilisé

Un ancien serveur est probablement toujours actif dans un autre terminal. Revenir dans ce terminal et appuyer sur Ctrl+C, puis relancer `python run.py`.

### Le lancement indique que Node.js est absent ou trop ancien

Installer Node.js 20 ou une version plus récente, fermer puis rouvrir PowerShell, vérifier `node --version`, et relancer la commande.

### La connexion refuse un compte de démonstration

Vérifier l’orthographe de l’adresse et le mot de passe `Conges2026!`. Si la base existait déjà avant l’ajout des comptes, le seeding automatique ne s’exécute pas puisqu’il ne fonctionne que lorsque la base ne contient aucun utilisateur. Voir la section [Données et base locale](#8-données-et-base-locale) avant de décider de réinitialiser la base.

### Un lancement bloque pendant l’installation des dépendances

Le tout premier lancement télécharge les bibliothèques Python et JavaScript. Vérifier la connexion Internet et laisser le processus se terminer. Les dépendances sont listées dans `backend/requirements.txt` et `frontend/package-lock.json`.

## 12. Structure du projet et choix techniques

```text
gestion-conges/
├── run.py                  # Prépare l’environnement et lance les serveurs ou les tests
├── README.md               # Ce guide
├── backend/
│   ├── app/
│   │   ├── routers/        # Routes HTTP et authentification
│   │   ├── schemas/        # Formats d’entrée et de sortie de l’API
│   │   ├── services/       # Règles métier : demandes, décisions, soldes, calendrier
│   │   ├── models.py       # Tables et relations de la base de données
│   │   ├── database.py     # Connexion SQLite et sessions
│   │   ├── config.py       # Réglages
│   │   └── seed.py         # Comptes et services de démonstration
│   ├── tests/              # Tests automatisés du backend
│   └── requirements.txt    # Dépendances Python
└── frontend/
    ├── src/app/            # Pages et navigation
    ├── src/components/     # Formulaires, tableaux et éléments d’interface réutilisés
    ├── src/lib/            # API cliente, session, formats et types TypeScript
    └── package.json        # Scripts et dépendances JavaScript
```

### Fichiers à connaître et rôle de chacun

#### Lancement et configuration

| Fichier | Rôle |
| --- | --- |
| `run.py` | Point de départ de l’application. `main()` lit les options, prépare l’environnement, démarre l’API et l’interface et les arrête ensemble avec Ctrl+C. `preparer_backend()` crée l’environnement virtuel Python et installe les dépendances si nécessaire ; `preparer_frontend()` installe celles de npm ; l’option `--tests` lance pytest. |
| `backend/requirements.txt` | Liste les bibliothèques Python installées par le lanceur. |
| `frontend/package.json` | Liste les dépendances JavaScript et définit les scripts `dev`, `build`, `start` et `lint`. |
| `frontend/package-lock.json` | Verrouille les versions des dépendances JavaScript pour rendre les installations reproductibles. |
| `.gitignore` | Évite notamment d’ajouter à Git la base locale, les environnements virtuels, les dépendances installées et les fichiers secrets. |

#### Comptes de test et connexion

| Fichier | Rôle |
| --- | --- |
| `backend/app/seed.py` | Crée les vrais comptes dans la base. `COMPTES` contient leurs adresses, noms, rôles et services ; `MOT_DE_PASSE_TEST` définit leur mot de passe commun ; `peupler()` les insère si la base ne contient encore aucun utilisateur. |
| `frontend/src/components/formulaire-connexion.tsx` | Affiche le formulaire et les raccourcis visibles vers les comptes de démonstration. `COMPTES_DEMO` contient les **cinq** boutons affichés ; `MOT_DE_PASSE_DEMO` est le mot de passe prérempli ; `utiliserCompte()` remplit les champs au clic sur **Utiliser** ; `AFFICHER_COMPTES_DEMO` décide si le panneau apparaît. `soumettre()` envoie le formulaire et affiche les erreurs. |
| `frontend/src/app/connexion/page.tsx` | Page `/connexion`, qui affiche le composant `FormulaireConnexion`. |
| `frontend/src/lib/auth.tsx` | Gère la session dans l’interface : connexion, restauration du profil après rechargement et déconnexion. |
| `backend/app/routers/auth.py` | Routes `/auth/connexion` et `/auth/moi` ; vérifie les identifiants et renvoie le profil sans révéler le hash du mot de passe. |
| `backend/app/security.py` | Fonctions de hachage des mots de passe avec Argon2 et de création/vérification des jetons JWT. |

**Pourquoi deux listes de comptes ?** `seed.py` crée neuf comptes dans la base. Le formulaire de connexion n’en affiche que cinq en raccourci ; les autres, dont `rh2@conges.tg`, restent utilisables en saisissant leur adresse et le mot de passe. Pour ajouter un compte de démonstration, modifier `COMPTES` dans `seed.py`. Pour lui ajouter également un bouton sur l’écran de connexion, ajouter son libellé et son adresse à `COMPTES_DEMO` dans `formulaire-connexion.tsx`. Le seeding ne recrée pas les comptes manquants si la base contient déjà au moins un utilisateur.

Pour masquer le panneau des comptes dans le frontend, définir `NEXT_PUBLIC_COMPTES_DEMO=false` dans l’environnement avant de démarrer ou compiler Next.js. Les raccourcis sont prévus pour une démonstration locale ; le mot de passe commun ne doit pas être utilisé dans une application exposée.

#### Backend : données, règles et accès

| Fichier ou dossier | Rôle |
| --- | --- |
| `backend/app/main.py` | Construit l’API FastAPI, crée les tables au démarrage, lance le seeding si activé, traduit les erreurs métier en réponses HTTP et enregistre les routeurs. |
| `backend/app/config.py` | Déclare les réglages par défaut, lus depuis les variables `CONGES_` ou `backend/.env`. |
| `backend/app/database.py` | Crée le moteur SQLite et les sessions SQLAlchemy, active les clés étrangères et configure les transactions. |
| `backend/app/models.py` | Décrit les tables utilisateurs, services, demandes, historique et intérims, ainsi que les rôles, statuts et relations. |
| `backend/app/dependances.py` | Vérifie le jeton de session, retrouve l’utilisateur courant et charge les demandes. |
| `backend/app/schemas/` | Valide les données reçues et les réponses de l’API. `demandes.py` décrit notamment demandes, décisions, historique et solde ; `auth.py` décrit connexion et profil ; `interim.py` décrit les intérims. |
| `backend/app/routers/auth.py` | Routes de connexion et de profil. |
| `backend/app/routers/demandes.py` | Dépôt, calcul de durée, liste personnelle, détail, annulation, décision et interruption. |
| `backend/app/routers/soldes.py` | Renvoie le solde recalculé de la personne connectée. |
| `backend/app/routers/validations.py` | Expose les demandes à traiter, le planning et les congés en cours. |
| `backend/app/routers/service.py` | Liste les agents du service et permet au chef de consulter ou désigner un intérimaire. |
| `backend/app/services/demandes.py` | Vérifie durée, préavis, chevauchements et solde avant d’enregistrer une demande. |
| `backend/app/services/decisions.py` | Applique les droits, le circuit d’approbation, les refus motivés, la limite d’absences, l’annulation, l’interruption et l’intérim. |
| `backend/app/services/soldes.py` | Calcule dotation, report, consommations, demandes en attente et plafond des permissions exceptionnelles. |
| `backend/app/services/calendrier.py` | Calcule jours ouvrés, demi-journées et préavis. |
| `backend/app/services/consultation.py` | Détermine qui peut consulter quelles demandes, files de validation et périodes de planning. |

#### Frontend : pages et éléments d’interface

| Fichier ou dossier | Rôle |
| --- | --- |
| `frontend/src/app/page.tsx` | Page de bienvenue à l’adresse `/`, avec le lien vers la connexion. |
| `frontend/src/app/connexion/page.tsx` | Page d’accès au formulaire de connexion. |
| `frontend/src/app/(application)/layout.tsx` | Protège les pages de l’application et redirige vers la connexion si la personne n’est pas connectée. |
| `frontend/src/app/(application)/tableau-de-bord/page.tsx` | Route du tableau de bord ; son contenu principal est dans `components/tableau-de-bord.tsx`. |
| `frontend/src/app/(application)/nouvelle-demande/page.tsx` | Formulaire de congé annuel ou de permission exceptionnelle, aperçu de durée et confirmation de dépôt. |
| `frontend/src/app/(application)/mes-demandes/page.tsx` | Liste et filtre les demandes personnelles, puis ouvre leur détail et historique. |
| `frontend/src/app/(application)/validations/page.tsx` | Liste les demandes à traiter et propose approbation ou refus avec motif obligatoire. |
| `frontend/src/app/(application)/planning/page.tsx` | Affiche la grille mensuelle et les absences accessibles selon le rôle. |
| `frontend/src/app/(application)/interim/page.tsx` | Permet au chef de choisir un agent et les dates de remplacement. |
| `frontend/src/app/(application)/conges-en-cours/page.tsx` | Permet à la RH de consulter les congés du jour et de saisir un retour anticipé. |
| `frontend/src/components/detail-demande.tsx` | Affiche les dates, le statut, l’historique, le motif d’un refus et, si autorisé, l’action d’annulation. |
| `frontend/src/components/table-demandes.tsx` | Tableau partagé par les validations, le planning et les listes personnelles. |
| `frontend/src/components/coque-application.tsx` | Menu latéral et mobile, identité, rôle et déconnexion. |
| `frontend/src/lib/navigation.ts` | Définit les rubriques du menu visibles par rôle ; l’API vérifie aussi les droits côté serveur. |
| `frontend/src/lib/api.ts` | Centralise les appels HTTP, le jeton de session et les erreurs de l’API. |
| `frontend/src/lib/format.ts` | Formate les dates, durées, statuts et actions de l’historique. |
| `frontend/src/lib/types.ts` | Décrit les données échangées avec l’API en TypeScript. |
| `frontend/src/app/globals.css` | Définit la palette de couleurs et les styles communs. |

#### Tests automatisés

| Fichier | Vérifications principales |
| --- | --- |
| `backend/tests/test_calendrier.py` | Jours ouvrés, week-ends, demi-journées et préavis. |
| `backend/tests/test_soldes.py` | Dotation, report, consommations, interruption et plafonds. |
| `backend/tests/test_demandes.py` | Dépôt, chevauchement, périodes et solde suffisant. |
| `backend/tests/test_decisions.py` | Circuit, droits, refus, intérim, limite d’effectif, annulation et interruption. |
| `backend/tests/test_auth.py` | Hachage des mots de passe et jetons d’authentification. |
| `backend/tests/test_api.py` | Parcours HTTP et droits d’accès aux routes. |

- **Interface :** Next.js App Router, React et TypeScript ; les styles utilisent Tailwind CSS.
- **API :** FastAPI avec schémas Pydantic et services métier séparés des routes.
- **Données :** SQLAlchemy et SQLite, pour lancer localement l’application sans installer de serveur de base de données séparé.
- **Authentification :** mots de passe hachés avec Argon2 et jetons JWT expirant après une heure par défaut. L’API retrouve le rôle depuis la base et vérifie les droits sur chaque opération protégée.
- **Concurrence :** les transactions SQLite sérialisent les écritures afin que deux approbations simultanées ne dépassent pas la limite d’effectif.

### Principales routes de l’API

La documentation complète et interactive est disponible sur http://127.0.0.1:8000/docs lorsque l’API tourne.

| Méthode et route | Fonction |
| --- | --- |
| `POST /auth/connexion` | Vérifie l’adresse et le mot de passe, puis renvoie un jeton de session. |
| `GET /auth/moi` | Renvoie le profil associé au jeton. |
| `GET /solde` | Renvoie le solde de la personne connectée ; `?annee=2026` permet de demander une année précise. |
| `GET /demandes/mes` | Liste les demandes de la personne connectée. |
| `POST /demandes` | Dépose une demande après vérification des règles métier. |
| `GET /demandes/{id}` | Renvoie un détail si le rôle de l’appelant permet de le consulter. |
| `POST /demandes/{id}/decision` | Approuve ou refuse une demande à l’étape courante. |
| `POST /demandes/{id}/annuler` | Annule une demande de la personne connectée si elle est encore annulable. |
| `POST /demandes/{id}/interruption` | Enregistre le retour anticipé d’un congé ; RH uniquement. |
| `GET /validations` | Liste la file de décisions de l’utilisateur courant. |
| `GET /planning?debut=AAAA-MM-JJ&fin=AAAA-MM-JJ` | Renvoie le planning autorisé pour la période ; la RH peut ajouter `service_id`. |
| `GET /rh/conges-en-cours` | Liste les congés en cours ; RH uniquement. |
| `GET /service/agents` | Liste les agents du service du chef, pour choisir un intérimaire. |
| `GET /service/interims` et `POST /service/interims` | Consulte ou désigne les intérims ; chef uniquement. |

Pour essayer les routes nécessitant une connexion depuis `/docs`, appeler d’abord `POST /auth/connexion`, copier la valeur de `access_token`, puis cliquer sur **Authorize** et coller uniquement le jeton. L’interface Swagger ajoute elle-même le préfixe `Bearer`. La plupart des utilisateurs peuvent toutefois utiliser toutes les fonctions directement depuis l’interface web.

## 13. Limites connues et hypothèses

- Le calcul du report commence en 2026. Les années antérieures ne sont pas importées ; il faudrait fournir cet historique pour calculer un report réel.
- Le calendrier exclut les samedis et dimanches, mais **ne connaît pas les jours fériés**.
- Pour le retour anticipé, la date de retour signifie une reprise le matin. Une reprise en milieu de journée n’est pas modélisée séparément.
- Un intérim doit être entièrement couvert par une demande d’absence du chef déjà enregistrée (en attente ou validée). Un seul intérim peut couvrir une date donnée dans un service.
- Un refus est motivé obligatoirement ; les commentaires d’approbation restent facultatifs.
- Les comptes et le mot de passe fournis sont des données de démonstration locale. Ils ne conviennent pas à une vraie utilisation publique.
- Le lanceur expose les serveurs uniquement sur `127.0.0.1` pour un usage local. Ce dépôt ne fournit pas de procédure de déploiement en production.
- Les tests backend créent leurs propres bases temporaires. Les modifications de schéma ne sont pas gérées par un outil de migration automatique.
