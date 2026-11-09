# Sessions, accounting, expiration et révocation

## Identité

Clé de rapprochement : NAS-Identifier + Acct-Session-Id; le matricule relie la session à `users.id`. IP, MAC, NAS-IP, heures, compteurs et motif d’arrêt sont des données de suivi, pas des secrets.

## Cycle

1. À Access-Accept, créer/retrouver une session `pending`, liée au NAS et à l’ID, avec expiration au plus tard à la fin retournée par `evaluate_access`.
2. Accounting Start la passe `active`. Interim actualise les compteurs et l’heure, sans modifier la décision métier ni prolonger l’expiration.
3. Stop clôt la session et conserve Acct-Terminate-Cause. Un Stop répété est idempotent.
4. À expiration, lancer la révocation; marquer la clôture uniquement sur confirmation. Sinon garder `revoke_pending` pour réconciliation.
5. Les modifications/annulations d’horaire utilisent les services de révocation académiques existants.

Une panne avant Start laisse une session en attente; une perte de Stop est réparée au prochain Start ou par réconciliation avec HotSpot Active. Les sessions inconnues ne sont jamais supposées autorisées. Un Interim tardif après Stop n’ouvre pas de nouveau la session.

## Idempotence et confirmation

Un index unique protège le couple NAS-Identifier/Acct-Session-Id. Les événements d’accounting utilisent une empreinte SHA-256 de champs normalisés; une retransmission identique ne crée pas d’événement doublé. L’empreinte exclut les identifiants d’authentification.

Un Accounting Stop confirme que le NAS a terminé la session. Un résultat `revoke_pending` ou HTTP 202 n’est pas une révocation confirmée. L’adaptateur RouterOS doit retirer la session HotSpot exacte puis relire l’état avant de conclure.
