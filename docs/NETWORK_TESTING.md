# Tests de l’intégration réseau

## Niveaux de preuve

- Tests unitaires simulés : règles, Argon2, API, idempotence, cycle de session et adaptateur mock. Ils ne prouvent aucun échange réseau.
- Tests de conteneurs : FastAPI/PostgreSQL/FreeRADIUS sur réseau Docker isolé et requêtes PAP/accounting synthétiques. Ils ne prouvent pas le comportement matériel.
- Laboratoire RouterOS : équipement ou VM isolé, utilisateur fictif, VLAN/SSID séparé, sauvegarde et secours WinBox. Seul ce test prouve les attributs et comportements de la version ciblée.

## Scénarios requis

1. PAP valide durant un créneau et Session-Timeout ≤ fin du cours.
2. Mot de passe incorrect, compte désactivé, groupe/cours invalide et horaire expiré : Access-Reject.
3. CHAP : rejet explicite sans contournement Argon2.
4. Start/Interim/Stop et retransmissions sans doublons.
5. Interim tardif après Stop ne rouvre pas la session.
6. Fin de créneau et annulation déclenchent révocation; distinguer demandée, confirmée et non confirmée.
7. FastAPI/PostgreSQL indisponibles, FreeRADIUS timeout, CA TLS invalide et jeton absent : refus.
8. RouterOS inaccessible, session introuvable, erreur API, timeout ou suppression non confirmée : aucun succès déclaré.
9. Vérifier les logs pendant authentification : aucun mot de passe, secret partagé, en-tête Authorization ou jeton.
10. Redémarrage NAS, perte de Start/Stop et réconciliation HotSpot Active.

Ne jamais présenter un test simulé ou de conteneur comme preuve du routeur physique.
