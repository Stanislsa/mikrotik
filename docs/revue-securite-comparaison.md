# Revue sécurité et comparaison de solutions NAC/RADIUS

Date de revue : 1 novembre 2026. Cette revue porte sur le code et la configuration présents dans le dépôt, ainsi que sur les documentations officielles liées ci-dessous. Elle ne constitue ni une certification, ni un audit d’intrusion, ni une validation de production. L’application n’a pas pu être démarrée dans le venv WSL disponible : `alembic`, `pwdlib` et `pytest` y sont absents, et aucune installation n’a été lancée.

## Niveaux de sécurité : objectif et état réel

OWASP ASVS définit trois profondeurs de vérification : **L1** pour une assurance de base, **L2** pour la plupart des applications qui protègent des données sensibles, et **L3** pour les applications à très haute assurance ou à fort impact. ASVS sert de grille de conception et de vérification; ces niveaux ne sont pas attribués automatiquement par l’utilisation de bibliothèques.

**Niveau effectivement démontré : aucun niveau ASVS n’est revendiqué aujourd’hui.** Le projet possède certaines protections de base (hachage des mots de passe, sessions protégées, autorisations par rôles, validation, journalisation et protection CSRF), mais l’ensemble des exigences n’a pas été vérifié point par point et les routes ne sont pas encore testées en fonctionnement.

**Cible proposée : ASVS L2**, à confirmer par l’université. Le service manipule des identités étudiantes et prend une décision d’accès réseau; cette cible correspond à la recommandation générale OWASP pour les applications qui doivent protéger des données sensibles. L3 ne se justifierait qu’après une analyse de risque qui classe le service comme critique ou à très haute assurance. Cette cible est une recommandation, pas une certification ou une obligation réglementaire universelle.

## Références de sécurité

- **OWASP ASVS 5.0.0** : grille de vérification des contrôles techniques. Pour ce service qui prend une décision d’accès réseau et traite des comptes étudiants, le niveau 2 est une cible de travail raisonnable; c’est une recommandation de cadrage, pas une exigence réglementaire universelle ni une certification obtenue.
- **OWASP Cheat Sheets** : gestion de session, CSRF, stockage des mots de passe, contrôle d’accès, validation des entrées et journalisation.
- **FastAPI / Starlette** : pratiques de hachage avec `pwdlib`/Argon2, cookies de session `HttpOnly`, `SameSite` et `Secure`.
- **PostgreSQL** : rôles de base de données et privilèges minimaux.
- **MikroTik RouterOS** : limitation des services d’administration par adresse et filtrage pare-feu. L’adaptateur MikroTik réel n’est pas encore implémenté.
- **FreeRADIUS** : sécurisation réseau et usage de RadSec lorsque disponible.

## État des contrôles du projet

