# FreeRADIUS — configuration cible de laboratoire

## Version et modules

Cible : FreeRADIUS branche 3.2; version stable et image officielle à épingler au build après vérification exacte du tag/digest. Ne pas copier les exemples v4 dans une configuration v3. Les notes officielles annoncent 3.2.10 en juin 2026 avec un accent sécurité; revérifier les avis au build.

Modules nécessaires : listeners auth/accounting, client NAS autorisé explicitement, `rlm_rest` vers FastAPI et politique PAP. Pas de SQL RADIUS direct à PostgreSQL dans cette étape.

## Délégation PAP

Appeler `rlm_rest` seulement si User-Password est présent. POST URL-encodé (`body = post`) vers `/api/internal/radius/authenticate` avec User-Name, User-Password et attributs NAS requis. Le 200 renvoie des attributs FreeRADIUS v3 au format JSON `control:Auth-Type` et `reply:Session-Timeout`; 401 devient un refus. Ajouter le Bearer de service via un secret d’environnement distinct. TLS utilise le CA interne et vérifie certificat et nom d’hôte; aucune option qui accepte un certificat invalide.

HTTP 200 signifie accepté uniquement après vérification Argon2, compte actif et décision universitaire; HTTP 401 signifie rejet. Timeout, certificat invalide, connexion impossible, 5xx ou réponse mal formée doivent échouer fermés. Régler et tester le délai REST sous le timeout NAS.

Le mot de passe est transitoire en mémoire. Désactiver auth_goodpass/auth_badpass, détail PAP et tout log du corps REST; ne jamais journaliser User-Password, Authorization ou secret RADIUS. Contrôler la configuration de suppression des secrets pour l’image et version retenues.

## Accounting et RadSec

Envoyer Start/Interim-Update/Stop par POST URL-encodé à `/api/internal/radius/accounting`; HTTP 204 après validation/déduplication. Préserver NAS-Identifier, NAS-IP, Acct-Session-Id, User-Name, Calling-Station-Id, Framed-IP, Session-Time, compteurs et Terminate-Cause.

RouterOS documente RadSec; FreeRADIUS 3.2 prend en charge RADIUS/TLS. Exiger validation CN/SAN mutuelle. RadSec n’est pas activé par cette documentation; UDP ne doit rester que dans le réseau de laboratoire protégé si RadSec est indisponible.

## Validation

Sur le binaire exact : vérification syntaxique FreeRADIUS, puis tests radclient PAP (succès, rejet, API indisponible, certificat invalide, délai, accounting répété). Vérification syntaxique seule ne prouve pas un échange runtime. Aucun démarrage routeur ni réseau réel n’est effectué.
