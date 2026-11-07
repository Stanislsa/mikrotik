# Analyse du projet

## Besoin

Le cahier des charges vise un contrôle d’accès Internet universitaire où l’éligibilité dépend de l’identité, du type de compte, du groupe et de l’emploi du temps. Le routeur MikroTik doit appliquer la décision, mais le résultat métier et la confirmation du routeur sont deux états distincts. Les plannings sont saisis manuellement; aucune connexion au système de scolarité n’est prévue dans le premier périmètre.

## Acteurs et responsabilités

- **Étudiant** : s’authentifie par matricule et mot de passe, voit un résultat non sensible et peut se déconnecter.
- **Personnel** : compte séparé; politique provisoire restrictive tant que l’université ne l’a pas définie.
- **Administrateur** : comptes, rôles, formations, niveaux, groupes, cours, journal et révocations.
- **Gestionnaire d’emploi du temps** : consulte les référentiels nécessaires et crée/modifie les créneaux, avec des permissions séparées.
- **Responsable réseau** : confirme le matériel, le mécanisme d’intégration, le laboratoire et les règles réseau.

## Architecture retenue

```mermaid
flowchart LR
  Client[Portail Web / Administration] --> API[FastAPI]
  API --> Auth[Authentification et rôles]
  API --> Decision[Moteur horaire]
  Auth --> DB[(PostgreSQL)]
  Decision --> DB
  API --> Audit[Sessions et événements]
  API --> Adapter[Adaptateur réseau isolé]
  Adapter -. "désactivé par défaut" .-> Router[MikroTik / RADIUS]
```

FastAPI porte l’API et sert deux pages web. SQLAlchemy sépare le modèle métier de PostgreSQL. Alembic versionne l’évolution du schéma. L’adaptateur réseau est une frontière dédiée et reste en `dry_run` jusqu’à l’identification et aux essais du routeur.

## Modèle de données

```mermaid
erDiagram
  PROGRAMS ||--o{ LEVELS : contient
  LEVELS ||--o{ GROUPS : contient
  GROUPS ||--o{ USERS : affecte
  GROUPS ||--o{ TIMETABLE_ENTRIES : planifie
  COURSES ||--o{ TIMETABLE_ENTRIES : concerne
  USERS ||--o{ USER_ROLES : reçoit
  ROLES ||--o{ USER_ROLES : attribue
  USERS ||--o{ ACCESS_SESSIONS : ouvre
  USERS ||--o{ ACCESS_EVENTS : concerne
  ACCESS_SESSIONS ||--o{ ACCESS_EVENTS : trace
```

Les identifiants de comptes sont uniques; les mots de passe ne sont stockés que sous forme de hachage Argon2. Les créneaux distinguent jour récurrent et date ponctuelle, heures locales, période de validité, fuseau et statut. Les événements relient facultativement un compte et une session et excluent les secrets réseau.

## Décision d’accès

1. Vérifier les identifiants et l’état actif du compte.
2. Refuser les comptes désactivés et les politiques encore indéfinies.
3. Pour un étudiant, rechercher un créneau actif correspondant au groupe et au fuseau du créneau, en incluant le début et en excluant la fin.
4. Enregistrer la décision et la session applicative.
5. Demander l’application réseau uniquement si un adaptateur configuré le permet; ici, aucune commande réelle n’est émise.
6. Ne déclarer le réseau actif qu’après confirmation explicite de l’équipement.

## Sécurité et confidentialité

Les sessions web utilisent un cookie signé, `HttpOnly`, `SameSite=Strict`, avec expiration. L’administration requiert un rôle adapté; les tentatives de connexion sont limitées. Les réponses d’erreur ne révèlent pas si un matricule existe. Les secrets sont lus depuis l’environnement et sont exclus des réponses et du dépôt. Les journaux stockent des événements minimaux, pas les URL consultées. La production nécessite HTTPS, des secrets robustes, le moindre privilège PostgreSQL et un réseau de gestion restreint.

## Portée réalisée

- Base PostgreSQL, schéma et première migration Alembic.
- Authentification, hachage des mots de passe, rôle administrateur et gestionnaire d’emploi du temps.
- Gestion des comptes, formations, niveaux, groupes, cours et créneaux.
- Portail captif web de démonstration, administration, sessions, événements et routes de santé.
- Moteur horaire indépendant du routeur, adaptateur sûr par défaut, scripts de sauvegarde/restauration et tests unitaires de règles métier.

## Risques et travaux requis avant l’exploitation

Le choix API RouterOS, REST API HTTPS ou RADIUS ne peut être figé sans modèle/version de routeur et scénario HotSpot. L’accès du personnel, les marges horaires, les règles de fin de session, le comportement en panne, la conservation des journaux, la charge, le fuseau officiel et le plan réseau doivent être approuvés. L’adaptateur actuel n’autorise pas le trafic et ne révoque pas une connexion réelle. Il faut donc valider l’équipement et réaliser les essais isolés avant toute intégration réseau; ne pas déployer tel quel en production.

## Suite de réalisation

1. Valider le tableau des décisions ouvertes dans `decisions-ouvertes.md`.
2. Lancer localement la base et l’application, puis charger les comptes et les horaires de démonstration autorisés.
3. Exécuter les tests fonctionnels et compléter les essais de sécurité, résilience et sauvegarde/restauration.
4. Dans un laboratoire isolé, sélectionner l’intégration compatible et l’implémenter dans l’adaptateur.
5. Faire approuver la recette par l’université et le responsable réseau avant d’envisager la production.
