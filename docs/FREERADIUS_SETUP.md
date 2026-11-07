# FreeRADIUS — intégration cible

## Fonction

FreeRADIUS sera le serveur AAA entre HotSpot et le moteur métier FastAPI. Il n’est pas installé ou configuré dans le projet à ce stade.

## Flux prévu

- RouterOS HotSpot envoie Authentication-Request à FreeRADIUS; RadSec/TLS est préféré si RouterOS et le serveur le prennent en charge.
- FreeRADIUS vérifie l’origine NAS, le secret/certificat, le nom d’utilisateur et appelle un endpoint HTTPS interne FastAPI.
- L’endpoint réutilise l’authentification Argon2 et le moteur `evaluate_access`. Il ne retourne aucun accès par défaut et ne journalise pas le mot de passe.
- Access-Accept porte une durée limitée à l’échéance métier; Access-Reject couvre identifiants incorrects, compte désactivé, horaire invalide ou panne.
- Accounting Start/Interim/Stop permet d’enregistrer et de réconcilier l’état réseau. Le Disconnect-Message sert à la révocation si disponible et testé.

## Compatibilité des mots de passe

RouterOS HotSpot utilise CHAP par défaut. Un hash Argon2 seul ne permet pas de répondre à un challenge CHAP générique, car le serveur ne connaît pas le mot de passe en clair. Ne pas remplacer Argon2 par un stockage en clair. La méthode portal/PAP sécurisée et RadSec doit être prouvée dans le laboratoire sur la version RouterOS et FreeRADIUS retenue; les identifiants doivent rester dans TLS sur le chemin navigateur et RadSec sur le chemin routeur-RADIUS.

## Mesures de sécurité

- Ne déclarer comme client RADIUS que le hAP depuis son adresse relevée; secret unique fort ou certificat mutuel RadSec.
- Filtrer UDP/TCP RADIUS selon le transport retenu, éviter Internet public et autoriser seulement les adresses nécessaires.
- Protéger le REST FastAPI par TLS validé et authentification machine à machine (préférence mTLS); rotation du secret/certificat.
- Réponses RADIUS fermées par défaut, délais courts, limitation de requêtes et journalisation sans données d’authentification.
- Stocker secrets/certificats hors dépôt; leur donner des droits fichiers restreints.

## Déploiement

La version FreeRADIUS, les paquets et le format `rlm_rest` (v3.x/v4.x diffèrent) sont à choisir avant d’écrire une configuration exécutable. Aucune dépendance ou service ne doit être installé/démarré dans cette phase. Tester la configuration avec l’outil de validation de FreeRADIUS, puis utiliser des comptes fictifs dans un laboratoire isolé.
