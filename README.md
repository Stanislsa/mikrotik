# Contrôle d’accès universitaire via MikroTik

Application de gestion des accès Wi-Fi universitaires selon le compte étudiant, son groupe et les créneaux de cours. Le projet associe une interface web, une API FastAPI, PostgreSQL, FreeRADIUS et un routeur MikroTik. Les événements d’accès restent journalisés dans l’application pour expliquer les décisions et faciliter le suivi.

## Documentation de démarrage

- [Frontend : organisation et fonctionnement](frontend/README.md)
- [MikroTik : intégration, scripts et précautions](mikrotik/README.md)

## Démarrage local avec Docker

1. Copier `.env.example` vers `.env` et compléter les secrets nécessaires. Ne jamais partager ni versionner `.env`.
2. Lancer `docker compose up --build -d` depuis la racine du dépôt.
3. Ouvrir le portail sur `http://localhost:8000` et l’administration sur `http://localhost:8000/admin`.
4. Configurer `BOOTSTRAP_ADMIN_PASSWORD` avant le premier démarrage si un compte administrateur doit être créé automatiquement.

Pour le laboratoire RADIUS, préparer les variables et secrets du profil `radius-lab`, puis suivre les consignes du [guide MikroTik](mikrotik/README.md). Le profil ne doit pas être exposé sur un réseau public.

Sans Docker, utiliser Python 3.11 ou ultérieur, installer le projet avec `pip install -e .`, définir `DATABASE_URL`, appliquer `alembic upgrade head` puis démarrer `uvicorn app.main:app --reload`.

## Architecture du dépôt

- `app/` : application FastAPI, règles métier, adaptateurs, modèles, API et frontend servi par l’application.
- `app/static/` : portail étudiant et console d’administration HTML, CSS et JavaScript.
- `frontend/` : guide de l’interface web. Les fichiers effectivement servis résident sous `app/static/`.
- `mikrotik/` : propositions de configuration RouterOS et guide d’intégration.
- `freeradius-lab/`, `udp-proxy/` : composants du laboratoire réseau.
- `migrations/`, `sql/` : migrations et description de la base.
- `tests/` : tests automatisés, exécutés selon le workflow du projet.
- `archive/memoire/` : documents et illustrations de travail du mémoire.

## Configuration réseau et limites

Le protocole doit correspondre à la version RouterOS : `ROUTER_PROTOCOL=api_ssl` utilise l’API native chiffrée sur TCP 8729; `rest_https` vise l’API REST de RouterOS 7+ sur HTTPS. La validation TLS doit rester activée et le certificat CA doit être fourni à l’application. Le compte de service doit avoir des droits minimaux et les services d’administration doivent être limités au réseau prévu.

Les échanges de laboratoire déjà rapportés confirment un contrôle de santé réussi via l’adaptateur `api_ssl` et une lecture sans session HotSpot active au moment de cette vérification. Cela ne démontre pas, à lui seul, le parcours complet d’un étudiant, l’authentification RADIUS bout en bout, l’expiration d’un créneau ni la révocation effective sur le routeur. Consulter [le guide MikroTik](mikrotik/README.md) pour distinguer les éléments configurés des essais restant à documenter.

L’application sépare la décision d’admissibilité métier de la confirmation du routeur. Une décision autorisée n’est présentée comme un accès réseau actif qu’après confirmation de l’opération réseau. Les politiques institutionnelles (exceptions, horaires, conservation des événements et traitement des pannes) restent à faire valider par l’établissement.

## Sauvegarde

Les scripts `scripts/backup.ps1` et `scripts/restore.ps1` gèrent la sauvegarde et la restauration PostgreSQL. Une restauration remplace les données de la base cible; vérifier la destination et préserver une copie protégée avant l’opération.
