# NeuroSeg — application Web BraTS 2019

NeuroSeg est une application locale de démonstration pour explorer les données prétraitées BraTS 2019, comparer les résultats expérimentaux existants et lancer une segmentation avec les checkpoints CNN 2D et U-Net 2D du projet. Elle regroupe React/TypeScript, FastAPI et l'ancienne interface Streamlit sous `webapp/`, sans copier les données, modèles ou résultats.

> **Prototype académique uniquement.** NeuroSeg ne constitue pas un dispositif médical, ne fournit pas de diagnostic et ne doit pas être utilisé pour orienter une décision clinique.

## Captures réelles de l'application

Les images ci-dessous sont des captures de l'application NeuroSeg exécutée localement, pas des maquettes. Les pages d'accueil et de comparaison affichent les données/résultats locaux. Pour ne pas publier de coupe issue d'un patient, la capture du résultat d'inférence utilise des volumes NIfTI synthétiques non cliniques ; le masque est toutefois produit par le véritable parcours de l'application et le checkpoint local.

![Page d'accueil NeuroSeg](documentation/screenshots/webapp-home.png)

![Aperçu du dataset](documentation/screenshots/webapp-dataset.png)

![Comparaison expérimentale CNN et U-Net](documentation/screenshots/webapp-comparison.png)

![Interface de segmentation](documentation/screenshots/webapp-segmentation.png)

![Résultat d'inférence avec superposition du masque](documentation/screenshots/webapp-segmentation-result.png)

## 1. Objectif

L'application fournit deux pages principales :

1. **Accueil** : présentation de la cohorte, disponibilité des ressources et comparaison des résultats agrégés du CNN et du U-Net.
2. **Segmentation** : sélection d'un patient prétraité ou import de quatre modalités NIfTI, choix du modèle, suivi de l'inférence, visualisation du masque et export.

L'application utilise les checkpoints enregistrés en lecture seule. Elle n'entraîne aucun modèle et ne modifie ni les données ni les résultats expérimentaux.

## 2. Technologies

| Partie | Technologies |
|---|---|
| Interface Web | React 19, TypeScript, Vite, React Router, Lucide |
| API | FastAPI, Pydantic, Uvicorn |
| Inférence | TensorFlow/Keras, NumPy |
| Imagerie et données | NiBabel, NumPy, pandas |
| Interface historique | Streamlit |
| Vérification | unittest, TypeScript, build Vite |

## 3. Architecture globale

```mermaid
flowchart LR
    U[Utilisateur] --> FE[React + TypeScript]
    FE -->|REST JSON / multipart| API[FastAPI]
    FE -->|PNG, suivi et export| API
    API --> CORE[Cœur métier partagé]
    CORE --> DATA[Patients NPZ et CSV locaux]
    CORE --> MODEL[Checkpoints CNN / U-Net]
    CORE --> RESULT[Résultats expérimentaux]
    LEGACY[Streamlit historique] --> CORE
    CFG[config/config.yaml à la racine] --> API
    CFG --> LEGACY
```

Le navigateur ne lit pas les fichiers locaux. L'API résout les ressources depuis la configuration du projet et ne retourne pas les chemins internes ou les volumes MRI sous forme de JSON.

## 4. Structure

```text
BRATS2019/
├── webapp/
│   ├── frontend/                 React + TypeScript + Vite
│   │   └── src/{api,components,pages,styles,types}/
│   ├── backend/                  API FastAPI et tests
│   │   ├── app/{api,services}/
│   │   └── tests/
│   ├── streamlit_legacy/         Ancienne interface et cœur métier partagé
│   │   ├── core/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── styles/
│   │   ├── assets/
│   │   └── tests/
│   ├── config/                   Notes sur la configuration Web
│   ├── documentation/            Architecture, API, tests et sécurité
│   │   └── screenshots/          Captures réelles de l'application
│   ├── .streamlit/               Configuration de Streamlit
│   ├── README.md
│   └── .gitignore
├── config/                       Configuration de recherche partagée
├── BRATS2019_Project/             Données prétraitées, non dupliquées
├── checkpoints/                   Modèles entraînés, non dupliqués
├── results/                       Résultats expérimentaux, non dupliqués
├── notebooks/                     Expériences de recherche
├── src/                            Code de recherche
├── report/                         Rapport
└── Data_Brats/                     Données brutes locales
```

`config/config.yaml` reste à la racine : les notebooks et scripts de recherche l'utilisent aussi. `webapp/backend/.env.example` documente les overrides de l'application. Les règles de configuration sont détaillées dans [config/README.md](config/README.md).

## 5. Pages de l'application

### Accueil

La page d'accueil consulte l'API pour afficher les patients disponibles, les splits, les modalités, les checkpoints et les mesures comparatives présentes dans les résultats. Les cartes de métriques sont des résultats expérimentaux agrégés ; elles ne prédisent pas la performance sur un patient particulier.

### Segmentation

La page de segmentation permet :

- de choisir un patient prétraité du catalogue local ;
- ou d'importer T1, T1ce, T2 et FLAIR au format NIfTI, avec masque de référence facultatif ;
- de sélectionner le CNN 2D ou le U-Net 2D disponible ;
- de parcourir les coupes, suivre la progression, examiner le résultat et télécharger le masque.

Les imports NIfTI doivent respecter la grille BraTS attendue : dimensions `240 × 240 × 155`, orientation LPS, espacement 1 mm et affines concordantes. Aucun recalage ou rééchantillonnage implicite n'est appliqué.

L'interface conserve le style Apple-inspired du projet : mise en page épurée et responsive, thème clair/sombre selon la préférence système et animations réduites si l'utilisateur préfère limiter les mouvements.

## 6. Dataset

Le dataset de travail est BraTS 2019. Dans la préparation actuelle du projet, 335 patients prétraités sont recensés : 234 entraînement, 50 validation et 51 test. Les patients NPZ, CSV de splits et volumes bruts restent dans leurs dossiers respectifs et ne sont pas copiés dans `webapp/`.

Chaque patient utilise quatre modalités co-enregistrées, dans cet ordre : T1, T1ce, T2 et FLAIR. Les tableaux prétraités contiennent des coupes `240 × 240` à quatre canaux et, si disponible, un masque de référence. Les labels originaux BraTS `0, 1, 2, 4` sont remappés vers `0, 1, 2, 3` : fond, NCR/NET, œdème (ED), tumeur rehaussée (ET).

## 7. Modèles et comparaison

- **CNN 2D** : réseau convolutionnel appliqué coupe par coupe, 44 484 paramètres.
- **U-Net 2D** : encodeur-décodeur avec connexions de saut, 1 945 716 paramètres.

Les modèles reçoivent `240 × 240 × 4` et prédisent quatre classes. Les métriques comparatives proviennent des CSV produits lors des expériences et sont lues par l'API ; elles ne sont ni recalculées depuis les pages Web ni modifiées.

## 8. Pipeline de segmentation

1. La route vérifie le modèle demandé et la source de données.
2. Un patient interne est sélectionné depuis une liste autorisée et son NPZ est validé. Pour un upload, le serveur borne les tailles et contrôle les fichiers NIfTI et leurs géométries.
3. Le prétraitement produit les modalités dans le format d'entrée attendu.
4. Le checkpoint Keras est chargé à la demande puis réutilisé en cache tant que le fichier n'a pas changé.
5. L'inférence est exécutée par lots de coupes par une file locale à un seul worker. L'API retourne l'état et la progression.
6. Quand une référence existe, les métriques patient sont calculées ; les valeurs mathématiquement indéfinies restent indisponibles.
7. Le résultat est affiché en PNG et peut être exporté en NPZ (patient interne) ou NIfTI (entrée NIfTI).

Les détails du flux sont dans [04_PREPROCESSING_ET_INFERENCE.md](documentation/04_PREPROCESSING_ET_INFERENCE.md) et les relations entre modules sont documentées dans [02_RELATIONS_ENTRE_FICHIERS.md](documentation/02_RELATIONS_ENTRE_FICHIERS.md).

## 9. Communication React / FastAPI

Le frontend appelle `/api/v1` via `src/api/client.ts`. Les appels utilisent JSON pour la santé, le catalogue et les métriques, multipart pour créer une tâche et PNG pour les aperçus. Les tâches sont interrogées par identifiant jusqu'à leur état final.

| Endpoint | Usage |
|---|---|
| `GET /api/v1/health` | Santé de l'API |
| `GET /api/v1/models` | Modèles et disponibilité des checkpoints |
| `GET /api/v1/patients` | Catalogue local |
| `GET /api/v1/patients/{id}` | Métadonnées du patient |
| `GET /api/v1/results/comparison` | Comparaison expérimentale |
| `POST /api/v1/segmentations` | Création d'une tâche |
| `GET /api/v1/segmentations/{job_id}` | Suivi de tâche |
| `GET /api/v1/segmentations/{job_id}/slices/{index}/preview.png` | Aperçu de résultat |
| `GET /api/v1/segmentations/{job_id}/download` | Export du masque |

Le contrat complet figure dans [03_API_DOCUMENTATION.md](documentation/03_API_DOCUMENTATION.md).

## 10. Installation

Prérequis : Windows 10/11, Python 3.12 64 bits, Node.js et npm. Les données prétraitées et checkpoints requis doivent être présents localement. Ils ne sont pas téléchargés par ces commandes.

Depuis la racine du dépôt, créer l'environnement Python et installer les deux ensembles de dépendances :

```powershell
py -3.12 -m venv webapp\streamlit_legacy\.venv
$python = ".\webapp\streamlit_legacy\.venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r webapp\streamlit_legacy\requirements.txt
& $python -m pip install -r webapp\backend\requirements.txt
```

Installer les dépendances JavaScript :

```powershell
Set-Location webapp\frontend
npm ci
```

## 11. Configuration

Le backend trouve la racine du projet en remontant jusqu'à `config/config.yaml`. Les chemins par défaut vers les données, les checkpoints et les résultats sont ainsi partagés avec le projet de recherche.

| Variable | Rôle |
|---|---|
| `NEUROSEG_PROJECT_ROOT` | Racine du dépôt, si détection automatique impossible |
| `NEUROSEG_PATIENTS_DIR` | Remplacement du dossier de patients |
| `NEUROSEG_CNN_MODEL` / `NEUROSEG_UNET_MODEL` | Remplacement des checkpoints |
| `NEUROSEG_CORS_ORIGINS` | Origines frontend autorisées |
| `NEUROSEG_MAX_UPLOAD_FILE_BYTES` | Limite par upload, 64 Mio par défaut |
| `NEUROSEG_MAX_UPLOAD_TOTAL_BYTES` | Limite cumulée, 256 Mio par défaut |
| `NEUROSEG_MAX_RETAINED_JOBS` | Nombre de tâches conservées, 2 par défaut |

Les variables backend et valeurs par défaut figurent dans [backend/.env.example](backend/.env.example). Pour les personnaliser, copier ce fichier en `webapp/backend/.env`; ne jamais ajouter le fichier `.env` à Git.

## 12. Lancement

Dans un premier terminal à la racine du dépôt, démarrer l'API :

```powershell
.\webapp\streamlit_legacy\.venv\Scripts\python.exe -m uvicorn webapp.backend.app.main:app --host 127.0.0.1 --port 8000
```

Si le fichier `webapp/backend/.env` existe, ajouter `--env-file webapp/backend/.env` à la commande. Dans un second terminal :

```powershell
Set-Location webapp\frontend
npm run dev
```

Ouvrir `http://127.0.0.1:5173`. La documentation interactive FastAPI est accessible sur `http://127.0.0.1:8000/api/v1/docs`. Arrêter les serveurs avec `Ctrl+C`.

L'interface Streamlit historique se lance séparément :

```powershell
Set-Location webapp
$env:PYTHONPATH = (Resolve-Path ..).Path
.\streamlit_legacy\.venv\Scripts\python.exe -m streamlit run .\streamlit_legacy\app.py
```

## 13. Tests et build

Depuis la racine :

```powershell
$python = ".\webapp\streamlit_legacy\.venv\Scripts\python.exe"
& $python -m unittest discover -s webapp\streamlit_legacy\tests -v
& $python -m unittest discover -s webapp\backend\tests -v
& $python -m compileall webapp\backend\app webapp\streamlit_legacy\core
& $python -m pip check
npm --prefix webapp\frontend run build
```

Les tests de l'API utilisent des données et modèles de test ; une inférence réelle nécessite les patients prétraités et les checkpoints locaux. Le frontend ne dispose pas actuellement d'un runner de tests unitaires distinct.

## 14. Documentation technique

- [Architecture globale](documentation/01_ARCHITECTURE.md)
- [Relations entre fichiers](documentation/02_RELATIONS_ENTRE_FICHIERS.md)
- [Contrat de l'API](documentation/03_API_DOCUMENTATION.md)
- [Données, prétraitement et inférence](documentation/04_PREPROCESSING_ET_INFERENCE.md)
- [Sécurité](documentation/05_SECURITE.md)
- [Tests et validation](documentation/06_TESTS.md)
- [Installation et utilisation](documentation/07_INSTALLATION_ET_UTILISATION.md)
- [Détails backend](documentation/BACKEND.md)
- [Détails frontend](documentation/FRONTEND.md)
- [Audit de l'existant](documentation/AUDIT_EXISTANT.md)
- [Guide Streamlit historique](streamlit_legacy/README.md)

## 15. Sécurité et limites

Le catalogue des patients et les chemins de modèles sont contrôlés côté serveur. Les uploads sont limités et validés, les fichiers temporaires ne sont pas conservés comme archives et l'API ne retourne ni chemin interne ni volume complet en JSON. En développement, les serveurs n'écoutent que sur la boucle locale.

L'application ne fournit pas d'authentification, d'isolation multi-utilisateur ou de stockage persistant des tâches. Ne pas l'exposer sur un réseau non fiable. Les volumes IRM et masques sont des données sensibles : ne pas les publier ni les inclure dans les captures ou journaux.

Les données de BraTS 2019 et les scores expérimentaux ne démontrent pas une généralisation clinique. NeuroSeg est un prototype académique non destiné au diagnostic clinique.
