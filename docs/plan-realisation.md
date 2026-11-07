# Plan de réalisation complète — sans matériel physique au départ

## Objectif

Construire et valider toute la partie logicielle du contrôle d’accès avant de disposer d’un MikroTik. Pendant cette période, un adaptateur simulé représente le routeur et permet d’exercer les flux d’autorisation, de refus, de déconnexion, d’expiration et d’indisponibilité. Le matériel ne sera requis que pour la recette réseau finale.

Le plan complète l’état actuel du dépôt : le socle FastAPI, le schéma initial, les interfaces web, la décision horaire et un premier jeu de tests existent déjà. Les étapes ci-dessous couvrent leur mise au point, les fonctions manquantes et la préparation à l’intégration.

## Étape 1 — Fixer les règles métier

**Travaux**

- Confirmer le fuseau officiel et la façon de gérer l’heure d’été.
- Définir les règles d’accès des étudiants et du personnel.
- Décider si une marge avant/après les cours est autorisée.
- Définir fin de créneau, annulation, chevauchements, exceptions, sessions déjà actives et panne du backend/de la base.
- Choisir la durée de conservation des événements et des sauvegardes.
- Définir les rôles et les permissions du gestionnaire d’emploi du temps.

**Livrable** : tableau des décisions validées, ajouté à `docs/decisions-ouvertes.md`.

**Critère d’acceptation** : chaque résultat possible du moteur horaire (autorisé, refusé, annulé, exception, panne) a une règle écrite et un motif non sensible.

**Dépendance matérielle** : aucune.

## Étape 2 — Fiabiliser le socle et le schéma

**Travaux**

- Utiliser l’environnement WSL déjà présent; aucune installation de paquets ni démarrage de conteneurs n’est lancé sans instruction explicite.
- Vérifier la création du schéma sur SQLite local, puis appliquer Alembic sur PostgreSQL lorsque les dépendances déjà absentes seront disponibles.
- Stabiliser les migrations Alembic : migrations reproductibles, contraintes, index, contraintes d’unicité et historique des changements.
- Compléter les opérations de gestion nécessaires pour les formations, niveaux, groupes, comptes, rôles, cours et horaires.
- Ajouter des validations des dates, heures, fuseaux et références.
- Prévoir un jeu de données fictif de démonstration, sans vraies données personnelles.

**Livrables** : migrations versionnées, procédure de démarrage reproductible et données de démonstration.

**Critères d’acceptation** : une base vide peut être créée avec les migrations; les données invalides sont refusées; la réinitialisation du schéma de démonstration ne nécessite aucun routeur.

**Dépendance matérielle** : aucune.

## Étape 3 — Terminer le moteur d’accès

**Travaux**

- Formaliser les règles de décision dans un service indépendant de FastAPI et de MikroTik.
- Traiter les créneaux récurrents et ponctuels, dates de validité, fuseaux, annulations et limites exactes de début/fin.
- Détecter les conflits d’horaires et permettre une exception explicitement attribuée et journalisée.
- Définir l’effet d’une modification ou annulation d’horaire sur les sessions en cours.
- Implémenter l’expiration automatique des sessions côté application.

**Livrables** : service de décision, règles d’expiration et tests couvrant les cas limites.

**Critères d’acceptation** : les résultats sont reproductibles à une heure fournie; un créneau annulé ou expiré n’autorise pas; aucune session ne passe en état réseau actif sans confirmation de l’adaptateur.

**Dépendance matérielle** : aucune.

## Étape 4 — Compléter le portail et l’administration

**Travaux**

- Compléter la création, modification, désactivation/réactivation et réinitialisation contrôlée des comptes.
- Terminer les écrans de gestion des cursus, groupes, cours et horaires, avec recherche, filtres et pagination.
- Ajouter la vue calendrier ou une vue hebdomadaire exploitable.
- Afficher clairement décision métier, commande réseau et confirmation réseau comme des états distincts.
- Ajouter les motifs de refus sûrs, états de chargement/erreur et contrôles mobiles/accessibilité.

**Livrables** : portail étudiant et interface de gestion utilisables sans routeur.

