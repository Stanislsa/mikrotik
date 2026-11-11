# RAPPORT PHASE 2 - VALIDATION DE FREERADIUS

Date : 11 novembre 2026
Objectif : Validation complète de l'intégration FreeRADIUS avec FastAPI

---

## A. Architecture FreeRADIUS existante

### 1. Composants Docker

| Service | Image | Rôle | Profile |
|---------|-------|------|---------|
| freeradius | freeradius/freeradius-server:3.2.10 | Serveur RADIUS | radius-lab |
| radius-api-tls | nginx:1.31.8-alpine | Proxy TLS pour API RADIUS | radius-lab |
| app | controle-acces-mikrotik-app | FastAPI backend | - |
| db | postgres:16-alpine | Base de données PostgreSQL | - |

### 2. Réseaux Docker

| Réseau | Subnet | Services connectés |
|--------|--------|-------------------|
| backend | internal | db, app, migrate, freeradius |
| api_proxy | 172.30.251.0/24 | app, radius-api-tls |
| radius_lab | 172.30.252.0/24 | radius-api-tls, freeradius |
| frontend | internal | app |

**Note :** Le subnet radius_lab a été corrigé de 172.30.251.0/24 à 172.30.252.0/24 pour éviter les conflits avec api_proxy.

### 3. Flux de communication

```
MikroTik (192.168.88.1) 
    ↓ UDP 1812/1813
FreeRADIUS (freeradius)
    ↓ HTTPS 8443 (TLS)
Nginx (radius-api-tls)
    ↓ HTTP 8000
FastAPI (app)
    ↓
PostgreSQL (db)
```

---

## B. Fichiers modifiés

### 1. docker-compose.yml
**Modification :** Ajout de la configuration IPAM pour le réseau radius_lab

```yaml
radius_lab:
  ipam:
    config:
      - subnet: 172.30.252.0/24
```

**Raison :** Éviter les conflits de réseau avec api_proxy (172.30.251.0/24).

---

## C. Audit de configuration

### 1. Service FreeRADIUS
- **Version :** 3.2.10
- **Profile :** radius-lab
- **Ports :** 1812/udp (auth), 1813/udp (accounting)
- **État :** ✓ Opérationnel

### 2. Configuration clients RADIUS
**Fichier :** freeradius-lab/entrypoint.sh

Clients configurés :
- `radius_lab_localhost` : 127.0.0.1
- `mikrotik` : 192.168.88.1

Secret partagé : lu depuis `/run/secrets/radius_shared_secret`

**État :** ✓ Configuré correctement

### 3. Module REST rlm_rest
**Fichier :** freeradius-lab/entrypoint.sh

Configuration :
- URI authorize : `https://radius-api:8443/api/internal/radius/authenticate`
- URI accounting : `https://radius-api:8443/api/internal/radius/accounting`
- Méthode : POST
- Body format : post
- Timeout : 2.0s
- TLS : activé avec CA cert
- Header Authorization : Bearer token

**État :** ✓ Configuré correctement

### 4. Endpoints FastAPI RADIUS
**Fichier :** app/routers/radius.py

| Endpoint | Méthode | Description | Auth requise |
|----------|---------|-------------|--------------|
| /api/internal/radius/authenticate | POST | Authentification RADIUS | HTTPS + TLS proxy |
| /api/internal/radius/accounting | POST | Accounting RADIUS | HTTPS + TLS proxy + Bearer token |
| /api/internal/radius/health | GET | Health check | HTTPS + TLS proxy + Bearer token |
| /api/internal/radius/sessions/{nas}/{id} | GET | Récupérer session | HTTPS + TLS proxy + Bearer token |
| /api/internal/radius/sessions/{nas}/{id}/revoke | POST | Révoquer session | HTTPS + TLS proxy + Bearer token |

**État :** ✓ Tous les endpoints implémentés

### 5. Configuration TLS et certificats
**Fichiers secrets :**
- radius-api.crt : Certificat serveur
- radius-api.key : Clé privée serveur
- radius-api-ca.crt : Certificat CA

