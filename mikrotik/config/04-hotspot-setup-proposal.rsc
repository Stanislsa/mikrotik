# =============================================================================
# PROPOSITION DE CONFIGURATION - HOTSPOT
# =============================================================================
# Fichier : 04-hotspot-setup-proposal.rsc
# À revalider sur la version RouterOS, le certificat et le réseau réellement installés.
# Objectif : Configurer le Hotspot sur l'interface bridge avec authentification RADIUS
# =============================================================================
#
# ATTENTION : Ce script est une PROPOSITION. Ne pas l'exécuter sans avoir :
# 1. Compris chaque commande
# 2. Vérifié la configuration du bridge
# 3. Configuré RADIUS (étape C3)
# 4. Sauvegardé la configuration actuelle
# 5. Testé dans un environnement de test
#
# PRÉREQUIS :
# - Bridge configuré (existant : bridge)
# - DHCP serveur configuré (existant : defconf sur bridge)
# - RADIUS configuré (étape C3)
# - Certificat TLS configuré (étape C1)
#
# INTERFACE CIBLE : bridge (192.168.88.1/24)
# POOL DHCP : default-dhcp (existant)
# =============================================================================

# =============================================================================
# ÉTAPE 1 : Création du profil Hotspot
# =============================================================================
# Le profil définit les paramètres d'authentification et de comptabilité.

# INERTE — exemple uniquement, à valider avant usage : /ip hotspot profile
# Ancienne commande risquée retirée; aucune configuration HotSpot n'est proposée ici.

# L'ancienne combinaison MAC/HTTP PAP ne doit pas être activée.
# Le profil HTTPS/RADIUS reste à définir après validation du flux captive,
# du certificat, du pool, de l'interface et du comportement PAP/CHAP observé.
# Le portail applicatif actuel ne complète pas encore le formulaire HotSpot.

# =============================================================================
# ÉTAPE 2 : Création du serveur Hotspot
# =============================================================================
# Le serveur Hotspot est associé à l'interface bridge.

# INERTE — exemple uniquement, à valider avant usage : /ip hotspot
# INERTE — exemple uniquement, à valider avant usage : add name=access-control interface=bridge profile=access-control-profile address-pool=default-dhcp idle-timeout=10m keepalive-timeout=2m

# =============================================================================
# ÉTAPE 3 : Configuration des utilisateurs locaux (optionnel)
# =============================================================================
# Les utilisateurs locaux peuvent être utilisés comme fallback si RADIUS échoue.
# Dans notre cas, nous utilisons uniquement RADIUS.

# INERTE — exemple uniquement, à valider avant usage : /ip hotspot user profile
# INERTE — exemple uniquement, à valider avant usage : set default session-timeout=0

# =============================================================================
# ÉTAPE 4 : Vérification
# =============================================================================
# Vérifier que le Hotspot est correctement configuré.

# INERTE — exemple uniquement, à valider avant usage : /ip hotspot print
# INERTE — exemple uniquement, à valider avant usage : /ip hotspot profile print
# INERTE — exemple uniquement, à valider avant usage : /ip hotspot server print

# =============================================================================
# ÉTAPE 5 : Activation du Hotspot (COMMENTÉE - À ACTIVER APRÈS VALIDATION)
# =============================================================================
# DÉCOMMENTER LA LIGNE CI-DESSOUS POUR ACTIVER LE HOTSPOT
#
# /ip hotspot enable access-control

# =============================================================================
# INSTRUCTIONS POST-INSTALLATION
# =============================================================================
#
# 1. Vérifier que le Hotspot ne bloque pas l'accès à l'API REST :
#    - L'IP du serveur FastAPI doit être exclue du Hotspot
#    - Ou utiliser un réseau séparé pour le serveur
#
# 2. Tester l'authentification :
#    - Connecter un client au Wi-Fi
#    - Vérifier la redirection vers la page de login
#    - Tester l'authentification avec un utilisateur RADIUS
#
# 3. Vérifier la comptabilité :
#    - Vérifier que les événements Accounting Start/Interim/Stop sont envoyés
#    - Vérifier que les données sont enregistrées dans PostgreSQL
#
# =============================================================================
# RISQUES ET MITIGATIONS
# =============================================================================
#
# Risque : Hotspot bloque l'accès à l'API REST
# Mitigation : Exclure l'IP du serveur du Hotspot ou utiliser un réseau dédié
#
# Risque : PAP non sécurisé sur HTTP
# Mitigation : Utiliser HTTPS pour la page de login (certificat requis)
#
# Risque : Clients non authentifiés perdent l'accès
# Mitigation : Configurer un walled garden pour les services essentiels
#
# =============================================================================
# RETOUR ARRIÈRE
# =============================================================================
#
# Pour désactiver et supprimer le Hotspot :
#
# /ip hotspot disable access-control
# /ip hotspot remove [find name=access-control]
# /ip hotspot profile remove [find name=access-control-profile]
#
# =============================================================================

