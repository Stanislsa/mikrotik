# Architecture cible — contrôle d’accès universitaire

## État et limites

Ce document décrit l’architecture cible à réaliser. Au 7 novembre 2026, le portail web, la décision horaire, PostgreSQL/SQLAlchemy, l’audit, le cycle de session applicatif et les adaptateurs `dry_run`/`mock` existent. L’authentification RADIUS, l’intégration HotSpot et l’adaptateur de gestion RouterOS réel ne sont pas encore implémentés. La configuration réelle du hAP ac² n’a pas été inspectée.

## Architecture proposée

```mermaid
flowchart LR
    E[Étudiant / personnel] -->|Wi-Fi universitaire| MT[MikroTik hAP ac²<br/>HotSpot]
    MT -->|RADIUS sur RadSec, à confirmer selon RouterOS| FR[FreeRADIUS]
    FR -->|HTTPS interne avec authentification de service| API[FastAPI<br/>authentification + décision existante]
    API --> DB[(PostgreSQL)]
    API -->|API-SSL/API HTTPS privée<br/>supervision et gestion seulement| MT
    FR -->|Accounting Start / Interim / Stop| DB
```

### Responsabilités

- **MikroTik** applique le contrôle au point d’accès, sert le HotSpot, transmet les demandes au RADIUS, impose `Session-Timeout` et termine les sessions. Aucun changement de SSID, HotSpot, pare-feu ou service n’est prévu sans diagnostic puis accord explicite.
- **FreeRADIUS** reçoit l’authentification HotSpot et communique avec FastAPI. Les secrets RADIUS, les certificats et les restrictions réseau sont propres au laboratoire.
- **FastAPI** vérifie le matricule et le mot de passe, réutilise `app.decision.evaluate_access`, journalise le résultat et retourne au service RADIUS une décision et une durée limitée à la fin de période autorisée.
- **PostgreSQL** conserve les données métier et les événements de décision. L’Accounting RADIUS et la réconciliation des sessions doivent être ajoutés pour rapprocher l’état réel du routeur.
- **API RouterOS** sert uniquement aux fonctions d’administration nécessaires (état, inventaire des sessions, déconnexion ciblée). Une commande envoyée ne vaut jamais confirmation; l’adaptateur doit vérifier l’état réseau après l’opération.

## Choix des protocoles à confirmer

1. **Authentification HotSpot** : RADIUS est le chemin privilégié, car RouterOS sait utiliser un serveur RADIUS pour HotSpot, transmettre des attributs de session et recevoir des demandes de déconnexion. RadSec est la préférence si la version exacte, les certificats et FreeRADIUS le permettent.
2. **Mot de passe** : le HotSpot RouterOS utilise CHAP par défaut. Le CHAP ne permet pas à FastAPI de comparer directement un mot de passe en clair avec le hash Argon2 stocké. La méthode exacte doit être conçue et testée sans désactiver TLS ni exposer un mot de passe sur un réseau non fiable. Les options comprennent PAP protégé par HTTPS côté portail et RadSec entre routeur et RADIUS, ou un échange de portail adapté à la version. Aucun compromis n’est choisi sans test de laboratoire.
3. **Gestion du routeur** : comparer API-SSL et REST sur HTTPS après lecture de la version RouterOS et des certificats. La REST API exige le service Web; HTTP est exclu en production. Restreindre toute interface de gestion à l’adresse du serveur et au réseau de gestion.
4. **Révocation** : privilégier la déconnexion RADIUS Disconnect-Message si le flux est disponible et testé; sinon, utiliser l’API RouterOS pour retirer la session HotSpot identifiée, puis relire la liste des actifs pour confirmer. CoA ne doit pas être supposé équivalent ou disponible pour chaque opération.

## Contrats applicatifs nécessaires

- Une route privée FastAPI de décision RADIUS reçoit seulement les données nécessaires, vérifie un secret de service ou un certificat client, ne journalise jamais le mot de passe, applique une limitation de débit et appelle le moteur de décision existant.
- La réponse d’autorisation fournit une durée de session en secondes calculée à partir de `period_end`; en cas de panne, compte inconnu, statut invalide ou horaire absent, retourner un refus.
- La demande RADIUS et la réponse contiennent un identifiant de corrélation. Les événements de session incluent `Acct-Session-Id`, NAS, adresse client et MAC quand fournis, en évitant d’exposer les secrets.
- Le contrat de gestion RouterOS distingue `attempted`, `confirmed`, référence réelle, état observé et type d’erreur. L’état `active` exige une confirmation d’autorisation; l’état `revoked` exige une confirmation de fermeture ou une vérification d’absence.

## Mode réel

`ROUTER_MODE=dry_run` reste le défaut. Le mode `real` doit exiger tous les paramètres, un TLS vérifié, une adresse privée autorisée, un protocole explicitement choisi, une empreinte/certificat approuvé et des tests de lecture seule réussis. Il reste verrouillé tant que le diagnostic du routeur et la recette en laboratoire ne sont pas validés.

À cette étape, demander `ROUTER_MODE=real` provoque volontairement une erreur explicite : aucun adaptateur RouterOS réel n’est encore validé.
