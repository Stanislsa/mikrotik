# HotSpot RouterOS — préparation de laboratoire

## Conditions

Ne pas appliquer ces étapes au hAP ac² actuellement utilisé en Wi-Fi. Relever d’abord RouterOS, device-mode, interfaces/bridge, réseau étudiant isolé, DNS, certificat et accès WinBox de secours. Valider seulement sur un laboratoire distinct.

## Authentification candidate

RouterOS documente `http-chap` comme méthode par défaut; CHAP ne peut pas être vérifié contre un hash Argon2 seul. `http-pap` envoie le mot de passe en clair du client au HotSpot et est interdit hors tunnel chiffré. Candidat : formulaire HotSpot `https` avec certificat correct, puis PAP vers FreeRADIUS. Il faut vérifier l’attribut reçu (User-Password) sur la version exacte avant adoption. La documentation seule ne prouve pas ce comportement précis pour le routeur concerné.

Ne pas activer cookies/mac-cookie, authentification MAC ou trial pour contourner les horaires sans politique distincte.

## Préparation cible

- HotSpot uniquement sur bridge/VLAN étudiant isolé, jamais sur LAN de gestion.
- Nom DNS dédié et certificat valide.
- RADIUS activé seulement pour HotSpot; NAS identifié par IP et secret/certificat dédié.
- Préférer RadSec mutuel si versions et certificats sont compatibles. Sinon UDP 1812/1813 uniquement sur segment privé filtré ou tunnel protégé.
- Accounting Start/Interim/Stop et Session-Timeout borné; pas de compte local permanent qui contourne les horaires.

## Diagnostic futur en lecture seule

Confirmer modèle/RouterOS, device-mode, profils/serveurs HotSpot, RADIUS, certificats, services, bridges/interfaces, routes et règles firewall. Ne pas partager de secret, certificat privé, IP publique ni export brut.