| Domaine | État dans le projet | Écart ou validation restante |
|---|---|---|
| Mots de passe | Hachage via `pwdlib` recommandé par FastAPI; longueur minimale de 12 pour les nouveaux comptes | Paramètres Argon2 effectifs non vérifiés à l’exécution; politique, récupération et changement par l’utilisateur à compléter |
| Énumération de comptes | Réponse d’identifiants invalide uniforme; vérification factice ajoutée pour matricules inexistants ou désactivés | À vérifier par tests API et mesure de temps |
| Limitation des tentatives | Limite glissante par adresse IP, conservation même après une connexion réussie et plafonnement de la mémoire | En mémoire, par processus : ne résiste pas à plusieurs instances/redémarrages, et ne limite pas une attaque distribuée |
| Session navigateur | Cookie signé; `HttpOnly` et `SameSite=Strict` par Starlette; `Secure` en production; révocation via version de session | Session Starlette signée côté client, durée de 8 h; pas de MFA; à confirmer en tests navigateur et derrière le proxy HTTPS |
| CSRF | Jeton aléatoire par session requis dans `X-CSRF-Token` pour les requêtes authentifiées qui modifient l’état; appels UI mis à jour; tests unitaires ciblés ajoutés | Tests ajoutés mais non exécutés; vérifier aussi l’en-tête `Origin` sur le déploiement |
| Autorisations | Rôles admin / gestionnaire d’horaires; contrôles côté API; décision par défaut restrictive pour le personnel | Tests d’accès refusé pour chaque route et chaque rôle à compléter; éviter que le rôle `admin` soit attribué sans procédure institutionnelle |
| Décision d’accès | Refus en cas de compte/groupe/cours inactif, hors horaire, ou réponse réseau non confirmée; adaptateur physique absent | Décision métier et état réseau non exercés via les routes HTTP; aucune preuve d’application réelle côté MikroTik |
| En-têtes HTTP | CSP, anti-iframe, `nosniff`, referrer policy; `no-store` pour l’API; politique des permissions | HSTS à définir uniquement avec TLS/proxy correctement configuré; revue CSP en navigateur nécessaire |
| Secrets de production | Démarrage bloqué si secret faible/par défaut, mot de passe bootstrap par défaut, base non PostgreSQL ou adaptateur autre que `dry_run` | `.env` WSL est vide; il faut provisionner les secrets hors dépôt avant recette; gestionnaire de secrets non intégré |
| Données et journalisation | Événements d’audit, détails limités, purge optionnelle; aucune clé réseau renvoyée par l’API | Politique de conservation à approuver; contrôle d’accès PostgreSQL, chiffrement des sauvegardes, alertes et export SIEM à définir |
| Dépendances et livraison | Dépendances déclarées dans `pyproject.toml`; conteneur applicatif configuré sans root, en lecture seule, avec capacités supprimées et contrôle de santé | Pas de lockfile, SBOM, analyse CVE, scan SAST/DAST ni pipeline CI vérifié dans cette revue; configuration conteneur modifiée mais image non construite |
| Résilience et exploitation | expiration/révocation suivies; procédure de sauvegarde/restauration présente | Sauvegarde/restauration jamais exécutée; comportement DB indisponible, concurrence et reprise à tester |

## Comparaison avec des projets établis

### PacketFence

PacketFence est un NAC complet : portail captif, enregistrement et cycle de vie des appareils, isolation/remédiation, 802.1X et enforcement via équipements réseau/RADIUS. Sa documentation décrit l’architecture, les VLAN d’enregistrement, les certificats TLS pour portail et RADIUS, les intégrations et la mise en cluster.

**Points forts par rapport au projet** : couverture réseau nettement plus complète; intégrations multi-constructeurs et 802.1X/RADIUS; procédures de certificats et déploiement; maturité opérationnelle et options de haute disponibilité décrites.

**Limites pour ce besoin** : PacketFence vise un NAC généraliste. Les règles universitaires précises (emploi du temps par groupe, cours, personnel) demanderaient une intégration ou une personnalisation. Son architecture multi-services et ses scénarios de clustering augmentent la charge de déploiement et d’exploitation; c’est une inférence tirée de la portée et des prérequis décrits par sa documentation, pas un défaut de sécurité démontré.

### FreeRADIUS

FreeRADIUS est un moteur AAA/RADIUS, avec prise en charge d’EAP, dont EAP-TLS, PEAP et TTLS; sa documentation recommande RadSec lorsque possible pour protéger le transport.

**Points forts par rapport au projet** : implémentation dédiée du protocole RADIUS et des échanges AAA; options d’authentification réseau standardisées; réglages fins et documentation de sécurité du transport.

**Limites pour ce besoin** : FreeRADIUS n’est pas à lui seul un portail universitaire ni une interface CRUD de groupes/cours/horaires. Il faut lui adjoindre une source d’identités/politiques, une interface de gestion et éventuellement un portail; cela relève de sa portée, pas d’une faiblesse du serveur.

### Projet actuel

**Atouts** : modèle et règles adaptés au cahier des charges local; gestion des groupes et horaires; exceptions datées; journal d’audit; interface légère; simulateur utilisable sans matériel; séparation explicite entre admissibilité métier et confirmation réseau; mode `dry_run` sûr par défaut. Le projet est plus simple à adapter au besoin universitaire que les deux briques générales.

