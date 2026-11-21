# Frontend CampusConnect

Ce répertoire documente le frontend du projet. Les pages ne sont pas hébergées ici : FastAPI sert les fichiers depuis `app/static/`. Il n’y a donc pas de build frontend autonome à lancer pour utiliser l’application.

## Pages disponibles

- `app/static/index.html` et `app/static/portal.js` : portail étudiant.
- `app/static/admin.html` : coque de l’administration.
- `app/static/admin/templates/pages/` : vues HTML des pages d’administration, dont le tableau de bord, les utilisateurs, enseignants, salles, programmes, niveaux, groupes, cours, horaires, sessions, événements et exceptions.
- `app/static/admin/templates/system.html` et `components.html` : structure partagée et composants d’interface.

## Organisation du code d’administration

- `app/static/admin/css/foundation/` : variables du thème et styles de base.
- `app/static/admin/css/layout/` : navigation, en-tête et structure générale.
- `app/static/admin/css/components/` : styles des composants communs.
- `app/static/admin/css/pages/` : styles propres aux pages.
- `app/static/admin/js/core/` : API HTTP, authentification, routage, état, chargement des templates et utilitaires.
- `app/static/admin/js/components/` : composants JavaScript réutilisables.
- `app/static/admin/js/services/` : appels et accès aux données de l’API.
- `app/static/admin/js/pages/` : contrôleurs et logique d’interface par page.

Le JavaScript suit une organisation orientée objet : les composants, services et contrôleurs encapsulent leur responsabilité. Le HTML reste dans les templates et le CSS dans les feuilles de style. Les fichiers de compatibilité historiques à la racine de `app/static/` sont encore utilisés par le portail ou certaines pages; vérifier leurs références avant toute suppression ou déplacement.

## Exécution et URLs

Depuis la racine du dépôt, démarrer l’application comme indiqué dans le [README principal](../README.md). En local :

- Portail étudiant : `http://localhost:8000/`
- Administration : `http://localhost:8000/admin`
- Documentation de l’API : `http://localhost:8000/docs`

Les pages appellent l’API sur la même origine (`/api/...`). L’authentification et les autorisations sont contrôlées côté serveur; masquer un bouton dans l’interface ne remplace jamais un contrôle d’accès backend.

## Modifier une page

1. Repérer sa vue dans `app/static/admin/templates/pages/`.
2. Repérer le contrôleur correspondant dans `app/static/admin/js/pages/<page>/`.
3. Réutiliser les services et composants partagés avant d’ajouter un nouvel appel ou composant.
4. Ajouter le style spécifique dans `app/static/admin/css/pages/` et vérifier les imports de `admin.html` ou des templates système.
5. Confirmer que les routes API correspondent aux contrôleurs de `app/routers/`.

Les fichiers sont servis directement : un rafraîchissement du navigateur suffit généralement à voir une modification. Les tests et validations de l’interface suivent le workflow du projet; ils ne sont pas déclenchés par ce guide.
