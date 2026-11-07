# Règles de travail provisoires et décisions institutionnelles

Pour avancer sans matériel, le projet applique les règles locales ci-dessous. Elles rendent les résultats déterministes et sûrs pour les essais; elles ne valent pas approbation de l’université. Les paramètres marqués « à valider » devront être approuvés avant la production.

| Sujet | Règle retenue pour la version locale | Validation institutionnelle |
|---|---|---|
| Matériel / RouterOS | Adaptateur simulé uniquement; aucune commande RouterOS | Matériel, version, licences et essai laboratoire |
| Intégration | Contrat d’adaptateur indépendant; simulateur configurable | API RouterOS, REST API HTTPS ou RADIUS |
| Étudiants | Accès admissible seulement pendant un créneau actif du groupe, sans marge | Marge avant/après et règle définitive |
| Personnel | Refus par défaut; une exception explicite peut accorder un accès temporaire | Politique propre ou identique aux étudiants |
| Compte désactivé | Refus prioritaire; aucune exception ne peut le réactiver | Aucune |
| Exceptions | Date/heure bornée, acteur et motif requis; refus prioritaire si plusieurs règles s’appliquent | Rôles autorisés, durée maximale et processus de validation |
| Fin de créneau | Fin exclue; expiration immédiate de l’éligibilité et demande de révocation | Délai de grâce éventuel |
| Cours annulé / archivé | Aucun droit provenant du créneau | Procédure d’annulation |
| Chevauchements | Créneaux récurrents actifs d’un groupe incompatibles refusés; exceptions explicites auditées | Règle de conflits institutionnelle |
| Fuseau | Fuseau explicite par créneau; `Africa/Abidjan` par défaut local, conversion via `zoneinfo` | Fuseau officiel, NTP et comportement heure d’été |
| Indisponibilité | Échec fermé : décision ou commande non confirmée n’est jamais affichée comme accès actif | Politique de secours approuvée |
| Journaux | Minimisés; pas de mots de passe, secrets ni URL visitée; aucun effacement automatique initial | Durée de conservation et obligations applicables |
| Population / charge | Pas d’objectif chiffré avant estimation | Utilisateurs simultanés et seuils de performance |
| Réseau | Aucun paramètre de réseau de production ou de routeur configuré | SSID/VLAN, DHCP, DNS, plan IP, HotSpot et réseau admin |

## Ordre de décision

1. Refuser un compte absent ou désactivé.
2. Évaluer les exceptions applicables au compte ou à son groupe. Une exception `deny` l’emporte sur une exception `allow` simultanée.
3. Sans exception active, refuser le personnel tant que sa politique générale n’est pas définie.
4. Pour un étudiant, accorder l’éligibilité si un créneau actif du groupe couvre l’heure locale (`début inclus`, `fin exclue`).
5. L’adaptateur réseau doit ensuite confirmer l’application. L’éligibilité métier seule ne signifie jamais que le trafic est actif.

## Validation de l’étape de cadrage

Le cadrage logiciel est validé pour continuer sur la base de ces règles locales. Les décisions institutionnelles listées dans la dernière colonne restent ouvertes et bloquent uniquement le déploiement en production, pas le développement ni la recette simulée.

La purge automatique reste désactivée par défaut (`ACCESS_EVENT_RETENTION_DAYS=0`). Après approbation de la durée de conservation, une valeur positive peut être configurée; aucun journal n’est effacé automatiquement tant que la durée reste à zéro.