**Faiblesses principales face aux références** : il n’est pas encore un NAC/AAA de production; pas d’intégration RADIUS, 802.1X, RadSec ni enforcement réel; pas de MFA ni fédération institutionnelle; limitation des tentatives uniquement en mémoire; pas d’environnement multi-instance testé, de CI de sécurité, de SBOM ou d’analyse des dépendances; migration PostgreSQL et routes HTTP non vérifiées à l’exécution; sauvegarde/restauration non répétées. La robustesse et le niveau de sécurité effectif sont donc encore inférieurs à ceux d’une plateforme établie et exploitée.

## Ce qui différencie le projet et sa valeur pour l’université

Il serait inexact de dire que ce projet est globalement meilleur ou plus important que PacketFence ou FreeRADIUS : ces solutions ont une couverture réseau et une expérience d’exploitation plus vastes. La différence est sa **spécialisation métier**. Le projet représente directement les règles universitaires du cahier des charges : groupe d’étudiants, formation et niveau, cours ou TP en cours, exceptions temporaires, statut du compte, motif de refus et audit de la décision.

Cette spécialisation peut le rendre **plus pertinent pour le besoin précis de l’université** : elle évite de détourner un NAC généraliste pour représenter les horaires académiques. Le simulateur permet une recette sans matériel et le moteur de décision est séparé de l’adaptateur réseau. Ce sont des avantages d’adéquation et de facilité d’évolution; ils ne compensent pas encore l’absence d’intégration réseau réelle, de haute disponibilité et de validations de sécurité en exploitation.

Une architecture possible consiste à conserver ce projet comme moteur de règles universitaires et interface, et à déléguer l’authentification/enforcement à FreeRADIUS ou PacketFence après étude. Il faudra confirmer les API, attributs et le modèle de session compatibles avec le MikroTik choisi; cette compatibilité n’est pas démontrée aujourd’hui.

## Priorités avant toute mise en service

1. Faire tourner les tests unitaires/API et les migrations sur PostgreSQL avec les dépendances déjà approuvées pour WSL; tester CSRF, sessions, permissions et limitation de tentatives.
2. Ajouter un stockage partagé et persistant aux tentatives d’authentification, puis mesurer les limites face à des identifiants distribués.
3. Ajouter une authentification institutionnelle (OIDC/SAML selon l’université) ou MFA pour les administrateurs; établir le processus de changement/récupération des mots de passe.
4. Définir TLS et proxy de confiance, compte PostgreSQL à privilèges minimaux, sauvegardes chiffrées, conservation et surveillance.
5. Ajouter une chaîne CI reproductible : tests, migration PostgreSQL, analyse statique, audit des dépendances, génération SBOM et scan d’image.
6. Évaluer avec le responsable réseau si le bon choix est l’intégration de ce portail avec RADIUS/FreeRADIUS ou PacketFence, plutôt que d’écrire une commande RouterOS directe. Ne connecter aucun routeur avant le laboratoire et la revue des droits techniques.

## Sources officielles consultées

- [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/), [ASVS 5.0.0](https://asvs.owasp.org/) et [explication des niveaux](https://devguide.owasp.org/en/08-culture-process/04-asvs/)
- [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html), [CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), [Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [FastAPI — hachage et authentification](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/), [Starlette — SessionMiddleware](https://www.starlette.io/middleware/)
- [PostgreSQL — privilèges](https://www.postgresql.org/docs/current/ddl-priv.html)
- [MikroTik — services RouterOS](https://help.mikrotik.com/docs/spaces/ROS/pages/103841820/Services), [MikroTik — API REST](https://help.mikrotik.com/docs/spaces/ROS/pages/47579162/REST+API)
- [PacketFence — guide d’installation](https://www.packetfence.org/doc/PacketFence_Installation_Guide.html), [guide développeur](https://www.packetfence.org/doc/PacketFence_Developers_Guide.html)
- [FreeRADIUS — sécurité réseau](https://www.freeradius.org/documentation/freeradius-server/4.0.0/troubleshooting/network/security.html), [EAP](https://www.freeradius.org/documentation/freeradius-server/4.0.0/reference/raddb/mods-available/eap.html)