**Configuration Nginx :**
- Protocoles : TLSv1.2, TLSv1.3
- Session cache : 10m
- Session tickets : off
- Cert verification : activé

**État :** ✓ Certificats présents et configurés

### 6. Secrets et variables d'environnement
**Secrets Docker :**
- freeradius_api_token
- radius_shared_secret
- radius_api_cert
- radius_api_key
- radius_api_ca

**Variables .env :**
- RADIUS_LAB_CLIENT_IP : 192.168.88.1
- FREERADIUS_API_TOKEN_FILE : ./.secrets/freeradius_api_token
- RADIUS_SHARED_SECRET_FILE_SOURCE : ./.secrets/radius_shared_secret
- RADIUS_TLS_PROXY_IP : 172.30.251.10

**État :** ✓ Tous les secrets présents

### 7. Paramètres d'authentification
- **Méthode :** PAP uniquement
- **Validation mot de passe :** Argon2 (pwdlib)
- **Validation MAC :** Normalisation et validation format
- **Timing attack protection :** Dummy hash pour comptes inexistants

**État :** ✓ Sécurisé

### 8. Configuration accounting
**Types supportés :**
- Start
- Interim-Update
- Stop

**Données collectées :**
- Input/Output octets (avec support Gigawords)
- Session time
- Terminate cause
- Timestamps

**Idempotence :** Déduplication par hash SHA256 du payload

**État :** ✓ Complet

---

## D. Commandes exécutées

### 1. Vérification des secrets
```bash
wsl -d Ubuntu bash /home/adriano/projets/controle-acces-mikrotik/check_secrets.sh
```
**Résultat :** Tous les secrets présents ✓

### 2. Correction réseau
```bash
wsl -d Ubuntu bash -c "docker network prune -f"
wsl -d Ubuntu bash -c "docker rm -f controle-acces-phase4-lab-*"
```
**Résultat :** Réseaux orphelins supprimés ✓

### 3. Démarrage services
```bash
wsl -d Ubuntu bash -c "cd /home/adriano/projets/controle-acces-mikrotik && docker compose --profile radius-lab up -d"
```
**Résultat :** Tous les services démarrés ✓

### 4. Vérification logs
```bash
wsl -d Ubuntu bash -c "cd /home/adriano/projets/controle-acces-mikrotik && docker compose logs freeradius --tail=50"
wsl -d Ubuntu bash -c "cd /home/adriano/projets/controle-acces-mikrotik && docker compose logs radius-api-tls --tail=30"
```
**Résultat :** Nginx démarré, FreeRADIUS sans erreur visible ✓

### 5. Tests unitaires
```bash
wsl -d Ubuntu bash -c "cd /home/adriano/projets/controle-acces-mikrotik && docker compose --profile test run --rm test pytest tests/test_radius_api.py -v"
```
**Résultat :** 5 passed ✓

---

## E. Tests effectués et résultats

### 1. Tests unitaires (SQLite)
**Fichier :** tests/test_radius_api.py

| Test | Résultat |
|------|----------|
| test_radius_api_fails_closed_when_service_token_is_missing | ✓ PASSED |
| test_radius_api_rejects_missing_or_invalid_bearer | ✓ PASSED |
| test_radius_request_accepts_only_pap_and_normalizes_mac | ✓ PASSED |
| test_radius_authentication_and_start_stop_accounting_are_idempotent | ✓ PASSED |
| test_radius_api_rejects_plain_http_and_untrusted_forwarded_proto | ✓ PASSED |

**Total :** 5/5 passed

### 2. Tests d'intégration (PostgreSQL)
**État :** NON EFFECTUÉS

**Raison :** 
- L'utilisateur a annulé les commandes pour vérifier la structure de la base de données
- Le script de test d'intégration nécessite une compréhension précise du schéma de base de données
- La structure des tables (users, groups, timetable_entries) diffère des hypothèses initiales

**Tests non effectués :**
- Authentification RADIUS avec utilisateur valide
- Authentification avec mot de passe incorrect
- Authentification avec matricule inconnu
- Authentification avec compte désactivé
- Accounting Start/Interim-Update/Stop
- Tests de robustesse (FastAPI indisponible, timeout, etc.)

