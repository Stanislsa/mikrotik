# Flux réseau

Ce schéma est une cible. Les sous-réseaux, adresses, ports activés et interfaces réels restent inconnus et ne sont pas inventés ici.

## Flux d’authentification

1. L’appareil étudiant rejoint le SSID autorisé et obtient une adresse DHCP depuis l’infrastructure vérifiée.
2. Le HotSpot bloque le trafic général et présente son portail. Les règles d’exception du portail doivent rester minimales (FastAPI, DNS et certificats uniquement).
3. Le HotSpot transmet la demande à FreeRADIUS. Le routeur est explicitement identifié comme client RADIUS; seul son IP et le secret/certificat prévus sont acceptés.
4. FreeRADIUS appelle l’endpoint privé FastAPI sur HTTPS. FastAPI vérifie l’identité, charge le compte, puis réutilise `evaluate_access` avec l’heure officielle.
5. FastAPI journalise la décision. Si elle est refusée ou si une dépendance est indisponible, FreeRADIUS répond Access-Reject.
6. Si elle est autorisée, FreeRADIUS retourne Access-Accept avec une durée de session bornée par la fin du créneau. Le routeur confirme l’accès en acceptant la session; le système conserve le `Acct-Session-Id` reçu.
7. RADIUS Accounting alimente les événements de début, mise à jour et fin. À expiration, RouterOS doit interrompre la session; une révocation administrative envoie un Disconnect-Message si accepté, sinon utilise une opération HotSpot ciblée vérifiée.

## Flux de gestion

- Application → API RouterOS : seulement depuis l’adresse privée du serveur, sur API-SSL ou REST HTTPS vérifiée, pour santé/inventaire/déconnexion justifiée.
- FreeRADIUS ↔ MikroTik : RadSec avec validation de certificat si confirmé disponible; sinon RADIUS ne doit circuler que dans un réseau de gestion isolé avec filtrage strict. Jamais sur Internet ouvert.
- Étudiant → portail : HTTPS avec certificat valide. Le portail HotSpot ne doit pas transmettre un secret d’administration RouterOS au navigateur.
- Administrateur → WinBox : réseau d’administration séparé si disponible; conserver une voie de secours avant tout test Wi-Fi/HotSpot.

## Flux à interdire

- Internet public → API, API-SSL, WinBox ou RADIUS du MikroTik.
- Navigateur étudiant → identifiants de gestion RouterOS.
- Autorisation affichée comme active sur la seule base d’un Access-Accept envoyé ou d’une ligne écrite en PostgreSQL, sans confirmation réseau adaptée.
- Session illimitée lorsqu’un horaire est absent, invalide ou sans date de fin.
