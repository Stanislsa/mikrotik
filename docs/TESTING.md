# Stratégie de test

## Simulation locale

Les tests du moteur métier et de `MockRouterAdapter` sont des tests simulés; ils ne prouvent pas une connexion MikroTik. Les tests Pytest s’exécutent dans le venv WSL avec `python -m pytest -q -p no:cacheprovider`.

## Tests unitaires à ajouter

- Moteur existant : compte/groupe/cours actifs, hors horaire, fin exacte, exception refus prioritaire, personnel, fuseaux, date ponctuelle et statut désactivé.
- Endpoint RADIUS FastAPI : identifiants corrects/incorrects, compte inconnu/désactivé, refus horaire, panne DB, secret service invalide, aucune valeur de mot de passe en journal, durée de session bornée.
- Adaptateur de gestion RouterOS : mode par défaut, paramètres manquants, TLS vérifié, délai, erreur auth, réponse invalide, liste active, fermeture confirmée/non confirmée et reprise.
- Sessions : Accounting, doublons/répétitions, expiration, session disparue, redémarrage NAS, révocation et réconciliation.

## Essais intégrés sans routeur

Conteneurs jetables FreeRADIUS et FastAPI/PostgreSQL : demande Access-Request → décision FastAPI → Access-Accept/Reject, attribut Session-Timeout, accounting et indisponibilité de l’API. Séparer ces essais des tests unitaires.

## Laboratoire matériel

Réseau isolé, comptes fictifs, sauvegarde préalable, accès WinBox de secours. Parcourir succès, refus, fin de cours, suppression de session, panne RADIUS/API, certificat incorrect, perte réseau et redémarrage du routeur. Ne jamais tester sur le SSID de production. Chaque scénario doit conserver preuve horodatée (logs anonymisés, états avant/après) et distinguer simulation, émulation et vrai hAP.

## Portée des validations locales

La suite unitaire valide les règles, les sessions simulées, l’authentification locale et l’assemblage des routes. Les migrations sont vérifiées sur une base SQLite temporaire. Ces contrôles ne prouvent pas le fonctionnement d’un routeur réel, de FreeRADIUS ou d’un PostgreSQL de production.

## Vérification PostgreSQL de phase 2

Pour cibler une base PostgreSQL temporaire isolée, définir TEST_DATABASE_URL. Les fixtures utilisent une transaction avec savepoints et annulent les écritures après chaque test. Le test test_postgres_integration.py vérifie notamment l’unicité insensible à la casse. Pour construire l’image de test : docker build -f Dockerfile.test -t controle-acces-tests .; le .dockerignore exclut .env, bases locales, caches et environnements virtuels.
