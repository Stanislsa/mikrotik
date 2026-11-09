# Contrat FastAPI–FreeRADIUS

## Statut

Contrat interne de laboratoire. Routes sous `/api/internal/radius`, absentes d’OpenAPI public; elles exigent un jeton machine et HTTPS avec validation de certificat. Ne pas les publier sur Internet.

HotSpot utilise `User-Name` (matricule) et `User-Password` PAP. CHAP n’est pas accepté : le backend ne stocke que des hashes Argon2 et ne peut pas recalculer un challenge CHAP.

## Endpoints

| Route | Fonction |
|---|---|
| POST `/authenticate` | Vérifie PAP, utilisateur actif et appelle exclusivement `evaluate_access`; prépare la session et calcule Session-Timeout |
| POST `/accounting` | Start, Interim-Update, Stop idempotents |
| GET `/sessions/{nas}/{acct_session_id}` | État expurgé d’une session connue |
| POST `/sessions/{nas}/{acct_session_id}/revoke` | Révocation; confirmé uniquement après confirmation RouterOS |
| GET `/health` | Healthcheck interne sans données utilisateur |

Chaque appel exige `Authorization: Bearer <jeton-service>` comparé en temps constant. Schémas Pydantic stricts, validation IP/MAC/longueurs. Erreur technique ne vaut jamais acceptation.

## Authentification

Entrée compatible avec `rlm_rest` en `body = post` (`application/x-www-form-urlencoded`) et noms d’attributs RADIUS : User-Name, User-Password, NAS-Identifier, NAS-IP-Address, Acct-Session-Id, Calling-Station-Id, Called-Station-Id et Framed-IP-Address. JSON n’est accepté qu’en adaptateur de test. Le mot de passe est un champ SecretStr transitoire, jamais renvoyé ni journalisé.

HTTP 200 renvoie les attributs attendus par `rlm_rest` : `control:Auth-Type := Accept` et `reply:Session-Timeout := n`. HTTP 401 = identifiants ou politique refusés; HTTP 503 = dépendance en panne et FreeRADIUS doit échouer fermé. Session-Timeout est un entier positif borné à la prochaine fin retournée par la décision métier; moins d’une seconde signifie refus.

## Accounting

Corps POST URL-encodé avec User-Name, NAS-Identifier/NAS-IP-Address, Acct-Session-Id, Acct-Status-Type, Event-Timestamp, Acct-Session-Time, Framed-IP-Address, Calling-Station-Id, compteurs Acct-Input/Output-Octets et Gigawords, Acct-Terminate-Cause. HTTP 204 signifie accepté ou déjà traité. La clé de déduplication SHA-256 porte sur les attributs normalisés et exclut les secrets. Start confirme la ligne `pending`; Interim actualise uniquement une session connue; Stop clôt. Un Interim tardif ne réactive jamais une session terminale.

## Consultation et révocation

La réponse contient matricule, NAS, ID réseau, état, heures, IP/MAC et motif de fermeture. En cas de session introuvable ou de suppression non confirmée sur RouterOS, conserver `revoke_pending`; ne pas annoncer un succès réseau.