**Critères d’acceptation** : un administrateur peut créer le référentiel et le planning fictif de bout en bout; un étudiant de démonstration voit le résultat cohérent avec ce planning; les rôles non autorisés reçoivent un refus.

**Dépendance matérielle** : aucune.

## Étape 5 — Remplacer le faux adaptateur par un simulateur

**Travaux**

- Définir un contrat d’adaptateur réseau commun : santé, autorisation, confirmation, fermeture et révocation.
- Implémenter un adaptateur simulé configurable : succès, refus, délai dépassé, routeur indisponible, confirmation absente et erreur de révocation.
- Ne jamais utiliser de commandes RouterOS réelles depuis le simulateur.
- Ajouter un tableau d’administration permettant de voir l’état simulé et les événements de chaque scénario.

**Livrables** : adaptateur `mock` et scénarios de démonstration automatisables.

**Critères d’acceptation** : chaque scénario est reproductible; une réponse positive simulée devient « active » uniquement si le simulateur retourne une confirmation; une panne ne produit jamais un faux accès actif.

**Dépendance matérielle** : aucune.

## Étape 6 — Sécurité, journalisation et résilience

**Travaux**

- Vérifier hachage des mots de passe, sessions, limitation des tentatives, permissions, validation et erreurs.
- Compléter l’audit des changements de comptes, rôles, horaires, exceptions, sessions et opérations réseau simulées.
- Ajouter une politique de conservation configurable et une procédure d’effacement ou d’archivage.
- Tester indisponibilité PostgreSQL, redémarrage backend, répétition de demandes et réponses tardives du simulateur.
- Tester sauvegarde et restauration dans une base locale jetable.
- Vérifier les secrets et données personnelles absents des réponses, journaux et dépôts.

**Livrables** : rapport de tests de sécurité/résilience et procédures opératoires.

**Critères d’acceptation** : l’échec de chaque composant est visible et n’est pas présenté comme une autorisation; la sauvegarde est restaurée avec les relations et l’historique attendus.

**Dépendance matérielle** : aucune pour les contrôles applicatifs; la sécurité du réseau MikroTik sera vérifiée plus tard.

## Étape 7 — Automatisation et préparation au déploiement

**Travaux**

- Ajouter une commande de démarrage, migration et arrêt simples, ainsi qu’une configuration d’exemple validée.
- Ajouter intégration continue pour formatage/lint, tests unitaires, tests API et migration sur PostgreSQL éphémère.
- Écrire les instructions d’installation, création du premier compte, sauvegarde/restauration, diagnostic et mise à jour.
- Documenter les ports, certificats, secrets, règles de pare-feu et topologie logique attendue sans imposer d’adressage réel.
- Fixer des objectifs de charge après estimation de la population et mesurer l’application sur données synthétiques.

**Livrables** : version candidate exécutable localement, pipeline automatisé et documentation d’exploitation.

**Critères d’acceptation** : une personne autre que le développeur peut installer le projet et dérouler la recette locale à partir des documents seuls.

**Dépendance matérielle** : aucune.

## Étape 8 — Recette complète en environnement simulé

**Scénarios à parcourir**

1. Identifiants valides et invalides; compte actif et désactivé.
2. Étudiant dans un créneau, hors créneau, cours annulé, exception et changement de fuseau.
3. Personnel selon la politique approuvée.
4. Accès réseau simulé confirmé, refusé et non confirmé.
5. Révocation par administrateur et tentative par utilisateur non autorisé.
6. Expiration en fin de créneau et indisponibilité du simulateur ou de la base.
7. Recherche des événements, export si autorisé, sauvegarde et restauration.

**Livrable** : procès-verbal de recette locale avec résultats, versions et anomalies.

**Critère d’acceptation** : tous les scénarios prioritaires passent et aucun écran/API ne décrit un accès comme actif sans confirmation.

**Dépendance matérielle** : aucune.

## Étape 9 — Intégration MikroTik, seulement lorsque le matériel est disponible

Cette étape est volontairement différée. Elle nécessite le modèle exact, la version RouterOS, le scénario HotSpot, un réseau de laboratoire isolé et l’accord du responsable réseau.

**Travaux ultérieurs**

