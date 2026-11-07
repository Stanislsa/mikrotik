# Contrôle d’accès universitaire via MikroTik

Socle fonctionnel conforme au cahier des charges `controle_acces_mikrotik.docx` : FastAPI, PostgreSQL, authentification, gestion des groupes/cours/horaires, décision d’accès, sessions, audit et portail web.

## Démarrage local

Depuis WSL, installer les dépendances avec `pip install -e ".[dev]"` puis exécuter `python -m pytest` pour la suite locale. Le mode routeur par défaut est `dry_run`.

1. Copier `.env.example` vers `.env`, générer une clé de session aléatoire et unique, définir un mot de passe administrateur initial et un mot de passe PostgreSQL, puis mettre le mot de passe PostgreSQL dans `DATABASE_URL`. Le modèle contient des champs vides exprès.
2. Lancer `docker compose up --build` après avoir configuré ces valeurs.
3. Ouvrir `http://localhost:8000` (portail) ou `http://localhost:8000/admin`.
4. Au premier démarrage, un compte administrateur est créé uniquement si `BOOTSTRAP_ADMIN_PASSWORD` est configuré. Sans ce secret, l’application de développement démarre sans créer de compte admin; la production refuse une configuration incomplète.

Sans Docker : créer un environnement Python 3.11+, installer `pip install -e .` (et `pip install -e ".[dev]"` pour les tests), fournir `DATABASE_URL`, exécuter `alembic upgrade head`, puis `uvicorn app.main:app --reload`.

Pour créer un jeu de données fictif en développement, après la migration, définir `DEMO_STUDENT_PASSWORD` (12 caractères minimum) puis lancer `python scripts/seed_demo.py`. Le compte de démonstration est `DEMO-001`; son planning fictif couvre chaque jour de 00:00 à 23:59 dans `APP_TIMEZONE`. N’utilisez pas ces données comme données universitaires.

## Base de données

PostgreSQL est préparé par `docker-compose.yml`. Le schéma relationnel est initialisé automatiquement au démarrage. `sql/schema.sql` décrit le modèle et `scripts/backup.ps1` / `scripts/restore.ps1` documentent les sauvegardes. La sauvegarde produite par `pg_dump` doit être conservée dans un emplacement protégé.

## Valeurs métier initiales (à confirmer par l’université)

- Étudiant : accès autorisé uniquement lorsqu’un créneau actif de son groupe couvre l’heure courante.
- Personnel : refus par défaut jusqu’à définition explicite de sa politique.
- Fin de créneau : fermeture à l’échéance ; un contrôle périodique doit être configuré pour révoquer les sessions RouterOS.
- Indisponibilité du routeur : aucun accès n’est indiqué comme actif si la confirmation réseau manque.
- Fuseau par défaut : `Africa/Abidjan`, configurable via `APP_TIMEZONE`.
- Les sessions sont vérifiées toutes les 15 secondes pour expiration; la purge des journaux est désactivée par défaut et pilotée par `ACCESS_EVENT_RETENTION_DAYS`.

Ces choix sont des valeurs de démarrage, pas des décisions institutionnelles. Vérifiez-les avant tout usage réel.

Le plan de réalisation sans équipement physique se trouve dans [`docs/plan-realisation.md`](docs/plan-realisation.md). Il prévoit un adaptateur simulé pour terminer et valider les parcours avant l’étape d’intégration au MikroTik réel.

La revue de sécurité, les écarts vis-à-vis d’OWASP ASVS et la comparaison avec PacketFence/FreeRADIUS sont consignés dans [`docs/revue-securite-comparaison.md`](docs/revue-securite-comparaison.md). Cette revue n’est pas une certification ni une approbation de mise en production.

La conception de l’intégration réelle est documentée dans [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/NETWORK_FLOW.md`](docs/NETWORK_FLOW.md), [`docs/MIKROTIK_SETUP.md`](docs/MIKROTIK_SETUP.md) et [`docs/FREERADIUS_SETUP.md`](docs/FREERADIUS_SETUP.md). Les guides de vérification et déploiement sont dans [`docs/TESTING.md`](docs/TESTING.md) et [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). Ces documents décrivent une cible; ils ne prouvent pas que le hAP a été connecté.

## Sécurité et intégration réseau

En développement, une clé de session éphémère est générée si `SECRET_KEY` est vide; elle change au redémarrage. Renseigner un mot de passe initial unique pour créer le compte administrateur. Ne jamais versionner `.env`. En production : HTTPS derrière un proxy, pare-feu, compte PostgreSQL dédié, sauvegardes testées et restriction du réseau d’administration. Les connexions au MikroTik restent désactivées par défaut. L’adaptateur `dry_run` sépare décision métier et confirmation routeur.

Le mécanisme d’intégration doit être choisi après identification du modèle et de RouterOS. RouterOS documente une API sur TCP 8728/8729 et une REST API nécessitant le service Web (HTTPS recommandé); le RADIUS est aussi pris en charge pour HotSpot. Restreignez ces services au réseau d’administration et validez le flux en laboratoire : [API RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/47579160/API), [REST API RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/47579162/REST+API), [RADIUS RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/328097/RADIUS).

Pour la recette sans équipement, mettre `ROUTER_MODE=mock` dans l’environnement et choisir `MOCK_ROUTER_SCENARIO=success`, `reject`, `offline`, `timeout`, `unconfirmed` ou `revoke_error`, puis redémarrer l’application. Le simulateur ne contacte aucun équipement.

## Routes

- `GET /health`, `GET /health/db`, `GET /api/health/router` (administrateur), `GET /api/admin/router`
- `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- `GET /api/access/decision`
- Administration protégée : `/api/admin/users`, `/groups`, `/courses`, `/timetable`, `/sessions`, `/events`, `/dashboard`
- Exceptions temporaires : `/api/admin/exceptions` (administrateur uniquement)
- Documentation interactive : `/docs`

Les secrets réseau sont fournis par l’environnement, jamais retournés par l’API. Le portail public n’expose pas les journaux d’administration.

## Limites connues / étapes avant déploiement

Le contrôleur RouterOS est en mode `dry_run`; il n’applique ni ne révoque de règle. La prise en charge de l’API réelle/RADIUS, la confirmation de session, les règles du personnel, la marge horaire, l’annulation et la politique de panne dépendent des décisions et du matériel mentionnés dans le cahier des charges. L’interface d’administration couvre les opérations principales par API et fournit des écrans de base. Le déploiement de production et toute modification réseau nécessitent une recette en laboratoire et une autorisation du responsable réseau.

## Sauvegarde

Dans PowerShell, exécuter `scripts/backup.ps1` puis, pour restaurer, utiliser `scripts/restore.ps1 -File <fichier>`. La restauration remplace les données de la base cible : vérifiez le nom de base avant exécution.
