# =============================================================================
# PROPOSITION DE CONFIGURATION - RADIUS
# =============================================================================
# Fichier : 03-radius-setup-proposal.rsc
# À revalider sur la version RouterOS installée avant toute saisie.
# Objectif : Configurer le serveur FreeRADIUS pour l'authentification Hotspot
# =============================================================================
#
# ATTENTION : Ce script est une PROPOSITION. Ne pas l'exécuter sans avoir :
# 1. Compris chaque commande
# 2. Remplacé les paramètres réseau
# 3. Établi un chemin IP joignable depuis le routeur (UDP 1812/1813)
# 4. Configuré FreeRADIUS pour accepter le NAS MikroTik
# 5. Sauvegardé la configuration actuelle
#
# CHEMIN RÉSEAU :
# MikroTik (192.168.88.1) → Windows (192.168.88.254) → WSL → Docker → FreeRADIUS
#
# `netsh interface portproxy` ne relaie que TCP : il ne convient pas à RADIUS/UDP.
# Utiliser un réseau routé/bridgé réellement joignable ou un relais UDP vérifié.
#
# Le client RADIUS doit être l'adresse source NAS effectivement observée par le serveur.
# =============================================================================

# =============================================================================
# ÉTAPE 1 : Configuration du serveur RADIUS pour l'authentification
# =============================================================================
# IMPORTANT : Remplacer <FREERADIUS_IP> par l'adresse IP routable depuis le MikroTik
# Dans notre configuration : 192.168.88.254 (Windows après port forwarding)
#
# IMPORTANT : Remplacer <SHARED_SECRET> par le secret partagé configuré dans FreeRADIUS
# Ce secret doit correspondre à celui configuré dans freeradius-lab/clients.conf

# INERTE — exemple uniquement, à valider avant usage : /radius
# INERTE — exemple uniquement, à valider avant usage : add address=<FREERADIUS_IP> secret=<SHARED_SECRET> service=hotspot authentication-port=1812 accounting-port=1813 accounting-backup=no timeout=300ms max-retries=3

# =============================================================================
# ÉTAPE 2 : Configuration de l'utilisation de RADIUS pour Hotspot
# =============================================================================
# Cette configuration sera appliquée lors de la configuration Hotspot (étape C4)

# INERTE — exemple uniquement, à valider avant usage : /ip hotspot profile
# INERTE — exemple uniquement, à valider avant usage : set default use-radius=yes

# =============================================================================
# ÉTAPE 3 : Vérification
# =============================================================================
# Vérifier que le serveur RADIUS est correctement configuré.

# INERTE — exemple uniquement, à valider avant usage : /radius print
# INERTE — exemple uniquement, à valider avant usage : /ip hotspot profile print

# =============================================================================
# INSTRUCTIONS POST-INSTALLATION
# =============================================================================
#
# 1. Ne pas utiliser Windows `netsh interface portproxy` : uniquement TCP.
#    Choisir un chemin UDP et confirmer route, pare-feu et IP source NAS.
#
# 2. Configurer FreeRADIUS clients.conf :
#    client mikrotik {
#        ipaddr = <IP_SOURCE_NAS_OBSERVEE>
#        secret = <SHARED_SECRET>
#        shortname = mikrotik
#    }
#
# 3. Ne modifier la liste des clients que si le filtrage et le chemin UDP sont validés.
#
# 4. Publier les ports UDP 1812/1813 depuis Docker vers Windows :
#    docker-compose.yml :
#      freeradius:
#        ports:
#          - "1812:1812/udp"
#          - "1813:1813/udp"
#
# 5. Tester la connexion RADIUS :
#    Depuis le MikroTik : /radius test user=testuser password=testpass
#
# =============================================================================
# RISQUES ET MITIGATIONS
# =============================================================================
#
# Risque : Adresse IP FreeRADIUS non routable depuis MikroTik
# Mitigation : établir un chemin IP/UDP vérifié; un mapping Docker seul ne garantit pas
# l'accessibilité depuis le LAN/WSL2.
#
# Risque : Secret partagé exposé dans les logs
# Mitigation : Ne jamais logger les secrets RADIUS
#
# Risque : Port forwarding non persistant après redémarrage Windows
# Mitigation : Créer une tâche planifiée ou script de démarrage
#
# =============================================================================
# RETOUR ARRIÈRE
# =============================================================================
#
# Pour supprimer la configuration RADIUS :
#
# /radius remove [find address=<FREERADIUS_IP>]
# /ip hotspot profile set default use-radius=no
#
# =============================================================================

