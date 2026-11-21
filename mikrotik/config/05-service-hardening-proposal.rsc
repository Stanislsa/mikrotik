# =============================================================================
# PROPOSITION DE CONFIGURATION - SÉCURISATION DES SERVICES
# =============================================================================
# Fichier : 05-service-hardening-proposal.rsc
# À revoir après lecture de l'état réel et avant toute modification.
# Objectif : Désactiver les services non sécurisés et restreindre l'accès
# =============================================================================
#
# ATTENTION : Ce script est une PROPOSITION. Ne pas l'exécuter sans avoir :
# 1. Vérifié l'utilisation actuelle de chaque service
# 2. Confirmé que SSH/WinBox sont accessibles
# 3. Sauvegardé la configuration actuelle
# 4. Testé l'accès alternatif avant désactivation
#
# SERVICES À EXAMINER DANS WINBOX AVANT TOUTE MODIFICATION :
# - telnet (port 23) : NON SÉCURISÉ - à désactiver
# - ftp (port 21) : NON SÉCURISÉ - à désactiver
# - www (port 80) : HTTP non chiffré - à désactiver si www-ssl est utilisé
# - ssh (port 22) : SÉCURISÉ - à conserver
# - www-ssl (port 443) : SÉCURISÉ - à conserver (nécessite certificat)
# - api (port 8728) : NON SÉCURISÉ - à désactiver si api-ssl est utilisé
# - winbox (port 8291) : SÉCURISÉ - à conserver
# - api-ssl (port 8729) : SÉCURISÉ - à conserver (nécessite certificat)
# =============================================================================

# =============================================================================
# ÉTAPE 1 : Désactivation des services non sécurisés
# =============================================================================
# Désactiver Telnet (transmission en clair)

# INERTE — exemple uniquement, à valider avant usage : /ip service
# INERTE — exemple uniquement, à valider avant usage : set telnet disabled=yes

# Désactiver FTP (transmission en clair)
# INERTE — exemple uniquement, à valider avant usage : set ftp disabled=yes

# Désactiver API non sécurisé (si API SSL est utilisé)
# INERTE — exemple uniquement, à valider avant usage : set api disabled=yes

# Désactiver HTTP non chiffré (si HTTPS est utilisé)
# INERTE — exemple uniquement, à valider avant usage : set www disabled=yes

# =============================================================================
# ÉTAPE 2 : Restriction d'accès aux services sécurisés
# =============================================================================
# Restreindre l'accès SSH, WinBox, API SSL et www-ssl au réseau local uniquement
# Modifier les adresses selon votre configuration réseau

# INERTE — exemple uniquement, à valider avant usage : /ip service
# INERTE — exemple uniquement, à valider avant usage : set ssh address=192.168.88.0/24
# INERTE — exemple uniquement, à valider avant usage : set winbox address=192.168.88.0/24
# INERTE — exemple uniquement, à valider avant usage : set api-ssl address=192.168.88.0/24
# INERTE — exemple uniquement, à valider avant usage : set www-ssl address=192.168.88.0/24

# =============================================================================
# ÉTAPE 3 : Vérification
# =============================================================================
# Vérifier que les services sont correctement configurés.

# INERTE — exemple uniquement, à valider avant usage : /ip service print

# =============================================================================
# ÉTAPE 4 : Test de connexion
# =============================================================================
# Tester l'accès aux services depuis le réseau local :
# - SSH : ssh admin@192.168.88.1
# - WinBox : Ouvrir WinBox et se connecter à 192.168.88.1
# - API SSL : curl --cacert CA.crt https://192.168.88.1:8729
# - www-ssl : curl --cacert CA.crt https://192.168.88.1:443

# =============================================================================
# INSTRUCTIONS POST-INSTALLATION
# =============================================================================
#
# 1. Vérifier que l'accès administratif est toujours possible via SSH ou WinBox
# 2. Tester l'accès API depuis l'application FastAPI
# 3. Surveiller les logs pour détecter les tentatives d'accès non autorisées
# 4. Configurer les règles firewall pour restreindre davantage l'accès si nécessaire
#
# =============================================================================
# RISQUES ET MITIGATIONS
# =============================================================================
#
# Risque : Perte d'accès administratif
# Mitigation : Conserver SSH et WinBox accessibles depuis le réseau local
#
# Risque : Services requis par d'autres applications
# Mitigation : Vérifier l'utilisation avant désactivation
#
# Risque : Restriction trop stricte bloque l'accès légitime
# Mitigation : Ajuster les adresses autorisées selon les besoins
#
# =============================================================================
# RETOUR ARRIÈRE
# =============================================================================
#
# Pour réactiver les services :
#
# /ip service
# set telnet disabled=no
# set ftp disabled=no
# set api disabled=no
# set www disabled=no
# set ssh address=0.0.0.0/0
# set winbox address=0.0.0.0/0
# set api-ssl address=0.0.0.0/0
# set www-ssl address=0.0.0.0/0
#
# =============================================================================
