# Phase 3 — intégration et limites de validation

## Implémenté dans le dépôt

- API FastAPI interne `/api/internal/radius`, absente de l’OpenAPI public et protégée par jeton Bearer en comparaison constante.
- Authentification PAP vers Argon2 et moteur universitaire `evaluate_access`; le refus est fermé si compte, horaire ou expiration ne sont pas valides.
- Réponse compatible avec les attributs FreeRADIUS v3 `control:Auth-Type` et `reply:Session-Timeout`.
- Accounting Start/Interim/Stop, compteurs et clé de déduplication; un événement Stop terminal ne peut pas être réactivé par un Interim tardif.
- Adaptateur RouterOS REST HTTPS en mode explicite : lectures HotSpot, recherche d’une correspondance unique username/IP/MAC, révocation suivie d’une vérification d’absence. Aucun droit d’autorisation n’est accordé par l’API administrative.
- Migration 0006 pour l’état d’accounting et les clés d’idempotence.

## À valider avant déploiement

Le dépôt n’inclut pas encore de service FreeRADIUS configuré ni de terminaison TLS interne FastAPI–FreeRADIUS. La route RADIUS retourne 503 tant que le jeton machine n’est pas provisionné. Les routes ne doivent pas être publiées via un proxy Internet. Les corps PAP contiennent un mot de passe; le chemin réseau doit donc être TLS authentifié, les journaux détaillés doivent être désactivés et l’en-tête/corps masqués. Le format a été adapté à l’interface documentée de `rlm_rest`, mais il faut valider la configuration exacte sur la version 3.2 retenue.

Le HotSpot peut utiliser CHAP par défaut, non vérifiable à partir d’un hash Argon2 seul. Le candidat PAP sous HTTPS nécessite confirmation du comportement réel de la version RouterOS avant adoption. Aucun secret, configuration ou réseau du routeur physique n’a été touché.

## Corrélation des sessions

L’API auth exige `NAS-Identifier` et `Acct-Session-Id` afin d’assurer une liaison précise au Start. La disponibilité de `Acct-Session-Id` dès Access-Request doit être prouvée sur le RouterOS ciblé. Si l’attribut arrive seulement avec l’accounting, concevoir un mécanisme de corrélation explicite au laboratoire; ne pas relier les sessions par matricule seul.

## Vérifications exécutées dans cette phase

- Suite SQLite locale : 35 réussis, 1 test PostgreSQL ignoré (test sans URL PG).
- Banc temporaire PostgreSQL 16 : migrations 0001→0006, `alembic check`, 36 tests réussis.
- Migrations SQLite neuve : `0006_radius_accounting` et `alembic check` sans nouvelle opération (avertissement SQLite connu sur index d’expression).
- L’API de routeur réel et FreeRADIUS n’ont pas été appelés; aucun hAP ac² n’a été contacté.

## Références officielles

[HotSpot RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/56459266/HotSpot%2B-%2BCaptive%2Bportal), [RADIUS RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/328097/RADIUS), [REST RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/47579162/REST%2BAPI), [FreeRADIUS 3.2 rlm_rest](https://www.freeradius.org/documentation/freeradius-server/3.2.9/installation/upgrade.html).
