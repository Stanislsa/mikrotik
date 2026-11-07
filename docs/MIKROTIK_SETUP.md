# Diagnostic et préparation du MikroTik hAP ac²

## État

Guide préparatoire. Aucun changement du routeur n’a été effectué. Le modèle hAP ac² est supporté par RouterOS, mais la version exacte, l’adresse, les interfaces, les règles et les services de l’équipement concerné doivent être relevés avant de choisir la configuration.

## Phase 1 — Diagnostic WinBox en lecture seule

1. Ouvrir WinBox et identifier l’équipement avec la MAC `48:8F:5A:CD:33:52`; ne pas utiliser cette valeur comme adresse IP.
2. Relever dans **System → Resources** le modèle, RouterOS, architecture, mémoire et stockage.
3. Relever dans **IP → Addresses**, **IP → Routes**, **IP → DHCP Server**, **IP → DNS** et **Interfaces** les réseaux et l’état des interfaces.
4. Relever dans **Wireless/WiFi** et **Bridge** les radios, SSID, ponts et ports sans fil/Ethernet.
5. Lire **IP → HotSpot**, profils, serveurs et utilisateurs existants; ne pas activer ni modifier ces éléments pendant le diagnostic.
6. Lire **IP → RADIUS**, **IP → Services**, **IP → Firewall → Filter Rules** et **NAT**. Masquer mots de passe, secrets, clés, certificats privés et adresses publiques avant partage.
7. Confirmer le chemin de secours WinBox. Le PC étant actuellement en Wi-Fi, ne pas appliquer de changement qui pourrait couper cette liaison.

## Phase 2 — Décisions à prendre au laboratoire

- Interface/bridge et sous-réseau HotSpot, SSID et méthode d’authentification.
- Adresse de FreeRADIUS et de FastAPI, routage, filtrage, DNS et certificats.
- HotSpot local avec RADIUS; pas de compte HotSpot permanent autonome qui contournerait les horaires.
- RadSec si la version et les certificats le permettent; sinon justification et confinement du transport RADIUS.
- Compte API RouterOS dédié, droits minimaux et restriction `/ip service` + pare-feu à l’adresse du serveur.
- Session-Timeout et Accounting; procédure Disconnect-Message ou suppression HotSpot ciblée, avec vérification après action.

## Commandes

Aucune commande de configuration n’est fournie comme prête à exécuter. Une proposition propre au routeur sera préparée uniquement après le diagnostic, avec pour chaque commande son objectif, le risque, une sauvegarde exportée sans secrets, un retour arrière et la validation de l’utilisateur. Ne pas utiliser reset, ne pas supprimer de configuration existante et ne pas ouvrir un service à Internet.

## Sauvegarde et retour arrière

Avant une phase de modification approuvée, faire une sauvegarde binaire et un export texte masquant les secrets, les télécharger vers un emplacement protégé, puis confirmer la méthode de restauration et l’accès WinBox de secours. Les sauvegardes ne doivent pas être déposées dans le dépôt du projet.
