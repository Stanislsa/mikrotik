# Intégration MikroTik

Ce guide décrit la configuration et l’intégration du hAP ac² avec l’application. Les fichiers de `mikrotik/config/` sont des propositions de configuration à examiner commande par commande. Ils ne doivent pas être importés en bloc : l’interface, la version RouterOS, les adresses, les certificats et les règles existantes doivent être confirmés sur le matériel avant toute modification.

## État relevé pendant le projet

Les captures et commandes communiquées pendant la configuration indiquent :

- Modèle hAP ac², RouterOS 6.49.19.
- Le routeur utilise la radio 5 GHz comme liaison Wi-Fi amont vers le mini-routeur YAS. `wlan1` diffuse le réseau local et est rattaché au bridge avec les ports LAN.
- Le réseau local observé est `192.168.88.0/24`, avec le routeur en `192.168.88.1`.
- L’ordinateur connecté au Wi-Fi du MikroTik a obtenu `192.168.88.254`; WSL a été configuré en réseau « mirrored » pour atteindre ce réseau.
- Un certificat CA et un certificat de service API SSL ont été créés. Le service API SSL utilise TCP 8729.
- Un compte de service `app-router-check` a été placé dans un groupe à politique API limitée. Le contrôle de santé depuis le conteneur a répondu `status=ok`, `mode=real`, `protocol=api_ssl`. La lecture des sessions a répondu `active_sessions=0` à cet instant.
- FreeRADIUS a démarré dans le profil Docker `radius-lab`, et une entrée RADIUS pointant vers `192.168.88.254` a été montrée dans WinBox. Le serveur HotSpot `hotspot1` sur `bridge` a également été créé.

Ces constats sont un relevé de travail, pas un certificat de recette complète. Les captures fournies montrent aussi que l’option **Use RADIUS** du profil HotSpot était décochée à un moment donné. Il faut confirmer son état actuel, le test d’authentification RADIUS bout en bout, l’accounting, l’expiration et la révocation d’une session. Le portail captif a été affiché sur ordinateur; le test mobile a rencontré un échec DNS avant l’ouverture du portail (`ERR_NAME_NOT_RESOLVED`).

## Compatibilité des protocoles

Pour RouterOS 6.49.19, l’application utilise l’API native sur TLS :

```env
ROUTER_MODE=real
ROUTER_PROTOCOL=api_ssl
ROUTER_HOST=192.168.88.1
ROUTER_API_SSL_PORT=8729
ROUTER_TLS_CA_FILE=/chemin/vers/CA.crt
```

Renseigner `ROUTER_USERNAME` et `ROUTER_PASSWORD` dans le fichier `.env` ou le gestionnaire de secrets utilisé par le déploiement. Ne jamais mettre un secret dans ce README, dans un script versionné ou dans une capture partagée. Monter le certificat CA dans le conteneur selon la configuration Docker du projet. Ne pas désactiver la vérification TLS.

Le protocole `rest_https` concerne les versions RouterOS 7 compatibles avec l’API REST sur HTTPS. RouterOS 6.49.19 ne fournit pas cette API REST. Ne pas remplacer `api_ssl` par `rest_https` sans mise à niveau préparée et validation préalable.

## Composants du dépôt

- `config/01-tls-certificate-proposal.rsc` : exemple de préparation de certificats.
- `config/02-service-account-proposal.rsc` : proposition de compte de service.
- `config/02-rest-setup-proposal.rsc` : proposition REST réservée à RouterOS compatible (7+).
- `config/03-radius-setup-proposal.rsc` : proposition d’intégration FreeRADIUS.
- `config/04-hotspot-setup-proposal.rsc` : proposition de serveur HotSpot.
- `config/05-service-hardening-proposal.rsc` : proposition de restriction des services.

Ces scripts sont des supports de travail. Leurs hypothèses et paramètres réseau peuvent ne pas correspondre à l’installation courante. Le fichier `02-rest-setup-proposal.rsc` ne s’applique pas tel quel à RouterOS 6.49.19.

## Contrôles avant modification

1. Se connecter à WinBox depuis un chemin d’administration qui restera disponible.
2. Vérifier modèle, version, interfaces, bridge, adresses, DHCP, routage, HotSpot, RADIUS, certificats, services IP et pare-feu.
3. Créer une sauvegarde binaire et un export texte; stocker les fichiers hors du routeur et protéger les secrets qu’ils peuvent contenir.
4. Vérifier les droits du compte API et limiter le service TCP 8729 au seul réseau d’administration nécessaire.
5. Contrôler depuis le routeur puis depuis l’application que FreeRADIUS est réellement joignable en UDP 1812/1813. Une publication de ports Docker ne prouve pas à elle seule la connectivité RADIUS.
6. Changer un seul élément à la fois et conserver une méthode de retour arrière. Sans câble Ethernet, éviter les changements pouvant couper le Wi-Fi, le bridge, DHCP, les adresses ou le pare-feu.

Guides détaillés : [API SSL RouterOS](../docs/ROUTEROS_API_SSL_INTEGRATION.md), [FreeRADIUS](../docs/FREERADIUS_SETUP.md), [HotSpot](../docs/HOTSPOT_SETUP.md), [connectivité laboratoire](../docs/PHASE_E_RADIUS_CONNECTIVITY.md) et [opérations de laboratoire](../docs/PHASE5_OPERATIONS.md).

## Vérifications applicatives

Depuis WSL, à la racine du dépôt, un contrôle de santé peut être lancé ainsi :

```bash
docker compose exec app python -c 'import asyncio; from app.adapters.router_adapter import create_router_adapter; print(asyncio.run(create_router_adapter().health()))'
```

Une réponse `status=ok` confirme la connexion API et la commande de santé couverte par l’adaptateur. Elle ne prouve ni l’authentification d’un étudiant par le HotSpot, ni l’autorisation par RADIUS, ni la révocation d’accès. Faire ces essais dans un laboratoire avec un compte et un client de test, puis consigner les résultats séparément.

Le journal d’événements de l’application (`access_events`) reste une fonction métier nécessaire pour suivre les décisions d’accès et doit rester opérationnel.
