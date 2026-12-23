# Revue du code du Sprint 1 : intégration avec le socle poussé

Le code reçu (RoomBook, backend, frontend et tests) a été intégré au socle déjà poussé du dépôt (`docker-compose.yml`, structure, `/health/db`). Cette page liste ce qui a été corrigé et pourquoi. Elle peut servir de description aux pull requests.

## Incohérences entre le code reçu et le socle déjà poussé

| Constat | Correction |
|---|---|
| Deux bases et deux jeux d'identifiants (`roombook` contre `reservation`) | Le socle est conservé : base, utilisateur et mot de passe `reservation` |
| Pilote PostgreSQL différent (`psycopg` 3 contre `psycopg2`) | `psycopg2-binary`, comme le socle déjà testé |
| Dossier de travail différent dans les conteneurs (`/app` contre `/code`) et volumes différents | `/code` et un volume sur tout `backend/`, pour que les tests soient visibles dans le conteneur |
| Versions du frontend différentes (Vite 6, Node 22, versions avec `^`) | Versions épinglées du socle (Vite 5.4.11, Node 20, React 18.3.1) |
| `/health/db` absent | Route du socle reprise |
| Outils de test (`pytest`, `httpx`) dans les dépendances de production | Séparés dans `requirements-dev.txt` |
| `pydantic-settings` installé mais jamais utilisé | Retiré |

## Défauts corrigés dans le code

| Défaut | Effet | Correction |
|---|---|---|
| Le README disait que l'API crée les tables au démarrage ; ce n'était pas le cas | Sur une base existante, aucune table | `create_all` et données de démonstration au démarrage |
| Schéma écrit deux fois (`init.sql` et `models.py`) | Les deux pouvaient diverger | Source unique : `models.py`, avec les contraintes `CHECK` de `init.sql` ; `init.sql` supprimé |
| Contrôle des horaires sur l'heure seule : 17:00 à 18:30 acceptée | Réservation après la fermeture | Comparaison sur l'heure complète, règle partagée dans `rules.py` |
| Heures libres acceptées (09:30 à 10:15) alors que l'affichage est par créneaux d'une heure | Deux créneaux occupés pour une réservation floue | Heures pleines obligatoires (400 avec un message) |
| Heure du serveur (UTC) utilisée pour « aujourd'hui » et « créneau passé » | Décalage d'une heure avec le Maroc | Fuseau `Africa/Casablanca` |
| Les créneaux du jour déjà terminés s'affichaient « Libre » mais étaient refusés | Incohérence entre l'écran et l'API | Statut `past`, grisé et non cliquable |
| Erreur de validation (422) affichée « [object Object] » | Message illisible à l'écran | `api.js` lit les messages de la liste |
| Dates calculées en UTC dans l'écran | Mauvais jour tard le soir | Date locale |
| Prénom « Hawa » écrit en dur dans le formulaire | Mauvais nom par défaut | Champ vide |
| Requête envoyée à chaque lettre tapée | Appels inutiles | Attente de 400 ms |
| Horaires 8 et 18 écrits à deux endroits | Risque d'incohérence | Constantes dans `config.py` |

## Tests

21 tests, sur SQLite et sur PostgreSQL : disponibilité, réservation (chevauchement, horaires, heures pleines, passé, salle inconnue), annulation (double annulation, créneau libéré).

## Points laissés à la décision du PO

1. **Créneaux d'une heure, de 08:00 à 18:00, heures pleines** : choix de ce code, à confirmer.
2. **Annulation sans contrôle de l'auteur** : prévu au Sprint 2 avec SCRUM-11.
3. **`GET /reservations?user_name=`** existe déjà alors que SCRUM-12 est au Sprint 2 : il sert à annuler depuis l'écran. Ne présenter en Review que ce qui est « Terminé » selon la Definition of Done.
4. Le code livre en une fois les tâches de plusieurs personnes : le répartir en pull requests par ticket, relues par quelqu'un d'autre que l'auteur.

