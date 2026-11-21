# =============================================================================
# PROPOSITION DE CONFIGURATION - CERTIFICATS TLS
# =============================================================================
# Fichier : 01-tls-certificate-proposal.rsc
# REST HTTPS : RouterOS 7.1beta4 ou ultérieur; à revalider sur la version installée.
# RouterOS 6.49.19 ne fournit pas l'API REST utilisée par l'application.
# Objectif : Générer et installer les certificats TLS pour API SSL et www-ssl
# =============================================================================
# 
# ATTENTION : Ce script est une PROPOSITION. Ne pas l'exécuter sans avoir :
# 1. Compris chaque commande
# 2. Vérifié les paramètres
# 3. Sauvegardé la configuration actuelle
# 4. Testé dans un environnement de test
#
# Ce script crée une Autorité de Certification (CA) locale et des certificats
# signés par cette CA. Pour un environnement de production, il est recommandé
# d'utiliser une CA d'entreprise ou un certificat signé par une autorité publique.
# =============================================================================

# =============================================================================
# ÉTAPE 1 : Création de l'Autorité de Certification (CA)
# =============================================================================
# La CA sera utilisée pour signer les certificats serveur.
# La clé privée de la CA doit être protégée et exportée pour installation
# sur les clients qui vérifieront les certificats.

# INERTE — exemple uniquement, à valider avant usage : /certificate
# INERTE — exemple uniquement, à valider avant usage : add name=CA-AccessControl common-name=AccessControl-CA key-size=4096 days-valid=3650

# Signer le certificat CA
# INERTE — exemple uniquement, à valider avant usage : sign CA-AccessControl ca-crl-host=192.168.88.1 name=CA-AccessControl

# Exporter le certificat CA pour installation sur les clients
# Ce fichier doit être importé dans Windows/WSL/Docker pour la vérification TLS
# INERTE — exemple uniquement, à valider avant usage : export file=CA-AccessControl.crt type=pem

# =============================================================================
# ÉTAPE 2 : Création du certificat serveur pour API SSL (port 8729)
# =============================================================================
# Ce certificat sera utilisé pour l'API SSL traditionnelle.
# Le common-name doit correspondre à l'adresse IP ou au nom d'hôte utilisé
# par les clients.

# INERTE — exemple uniquement, à valider avant usage : /certificate
# INERTE — exemple uniquement, à valider avant usage : add name=cert-api-ssl common-name=192.168.88.1 key-size=2048 days-valid=365 subject-alt-names=IP:192.168.88.1,DNS:router.local

# Signer le certificat avec la CA
# INERTE — exemple uniquement, à valider avant usage : sign cert-api-ssl ca=CA-AccessControl name=cert-api-ssl

# Exporter le certificat serveur (optionnel, pour vérification)
# INERTE — exemple uniquement, à valider avant usage : export file=cert-api-ssl.crt type=pem

# =============================================================================
# ÉTAPE 3 : Création du certificat serveur pour www-ssl (port 443)
# =============================================================================
# Ce certificat sera utilisé pour l'API REST HTTPS.
# Le common-name doit correspondre à l'adresse IP ou au nom d'hôte utilisé
# par les clients.

# INERTE — exemple uniquement, à valider avant usage : /certificate
# INERTE — exemple uniquement, à valider avant usage : add name=cert-www-ssl common-name=192.168.88.1 key-size=2048 days-valid=365 subject-alt-names=IP:192.168.88.1,DNS:router.local

# Signer le certificat avec la CA
# INERTE — exemple uniquement, à valider avant usage : sign cert-www-ssl ca=CA-AccessControl name=cert-www-ssl

# Exporter le certificat serveur (optionnel, pour vérification)
# INERTE — exemple uniquement, à valider avant usage : export file=cert-www-ssl.crt type=pem

# =============================================================================
# ÉTAPE 4 : Association des certificats aux services
# =============================================================================
# Associer les certificats aux services correspondants.
# Les services doivent être activés avant cette étape.

# INERTE — exemple uniquement, à valider avant usage : /ip service
# INERTE — exemple uniquement, à valider avant usage : set api-ssl certificate=cert-api-ssl
# INERTE — exemple uniquement, à valider avant usage : set www-ssl certificate=cert-www-ssl

# =============================================================================
# ÉTAPE 5 : Vérification
# =============================================================================
# Vérifier que les certificats sont correctement installés et associés.

# INERTE — exemple uniquement, à valider avant usage : /certificate print
# INERTE — exemple uniquement, à valider avant usage : /ip service print

# =============================================================================
# INSTRUCTIONS POST-INSTALLATION
# =============================================================================
# 
# 1. Copier le fichier CA-AccessControl.crt depuis le MikroTik vers :
#    - Windows : C:\Users\Admin\.certs\CA-AccessControl.crt
#    - WSL : /home/adriano/.certs/CA-AccessControl.crt
#    - Docker : Monter le fichier comme volume dans docker-compose.yml
#
# 2. Importer le certificat CA dans le magasin de certificats Windows :
#    - Ouvrir le fichier .crt
#    - Installer le certificat dans "Autorités de certification racines de confiance"
#
# 3. Configurer l'application FastAPI pour utiliser ce CA :
#    - ROUTER_VERIFY_TLS=true
#    - Fournir le chemin du fichier CA au client httpx
#
# 4. Tester la connexion :
#    - curl --cacert CA-AccessControl.crt https://192.168.88.1:443/rest/system/resource
#    - curl --cacert CA-AccessControl.crt https://192.168.88.1:8729
#
# =============================================================================
# RISQUES ET MITIGATIONS
# =============================================================================
#
# Risque : La CA auto-signée ne sera pas reconnue par défaut par les clients
# Mitigation : Importer le certificat CA dans le magasin de confiance des clients
#
# Risque : Expiration des certificats (365 jours par défaut)
# Mitigation : Mettre en place un processus de renouvellement avant expiration
#
# Risque : Perte de la clé privée de la CA
# Mitigation : Sauvegarder la clé privée de la CA dans un endroit sécurisé
#
# =============================================================================
# RETOUR ARRIÈRE
# =============================================================================
#
# Pour annuler les modifications :
#
# /ip service
# set api-ssl certificate=none
# set www-ssl certificate=none
#
# /certificate
# remove [find name=cert-api-ssl]
# remove [find name=cert-www-ssl]
# remove [find name=CA-AccessControl]
#
# =============================================================================