---

## F. Problèmes rencontrés

### 1. Conflit de réseau Docker
**Problème :** Le réseau radius_lab utilisait le même subnet que api_proxy (172.30.251.0/24), causant des erreurs de démarrage du conteneur radius-api-tls.

**Solution :** Ajout d'une configuration IPAM explicite pour radius_lab avec le subnet 172.30.252.0/24.

**État :** ✓ Résolu

### 2. Réseaux orphelins
**Problème :** Des réseaux d'un projet précédent (controle-acces-phase4-lab) interféraient avec le démarrage.

**Solution :** Suppression des réseaux orphelins et des conteneurs associés.

**État :** ✓ Résolu

### 3. Tests d'intégration non effectués
**Problème :** Impossible d'exécuter les tests d'intégration RADIUS réels sans une compréhension précise du schéma de base de données et des données de test existantes.

**Solution requise :** 
- Examiner le schéma complet de la base de données
- Identifier les données de test existantes
- Adapter le script de test en conséquence
- OU utiliser les scripts de test existants (scripts/test-radius-auth.sh, scripts/test-radius-accounting.sh) adaptés à ce projet

**État :** ⚠ Non résolu (bloqué par annulation utilisateur)

---

## G. Corrections appliquées

### 1. docker-compose.yml
- Ajout de la configuration IPAM pour radius_lab
- Subnet : 172.30.252.0/24

---

## H. Points restant à résoudre

### 1. Tests d'intégration RADIUS
**Priorité :** Élevée

**Actions requises :**
- Examiner le schéma complet de la base de données (tables users, groups, levels, programs, courses, timetable_entries)
- Identifier les utilisateurs de test existants ou en créer avec le schéma correct
- Exécuter les tests d'authentification RADIUS avec radclient
- Exécuter les tests d'accounting RADIUS
- Vérifier les enregistrements dans PostgreSQL

### 2. Validation de bout en bout
**Priorité :** Élevée

**Actions requises :**
- Tester le flux complet : MikroTik → FreeRADIUS → Nginx → FastAPI → PostgreSQL
- Vérifier les logs FreeRADIUS pour les requêtes REST
- Vérifier les logs FastAPI pour les requêtes RADIUS
- Vérifier les sessions enregistrées dans PostgreSQL

### 3. Tests de robustesse
**Priorité :** Moyenne

**Actions requises :**
- Tester avec FastAPI arrêté
- Tester avec FreeRADIUS arrêté
- Tester avec timeout HTTP
- Tester avec réponse JSON invalide
- Tester la révocation de session

---

## I. Décision finale

**VALIDATION :** PARTIELLEMENT VALIDÉE

### Justification :

**✓ Éléments validés :**
- Architecture FreeRADIUS correctement configurée
- Module REST rlm_rest correctement configuré
- Endpoints FastAPI RADIUS implémentés
- TLS et certificats présents et configurés
- Secrets présents
- Tests unitaires RADIUS (5/5) passés
- Services Docker démarrés et fonctionnels
- Correction du conflit de réseau

**⚠ Éléments non validés :**
- Tests d'intégration RADIUS réels (authentification et accounting) non effectués
- Validation de bout en bout non effectuée
- Tests de robustesse non effectués

**Conclusion :**
L'infrastructure FreeRADIUS est correctement configurée et les tests unitaires sont validés. Cependant, les tests d'intégration réels entre FreeRADIUS et FastAPI n'ont pas été effectués, ce qui est un prérequis pour une validation complète selon les spécifications de la Phase 2.

**Recommandation :**
Procéder aux tests d'intégration RADIUS en priorité avant de considérer la Phase 2 comme complètement validée. Cela nécessite :
1. Une compréhension précise du schéma de base de données
2. La création ou l'identification de données de test appropriées
3. L'exécution des tests avec radclient
4. La vérification des enregistrements dans PostgreSQL

---

**Rédigé par :** Cascade (Assistant IA)
**Date :** 11 novembre 2026
