# Déploiement de développement et de laboratoire

## Configuration locale

Copier `.env.example` vers `.env` et configurer localement les secrets et l’URL de base de données. Le modèle ne contient aucun secret réel. En développement, une clé de session aléatoire est générée en mémoire si elle n’est pas définie; les sessions signées deviennent alors invalides au redémarrage. Aucun administrateur initial n’est créé si son mot de passe n’est pas configuré. La production exige une clé, un mot de passe initial fort et PostgreSQL.

Installer les dépendances runtime avec `pip install -e .`, ou les dépendances de développement et tests avec `pip install -e ".[dev]"`. `requirements.txt` renvoie au manifeste unique `pyproject.toml`.

## Prérequis de laboratoire à définir

- Version Python prise en charge et environnement virtuel approuvé.
- PostgreSQL 16 avec rôle applicatif aux privilèges minimaux.
- FastAPI uniquement joignable sur les interfaces prévues.
- FreeRADIUS version déterminée, certificats et clients strictement limités.
- Routeur de laboratoire accessible sur réseau de gestion privé.
- Secrets uniques injectés depuis un gestionnaire ou un fichier local exclu du dépôt. Compose monte le jeton FreeRADIUS en secret fichier; provisionner `.secrets/freeradius_api_token` avec au moins 32 caractères aléatoires, permissions limitées, et ne jamais le committer.

Les variables `ROUTER_PROTOCOL`, `ROUTER_HOST`, `ROUTER_PORT`, `ROUTER_USERNAME`, `ROUTER_PASSWORD`, `ROUTER_VERIFY_TLS`, `FREERADIUS_HOST`, `FREERADIUS_PORT` et `FREERADIUS_API_TOKEN` préparent l’intégration. L’adaptateur REST HTTPS est implémenté, mais la production reste bloquée par le contrôle de démarrage. Le service FreeRADIUS, le TLS interne FastAPI–FreeRADIUS, la gestion des secrets de service et la recette sur le matériel/version ciblés restent à mettre en place avant toute activation.

## Étapes futures

1. Configurer les secrets et URL DB dans `.env` local, jamais dans Git.
2. Préparer PostgreSQL et valider les migrations sur base de test.
3. Exécuter les tests unitaires, API, migrations et intégration RADIUS.
4. Vérifier healthchecks, droits fichiers, sauvegarde et restauration.
5. Lancer FastAPI et FreeRADIUS uniquement dans le réseau de laboratoire.
6. Connecter ensuite le MikroTik après diagnostic, sauvegarde et validation explicite des changements.

La configuration Docker Compose existante est une base à adapter pour FreeRADIUS et certificats. Aucun service ne doit être considéré comme opérationnel avant preuve de démarrage et tests.

## Rôles PostgreSQL dans Compose

Compose sépare le rôle administrateur d’initialisation PostgreSQL, le rôle de migration (DDL) et le rôle applicatif (DML uniquement). Le port PostgreSQL n’est pas publié dans la configuration normale; FastAPI ne reçoit que ses paramètres d’exécution. Alembic s’exécute dans un service ponctuel avant FastAPI. Le script scripts/postgres-init/ ne s’applique qu’à l’initialisation d’un volume vide.

Ne réutilisez pas un volume existant sans sauvegarde vérifiée et procédure distincte de migration des rôles. Le script d’initialisation ne met pas à niveau un volume préexistant. Les caractères réservés d’un mot de passe dans une URL PostgreSQL doivent être encodés. Fournissez à Compose un fichier d’environnement configuré localement; .env.example est un modèle, pas un coffre à secrets.
