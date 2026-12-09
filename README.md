# VeriClaim Hackathon

VeriClaim est un prototype de tri et d'arbitrage de sinistres d'assurance. Le systeme recoit un dossier de sinistre automobile et produit une decision traceable, un score de risque de fraude et un projet de lettre.

Ce depot est le kit de depart des equipes. Il contient le sujet, le perimetre recommande, les contrats d'echange, un dossier de demonstration et la grille d'evaluation.

## Demarrage rapide

1. Lire [BRIEF.md](BRIEF.md), puis choisir un niveau d'ambition.
2. Prendre connaissance du contrat [contracts/evidence-store.schema.json](contracts/evidence-store.schema.json).
3. Executer la chaine sur [data/sample-claim](data/sample-claim/).
4. Mesurer le resultat avec [EVALUATION.md](EVALUATION.md).
5. Pour noter les equipes, suivre [EVALUATOR_GUIDE.md](EVALUATOR_GUIDE.md).
6. Completer [SUBMISSION.md](SUBMISSION.md) avant la soutenance.
7. Pour le workflow des branches et les acces directs, suivre [COLLABORATION.md](COLLABORATION.md).
8. Pour les resultats et metriques a fournir, suivre [RESULTS_EXPECTATIONS.md](RESULTS_EXPECTATIONS.md).

## Travail demande aux equipes

Construire un prototype qui transforme un dossier de sinistre automobile en decision exploitable et verifiable.

Le prototype doit au minimum :

- recevoir et valider un dossier de sinistre ;
- analyser au moins deux modalites, par exemple formulaire + image ou formulaire + document ;
- produire des conclusions structurees dans l'EvidenceStore ;
- rechercher les clauses pertinentes du contrat et citer les preuves utilisees ;
- calculer un score de risque de fraude avec des signaux explicables ;
- prendre une decision ou orienter le dossier vers une revue humaine ;
- gerer au moins un fichier manquant, une information contradictoire ou une sortie invalide ;
- fournir une demonstration, des tests et des mesures ;
- documenter les choix techniques, les limites, la latence et le cout estime.

Les equipes peuvent choisir le niveau de base, intermediaire ou avance decrit dans [BRIEF.md](BRIEF.md). Elles doivent privilegier une chaine complete et mesuree plutot qu'une couverture superficielle de toutes les modalites.

## Dataset principal recommande

Le projet recommande **VehiDE** pour l'analyse des dommages automobiles. Il contient environ 13 945 photos haute resolution et plus de 32 000 instances annotees. La page du dataset indique une licence Apache 2.0. Les instructions de telechargement reproductibles sont dans [data/vehide/README.md](data/vehide/README.md).

Les images ne sont pas incluses dans GitHub en raison de leur taille ; chaque equipe les telecharge localement.

Le pack de cas synthetiques inclut aussi des declarations, polices, clauses de contrat et resultats attendus pour tester le flux complet : [data/synthetic-dataset/README.md](data/synthetic-dataset/README.md).



## Principes non negociables

- Les donnees de demonstration sont synthetiques : ne jamais deposer de donnees personnelles reelles.
- L'arbitre ne lit que l'EvidenceStore, jamais les pieces brutes.
- Toute affirmation de decision doit citer un `evidence_id` existant.
- Une sortie invalide doit etre rejetee explicitement et rester observable.
- Les secrets restent dans un fichier `.env` local et ne sont jamais commites.

## Structure

```text
BRIEF.md                 Sujet et objectifs
ARCHITECTURE.md          Architecture cible et flux de demo
DATASETS.md              Donnees autorisees et regles de confidentialite
EVALUATION.md            Mesures et grille de notation
SUBMISSION.md            Checklist de rendu des equipes
EVALUATOR_GUIDE.md       Procedure de notation commune
contracts/               Contrats JSON de l'interface entre agents
data/sample-claim/       Dossier synthetique de demonstration
data/synthetic-dataset/  Cas, polices et contrat synthetiques
data/vehide/             Instructions pour le dataset image principal
```

## Services optionnels

Une implementation locale est acceptable. Les services suivants sont facultatifs : un fournisseur LLM, Supabase pour la persistance et Langfuse pour la tracabilite. Les equipes doivent documenter leurs choix et les limites de leur prototype.

## Licence des donnees

Chaque equipe doit verifier la licence des jeux de donnees externes utilises et l'indiquer dans sa presentation. Le dossier `data/sample-claim` est synthetique et fourni uniquement pour la demonstration.

## Run VeriClaim with Docker Compose

With Docker and the Compose plugin installed, run this from the repository root:

```sh
make up
```

Open [http://localhost:8080](http://localhost:8080). Select a sample, click
**Load sample claim**, then click **Analyze claim**. Docker starts FastAPI and
serves the production React build through Nginx. Nginx forwards `/api/` requests
to FastAPI on the Compose network. The Docker build uses live mode by default.

If port 8080 is in use, run `make up VERICLAIM_PORT=8081` and open
[http://localhost:8081](http://localhost:8081). Use `make ps` to check service
status, `make logs` to follow logs, and `make down` to stop the services.
Run `make help` for all targets. Without Make, use `docker compose up --build -d`.

## Run VeriClaim locally

Use Python 3.13 and Node.js 20 or newer. From the repository root, start FastAPI:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn backend.app.main:app --port 8000
```

In a second terminal, start the frontend in live mode:

```sh
cd frontend
npm ci
VITE_USE_MOCKS=false VITE_API_BASE_URL=http://localhost:8000 npm run dev -- --port 5173 --strictPort
```

Open http://localhost:5173. Select a case, click **Load sample claim**, then
**Analyze claim**. Open **Review details** to see evidence and policy citations.
The sample estimate is attached automatically where applicable. The form accepts
one optional TXT or PDF file. To reproduce the missing-estimate variation,
load 001, remove its estimate, and submit the claim.

| Sample | Verified live result |
| --- | --- |
| 001 | Covered, €1,550 eligible, clauses C-01 and C-05 |
| 002 | Needs review, Unknown fraud risk, clause C-03 |
| 003 | Needs review via fraud review, with amount and date contradictions, clauses C-01 and C-04 |
| 004 | Not covered, clause C-02. Live fraud risk is Unknown while the fixture expects low. |

To enable live mode without prefixing the command each time, save the two
environment variables in `frontend/.env.local` and restart Vite. A checkout
without live-mode settings uses mock responses. Run `npm run build` from
`frontend/` for a type-checked production build using the selected settings.

See the [API contract](contracts/claims-api.md) and
[prototype report](output/pdf/VeriClaim-Report.pdf).