- Comparer API RouterOS, REST API HTTPS et RADIUS avec le matériel réel.
- Configurer un compte technique dédié, les droits minimaux, certificats et restrictions réseau.
- Implémenter l’adaptateur retenu derrière le même contrat que le simulateur.
- Vérifier authentification, autorisation, confirmation, expiration, déconnexion, révocation, redémarrage et perte réseau.
- Restaurer la configuration du routeur si une manipulation de laboratoire l’exige.

**Critère d’acceptation** : preuve de laboratoire que l’application et le routeur ont le même état de session, plus validation écrite du responsable réseau. Aucune bascule de production ne fait partie du plan sans autorisation distincte.

## Ordre et suivi

Les étapes 1 à 8 se déroulent sans équipement physique. Les étapes 2 à 7 peuvent se chevaucher après validation des règles de l’étape 1. L’étape 8 constitue le point de sortie logiciel; l’étape 9 démarre uniquement lorsque l’équipement et le réseau de laboratoire sont disponibles.

Le travail est piloté par jalons : les critères de sortie d’une étape sont consignés et contrôlés avant de marquer la suivante comme commencée. Les arbitrages institutionnels restent des propositions locales jusqu’à approbation.

| Étape | État initial | Sortie attendue |
|---|---|---|
| 1. Règles métier | Validé pour le développement local; approbation institutionnelle à obtenir avant production | Règles locales déterministes documentées |
| 2. Socle et base | Création ORM et contraintes contrôlées sur SQLite; compilation Python validée; activation/désactivation des formations et niveaux ajoutée | Migrer une base vide et rejouer le jeu de données quand les dépendances existantes le permettent |
| 3. Moteur horaire | Règles, exceptions, expiration, purge optionnelle et scénarios simulés passent `scripts/validate_local.py` | Rejouer la recette avec pytest et PostgreSQL |
| 4. Interfaces | Portail et administration écrits; actions d’activation/désactivation des formations, niveaux, groupes et cours; révocation des sessions liées lors d’une désactivation; tests de politique ajoutés; syntaxe JavaScript vérifiée | Vérification interactive et API complète, application non démarrable avec les dépendances présentes |
| 5. Simulateur réseau | Adaptateur mock et scénarios succès/refus/panne/révocation passés dans le smoke local | Dérouler les mêmes scénarios via les routes HTTP |
| 6. Sécurité/résilience | Version de session, révocations, anti-CSRF, atténuation d’énumération, garde-fous de configuration de production, revue documentaire et tests unitaires ciblés ajoutés | Exécuter les tests quand les dépendances seront disponibles; limitation distribuée, revue indépendante et vérification complète encore nécessaires |
| 7. Déploiement local | Script `bash scripts/check_local.sh` ajouté; conteneur applicatif configuré sans root, en lecture seule, sans capacités et avec healthcheck; Compose vérifié | Construire et tester l’image et lancer la pile plus tard, lorsque les dépendances sont disponibles et que l’utilisateur le demande |
| 8. Recette simulée | À exécuter | Procès-verbal accepté |
| 9. Routeur physique | Différé | Validation laboratoire après disponibilité |

## Jalons de la mission d’intégration réelle

| Phase | État | Sortie / dépendance |
|---|---|---|
| A. Analyse | Audit du code et des dépendances réalisé; pas de fonction réseau réelle trouvée | Diagnostic WinBox en lecture seule requis pour version, IP, réseaux, HotSpot, firewall et services |
| B. Conception | Schémas d’architecture et de flux, guides MikroTik/FreeRADIUS, stratégie de tests et déploiement ajoutés | Choix final de méthode d’authentification dépend du diagnostic et d’un labo |
| C. Développement | Suivi de session réseau/nas/motif et variables de configuration ajoutés; `real` échoue explicitement tant qu’aucun adaptateur n’existe | Ajouter l’endpoint RADIUS et l’Accounting, puis adaptateur de gestion, après validation du contrat et versions |
| D. Vérification | Compilation et smoke local possibles | Migration et tests complets non exécutables dans le venv WSL actuel, faute d’Alembic, pwdlib et pytest |
| E. Labo MikroTik | Non commencé | Attendre les informations WinBox et un réseau isolé; aucune commande n’a été lancée |
