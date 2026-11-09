# Architecture réseau cible

## Statut

Cette architecture est destinée à un laboratoire isolé. Aucun service réseau réel n’est activé par cette documentation seule. La version RouterOS du hAP ac² n’a pas été relevée dans cette session; la compatibilité finale du matériel reste donc à confirmer par diagnostic en lecture seule.

## Flux

```mermaid
flowchart LR
 E[Étudiant] -->|HTTPS HotSpot| MT[MikroTik HotSpot]
 MT -->|PAP sur RadSec ou UDP confiné| FR[FreeRADIUS]
 FR -->|HTTPS validé + jeton service| API[FastAPI]
 API -->|TCP 5432 interne| PG[(PostgreSQL)]
 API -->|REST HTTPS / API-SSL| MT
 MT -->|Accounting| FR
```

| Flux | Port indicatif | Restriction |
|---|---|---|
| Client → HotSpot | HTTPS TCP 443 | Certificat valide |
| MikroTik → FreeRADIUS | UDP 1812/1813 | Auth/accounting; réseau privé filtré ou tunnel IPsec |
| MikroTik → FreeRADIUS, option | RadSec TCP 2083 | TLS et certificats vérifiés des deux côtés |
| FreeRADIUS → FastAPI | HTTPS TCP 443 | Réseau interne, certificat vérifié, jeton de service |
| FastAPI → PostgreSQL | TCP 5432 | Réseau Docker interne; pas de port hôte |
| FastAPI → RouterOS (admin) | REST HTTPS www-ssl ou API-SSL TCP 8729 | Compte dédié, TLS vérifié, accès de gestion seulement |
| FreeRADIUS → RouterOS (révocation optionnelle) | Disconnect-Request; UDP entrant RouterOS par défaut 1700 | À valider en laboratoire; RouterOS documente Disconnect/CoA, pas PoD |

Ce sont des valeurs documentées, pas des demandes d’ouverture de ports. MikroTik indique que REST requiert `www-ssl` ou `www` et déconseille HTTP; `accept` des messages RADIUS entrants est désactivé par défaut. Références : [HotSpot](https://help.mikrotik.com/docs/spaces/ROS/pages/56459266/HotSpot%2B-%2BCaptive%2Bportal), [RADIUS](https://help.mikrotik.com/docs/spaces/ROS/pages/328097/RADIUS), [REST](https://help.mikrotik.com/docs/spaces/ROS/pages/47579162/REST%2BAPI), [services et ports](https://help.mikrotik.com/docs/spaces/ROS/pages/103841820/Services).

## Sécurité

- Refus par défaut si FastAPI, PostgreSQL, FreeRADIUS ou la décision horaire échoue.
- Séparer portail universitaire, authentification RADIUS et compte administrateur RouterOS.
- Argon2 reste inchangé. PAP n’est transmis à FastAPI que sur HTTPS validé; mot de passe absent des logs et événements.
- Access-Accept est borné à la fin du créneau; accounting confirme l’état réel.
- Réseau de gestion isolé du réseau étudiant; aucune interface de gestion sur Internet.

## Points versionnels

FreeRADIUS cible : branche 3.2, épinglée à une version et un digest au build. La configuration v3 diffère de v4. RouterOS exact doit être relevé avant RadSec, REST ou API-SSL. L’API REST dépend de RouterOS v7. Aucun chemin n’est déclaré testé sur le hAP ac² réel.
