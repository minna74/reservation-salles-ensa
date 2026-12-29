# Réservation des salles de l'école

Projet de groupe Scrum, module Gestion de Projet Informatique, ENSA Oujda, A.U. 2026/2027.

## Product Goal

Permettre aux étudiants et enseignants de l'école de consulter les salles libres et de réserver ou annuler un créneau en quelques clics, sans conflit de réservation.

## Équipe et rôles

| Membre | Rôle Scrum | Autres rôles |
|---|---|---|
| Seydou Souleyman Hawa | Product Owner (fixe pendant tout le projet) | Developer |
| Asseid Siddick Adam | Scrum Master du Sprint 1 | Developer |
| Fatima Joubir | Scrum Master du Sprint 2 | Developer |

Tout le groupe est Developer, PO et Scrum Master compris. Chacun doit pouvoir expliquer l'ensemble du projet, pas seulement sa partie.

- **Product Owner** : possède et ordonne le Product Backlog, écrit les critères d'acceptation, accepte ou refuse les stories en Review.
- **Scrum Master** : anime les événements, veille au respect de Scrum, tient l'outil à jour avec l'équipe, capture le burndown.
- **Developers** : découpent les stories en tâches, estiment, développent, relisent, testent, mettent à jour leurs propres tickets.

## Outils

| Outil | Usage | Lien |
|---|---|---|
| Jira | Backlog, Sprints, tableau, burndown | (à compléter) |
| GitHub | Code, relectures, traces dans `docs/` | ce dépôt |
| GanttProject | Gantt prévu et réel, diagramme PERT | `docs/` |
## lien vers le compte jira
https://asseid-siddick.atlassian.net/jira/software/projects/SCRUM/

## Technologie

React (Vite) + FastAPI (Python) + PostgreSQL, conteneurisés avec Docker.

```
reservation-salles-ensa/
├── backend/        API FastAPI
├── frontend/       Application React
├── docs/           Traces : comptes rendus, captures, WBS, Gantt, RACI, risques
├── docker-compose.yml
└── README.md
```

## Démarrer en 5 minutes

**À installer une fois** : Git et Docker Desktop (sous Windows, avec WSL 2 activé). Vérification :

```
git --version
docker --version
docker compose version
```

**Lancer le projet**

```
git clone <adresse du dépôt>
cd reservation-salles-ensa
docker compose up --build
```

**Vérifier que tout marche**

| Adresse | Ce qu'on doit voir |
|---|---|
| http://localhost:5173/reserver | Page « Réserver une salle » : choix de la salle et de la date, agenda de la journée |
| http://localhost:5173/mes-reservations | Page « Mes réservations » : réservations d'une personne, bouton Annuler |
| http://localhost:5173/admin/reservations | Page « Toutes les réservations » (administrateur), avec filtres |
| http://localhost:8000/docs | Documentation interactive de l'API |

⚠️ La page `/admin/reservations` n'est **pas encore protégée** : elle le sera avec la connexion (SCRUM-11) et le rôle administrateur (SCRUM-14).

Arrêter : `Ctrl + C`, puis `docker compose down`. Repartir d'une base vide : `docker compose down -v`.

**Après une modification du schéma (par exemple la contrainte anti-chevauchement)**
Les tables ne sont créées qu'au premier démarrage : une contrainte ajoutée ensuite n'est pas appliquée à une base déjà créée. Après la fusion, chacun relance avec une base neuve :
```
docker compose down -v
docker compose up --build
```

**Lancer les tests**

Sans rien configurer, les tests tournent sur SQLite en mémoire (les tests propres à PostgreSQL sont alors ignorés) :
```
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

Pour tout tester sur PostgreSQL, utiliser une base **dédiée aux tests** (`reservation_test`), **jamais la base de démonstration** : les tests effacent les tables à chaque lancement.
```
docker compose up -d db
docker compose exec db createdb -U reservation reservation_test
```
puis, dans PowerShell, depuis le dossier `backend` :
```
$env:TEST_DATABASE_URL="postgresql+psycopg2://reservation:reservation@localhost:5432/reservation_test"
python -m pytest
```
(Sous Linux ou macOS : `TEST_DATABASE_URL=... python -m pytest`.)

**Problèmes fréquents**
- Le port 5432, 8000 ou 5173 est déjà utilisé : fermer l'autre programme ou changer le port dans `docker-compose.yml`.
- La page affiche une erreur au chargement des salles : attendre quelques secondes que l'API et la base démarrent, puis recharger la page.
- Docker ne démarre pas sous Windows : vérifier que Docker Desktop est lancé et que WSL 2 est activé.

## Façon de travailler (Git et Jira)

1. Prendre un ticket Jira dans la colonne « À faire » du Sprint en cours, se l'assigner, le passer « En cours ».
2. Créer une branche qui porte la clé du ticket : `feature/SCRUM-5-reserver-salle`.
3. Faire des commits courts, avec la clé dans le message : `SCRUM-5 ajout de l'endpoint de réservation`.
4. Ouvrir une pull request ; **un autre membre la relit** avant la fusion (Definition of Done). Passer le ticket « En revue ».
5. Après fusion, tester dans l'Increment intégré, puis passer le ticket « Terminé ».
6. Mettre à jour ses tickets **avant** le Daily.

## Definition of Done

1. Le code est sur le dépôt partagé et relu par au moins un autre membre.
2. Tous les critères d'acceptation de la story sont vérifiés.
3. La fonctionnalité est testée manuellement (cas normal et cas d'erreur).
4. Elle fonctionne dans l'Increment intégré, sans casser les stories précédentes.
5. Elle est démontrable pendant la Review.
6. Le ticket Jira est à jour.

## Rythme Scrum

| Événement | Quand |
|---|---|
| Daily (15 min) | Chaque jour, même heure |
| Sprint 1 | 12 au 19 décembre 2026 (Review et Rétrospective le 19) |
| Sprint 2 | 20 au 27 décembre 2026 (Review et Rétrospective le 27) |
| Clôture | 28 et 29 décembre |
| Présentation | 30 décembre |

Les Dailies répondent à trois questions : qu'ai-je terminé, que vais-je faire aujourd'hui, qu'est-ce qui me bloque.

## Traces

Les comptes rendus (modèle : `docs/modele-compte-rendu.md`), les captures du tableau et du burndown, la WBS, le Gantt, la RACI et les risques sont rangés dans `docs/`. Sans traces, le déroulement ne peut pas être noté.

## Usage de l'IA

Des outils d'IA (Claude, ChatGPT) peuvent aider à écrire du code. Tout code généré est relu et compris par un autre membre avant d'être « Terminé ».
