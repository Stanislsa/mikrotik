# =============================================================================
# PROPOSITION DE CONFIGURATION - COMPTE DE SERVICE
# =============================================================================
# Fichier : 02-service-account-proposal.rsc
# Cible REST : RouterOS 7.1beta4 ou ultérieur; permissions à revoir selon la version.
# Objectif : Créer un compte de service dédié à l'application FastAPI
# =============================================================================
#
# ATTENTION : Ce script est une PROPOSITION. Ne pas l'exécuter sans avoir :
# 1. Compris chaque commande
# 2. Remplacé le mot de passe par un mot de passe robuste
# 3. Sauvegardé la configuration actuelle
# 4. Vérifié les permissions nécessaires
#
# Le compte de service doit avoir des permissions minimales pour les opérations
# requises par l'adaptateur RouterOS REST.
#
# Opérations requises :
# - Lecture : /system/resource (health check)
# - Lecture : /ip/hotspot/active (liste des sessions actives)
# - Suppression : /ip/hotspot/active/{id} (révocation de session)
# =============================================================================

# =============================================================================
# ÉTAPE 1 : Création du groupe de permissions
# =============================================================================
# Le groupe "api-service" définit les permissions minimales nécessaires.
# Les permissions sont basées sur les droits RouterOS standard.

# INERTE — exemple uniquement, à valider avant usage : /user group
# INERTE — exemple uniquement, à valider avant usage : add name=api-service policy=api,read,test,winbox,ftp,reboot,write,sniff,sensitive

# Note : l'ancien ensemble de permissions était excessif et n'est pas conservé.
#
# Permissions expliquées :
# - api : Permet l'accès à l'API
# - read : Permet la lecture des données (nécessaire pour /ip/hotspot/active)
# - test : Permet les commandes de test (ping, traceroute)
# - winbox : Permet l'accès WinBox (optionnel)
# - ftp : Permet l'accès FTP (optionnel)
# - reboot : Permet le redémarrage (optionnel, à retirer si non nécessaire)
# - write : Permet l'écriture (nécessaire pour DELETE /ip/hotspot/active)
# - sniff : Permet le capture de paquets (optionnel, à retirer si non nécessaire)
# - sensitive : Permet l'accès aux données sensibles (optionnel)

# =============================================================================
# ÉTAPE 2 : Création du compte de service
# =============================================================================
# IMPORTANT : Remplacer <MOT_DE_PASSE_ROBUSTE> par un mot de passe robuste
# d'au moins 16 caractères, avec lettres majuscules/minuscules, chiffres et
# caractères spéciaux.
#
# Exemple de mot de passe robuste : Xk9#mP2$vL8@qR4

# INERTE — exemple uniquement, à valider avant usage : /user
# INERTE — exemple uniquement, à valider avant usage : add name=api-service group=api-service password=<MOT_DE_PASSE_ROBUSTE> comment="Compte de service pour FastAPI"

# =============================================================================
# ÉTAPE 3 : Vérification
# =============================================================================
# Vérifier que le compte a été créé avec les bonnes permissions.

# INERTE — exemple uniquement, à valider avant usage : /user print
# INERTE — exemple uniquement, à valider avant usage : /user group print

# =============================================================================
# ÉTAPE 4 : Test de connexion (optionnel)
# =============================================================================
# Tester la connexion avec le nouveau compte avant de l'utiliser dans l'application.
#
# Dans WinBox ou Terminal :
# /user login
# Username: api-service
# Password: <MOT_DE_PASSE_ROBUSTE>
#
# Ou tester via API REST après configuration TLS :
# curl --cacert CA-AccessControl.crt -u api-service:<MOT_DE_PASSE_ROBUSTE> \
#   https://192.168.88.1:443/rest/system/resource

# =============================================================================
# INSTRUCTIONS POST-INSTALLATION
# =============================================================================
#
# 1. Configurer l'application FastAPI dans .env :
#    ROUTER_USERNAME=api-service
#    ROUTER_PASSWORD=<MOT_DE_PASSE_ROBUSTE>
#
# 2. Ne jamais committer le mot de passe dans Git
# 3. Stocker le mot de passe dans un gestionnaire de secrets
# 4. Documenter le mot de passe dans un endroit sécurisé
#
# =============================================================================
# RISQUES ET MITIGATIONS
# =============================================================================
#
# Risque : Permissions trop larges
# Mitigation : Réviser les permissions après tests fonctionnels
#
# Risque : Mot de passe faible
# Mitigation : Utiliser un générateur de mot de passe robuste
#
# Risque : Compte compromis
# Mitigation : Rotation régulière du mot de passe, surveillance des logs
#
# =============================================================================
# RETOUR ARRIÈRE
# =============================================================================
#
# Pour supprimer le compte de service :
#
# /user remove [find name=api-service]
# /user group remove [find name=api-service]
#
# =============================================================================
