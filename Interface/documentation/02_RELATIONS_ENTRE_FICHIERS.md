# Relations entre les fichiers NeuroSeg

Ce document décrit l'architecture réellement présente sous `webapp/`. Les données, configurations de recherche, checkpoints et résultats restent dans leurs emplacements à la racine du dépôt. Les chemins cités comme `config/config.yaml` sont donc relatifs à la racine de `BRATS2019/`, et non à `webapp/`.

## 1. Vue globale

```mermaid
flowchart LR
    U[Utilisateur] --> UI[React : App.tsx]
    UI --> HP[HomePage]
    UI --> SP[SegmentationPage]
    HP --> CLIENT[api/client.ts]
    SP --> CLIENT
    CLIENT -->|JSON, multipart, PNG| API[FastAPI : app/main.py]
    API --> ROUTER[api/v1/router.py]
    ROUTER --> CR[catalog.py route]
    ROUTER --> SR[segmentations.py route]
    CR --> CS[services/catalog.py]
    SR --> JS[services/jobs.py]
    SR --> RS[services/rendering.py]
    CS --> CORE[streamlit_legacy/core]
    JS --> CORE
    RS --> CORE
    CORE --> CFG[config/config.yaml à la racine]
    CORE --> DATA[NPZ, CSV, checkpoints locaux]
```

Le navigateur ne lit aucun fichier du dépôt directement. Il communique avec l'API sur `/api/v1`; en développement, Vite relaie ces requêtes de `127.0.0.1:5173` vers `127.0.0.1:8000`.

## 2. Relations côté React

- `src/main.tsx` initialise React et charge `src/styles/styles.css`.
- `src/App.tsx` installe le routeur et la navigation, puis expose exactement `/` (accueil) et `/segmentation`.
- `src/pages/HomePage.tsx` charge l'état du service, les modèles, le catalogue et les métriques par le client HTTP. `MetricComparison.tsx` affiche les valeurs comparatives fournies par l'API.
- `src/pages/SegmentationPage.tsx` gère la sélection du patient ou des fichiers NIfTI, le modèle, la coupe visualisée, l'envoi du travail, le suivi d'état et le téléchargement.
- `src/components/Navigation.tsx` fournit les liens des deux pages.
- `src/api/client.ts` centralise les requêtes JSON, les validations préalables d'upload et la construction des URLs de prévisualisation.
- `src/types/index.ts` définit les types de réponse attendus. `src/styles/styles.css` porte le thème, la disposition responsive et les animations.

## 3. Services frontend et routes FastAPI

| Action frontend | Endpoint FastAPI | Résultat consommé |
|---|---|---|
| `getHealth()` | `GET /api/v1/health` | Santé de l'API et disponibilité du catalogue |
| `getModels()` | `GET /api/v1/models` | Modèles et checkpoints disponibles |
| `getPatients()` | `GET /api/v1/patients` | Identifiants et splits des patients |
| `getPatient(id)` | `GET /api/v1/patients/{id}` | Métadonnées de patient et nombre de coupes |
| `getComparison()` | `GET /api/v1/results/comparison` | Résultats agrégés déjà présents dans le projet |
| Aperçu patient | `GET /api/v1/patients/{id}/slices/{index}/preview.png` | Planche PNG des quatre modalités |
| Référence patient | `GET /api/v1/patients/{id}/slices/{index}/reference.png` | Masque de référence PNG, si disponible |
| `createSegmentation()` | `POST /api/v1/segmentations` | Création d'une tâche, depuis un patient ou quatre fichiers NIfTI |
| Suivi de tâche | `GET /api/v1/segmentations/{job_id}` | Statut, progression, métriques et URL de téléchargement |
| Aperçu de résultat | `GET /api/v1/segmentations/{job_id}/slices/{index}/preview.png` | FLAIR et superposition du masque prédit |
| Aperçu des entrées | `GET /api/v1/segmentations/{job_id}/slices/{index}/modalities.png` | Modalités d'entrée de la tâche |
| Référence de tâche | `GET /api/v1/segmentations/{job_id}/slices/{index}/reference.png` | Référence, si le patient en possède une |
| Export | `GET /api/v1/segmentations/{job_id}/download` | Masque restauré en NPZ ou NIfTI |

Les appels JSON sont définis dans `frontend/src/api/client.ts`. Les URLs d'images sont également construites à cet endroit. La page de segmentation effectue le polling de l'endpoint de statut jusqu'à l'état terminal `succeeded` ou `failed`.

## 4. Relations routes → services métier

- `backend/app/main.py` construit l'application, configure CORS local et installe `RequestBodyLimitMiddleware`.
- `backend/app/api/v1/router.py` regroupe les routes versionnées.
- `backend/app/api/v1/routes/catalog.py` sert la santé, les modèles, les patients, les aperçus de référence et la comparaison au moyen de `services/catalog.py` et `services/rendering.py`.
- `backend/app/api/v1/routes/segmentations.py` valide la requête, charge le patient interne ou les fichiers uploadés, crée la tâche et sert statut, PNG et export.
- `backend/app/services/catalog.py` limite les identifiants aux fichiers NPZ présents, lit les CSV de splits/résultats et met en cache les patients validés.
- `backend/app/services/jobs.py` conserve une file et un nombre de travaux bornés, exécute une seule inférence TensorFlow à la fois, mesure les résultats si une référence existe, et journalise les exceptions internes.
- `backend/app/services/rendering.py` convertit les coupes en PNG d'aperçu.
- `backend/app/settings.py` assemble les paramètres runtime à partir de la configuration de projet et des variables d'environnement.
- `backend/app/schemas.py` définit les contrats Pydantic. `backend/app/middleware.py` limite aussi le corps multipart entier.

## 5. Chargement du modèle

`services/catalog.py` donne à l'interface un identifiant fermé (`cnn_2d` ou `unet_2d`) et indique si le fichier de checkpoint attendu existe. La route de création n'accepte pas un chemin de fichier ni un nom libre : `services/jobs.py` résout l'identifiant vers le chemin issu de la configuration, puis charge le modèle via `streamlit_legacy/core/model_loader.py`.

Le chargement Keras est paresseux. Le cache est indexé par chemin, date de modification et taille du checkpoint ; un fichier modifié est donc rechargé. Le chargeur vérifie les formes d'entrée/sortie et le service contrôle le nombre de paramètres attendu. Les checkpoints restent en lecture seule et ne sont ni copiés ni modifiés par l'application.

## 6. Pipeline preprocessing → inference → postprocessing

```mermaid
sequenceDiagram
    participant B as Navigateur React
    participant R as Route FastAPI
    participant P as core/preprocessing.py
    participant J as services/jobs.py
    participant M as Checkpoint Keras
    participant O as core/postprocessing.py

    B->>R: patient_id OU quatre fichiers NIfTI
    R->>R: validation modèle et limites d'upload
    alt patient prétraité
        R->>P: charger NPZ autorisé
        P->>P: contrôler clés, formes, labels, valeurs
    else fichiers externes
        R->>P: décoder et valider modalités et géométrie
        P->>P: normaliser et assembler PatientData
    end
    R->>J: soumettre PatientData + model_id
    J->>M: charger checkpoint à la demande
    J->>P: inférence par lots de coupes
    P-->>J: prédiction de labels
    J->>J: métriques si référence, comptes et statut final
    B->>R: interroger statut et demander aperçu
    R-->>B: JSON d'état et PNG overlay
    B->>R: demander le téléchargement
    R->>O: restaurer le masque à la grille source et exporter
    O-->>B: NPZ interne ou NIfTI externe
```

### Détails du flux

1. **Entrée interne** : la route accepte un identifiant figurant dans le catalogue. `services/catalog.py` construit ensuite le chemin sous le dossier autorisé et `core/preprocessing.py` vérifie le NPZ (`images`, `masks`, métadonnées et valeurs).
2. **Entrée NIfTI** : chaque fichier et le corps complet sont bornés en taille. Les noms fournis ne servent pas à construire de chemin. `load_nifti_uploads` vérifie la présence des modalités, la forme, l'orientation, l'espacement, les affines et les valeurs, puis produit la même structure métier `PatientData`.
3. **Prétraitement** : les modalités T1, T1ce, T2 et FLAIR sont alignées selon le contrat strict du projet et converties au format attendu par les modèles. Aucune réorientation ou rééchantillonnage implicite n'est appliqué aux imports incompatibles.
4. **Inférence** : `core/inference.py` traite le volume coupe par coupe en lots et retourne des labels parmi quatre classes. Le gestionnaire actualise la progression.
5. **Évaluation** : si un masque de référence est disponible, les métriques patient sont calculées ; les valeurs mathématiquement indéfinies restent nulles. Les résultats globaux de la page d'accueil proviennent des CSV expérimentaux existants et ne sont pas recalculés.
6. **Post-traitement** : `core/postprocessing.py` remet le masque dans la forme originale à l'aide des bornes de recadrage et conserve l'affine/l'en-tête source pour les entrées NIfTI. Le navigateur reçoit des PNG dérivés pour l'inspection et un export explicite au téléchargement.

## 7. Configuration et fichiers importants

`streamlit_legacy/config.py` découvre la racine du dépôt à partir de `config/config.yaml`. Il lit ensuite ce fichier comme configuration de recherche partagée, et résout les chemins par défaut vers les NPZ, les CSV, les checkpoints et les résultats. `backend/.env.example` décrit les overrides propres au service Web. La configuration de recherche n'est pas déplacée ni fusionnée avec `webapp/config/`.

| Fichier | Rôle | Dépendances | Utilisé par |
|---|---|---|---|
| `frontend/src/main.tsx` | Point d'entrée React et CSS | `App.tsx`, `styles/styles.css` | Vite |
| `frontend/src/App.tsx` | Routes des deux pages et navigation | `Navigation`, pages | `main.tsx` |
| `frontend/src/components/Navigation.tsx` | Navigation entre accueil et segmentation | React Router | `App.tsx` |
| `frontend/src/components/MetricComparison.tsx` | Comparaison des métriques expérimentales | Types `MetricRow` | `HomePage.tsx` |
| `frontend/src/pages/HomePage.tsx` | Présentation du dataset, états et performances | API client, `MetricComparison` | `App.tsx` |
| `frontend/src/pages/SegmentationPage.tsx` | Sélection, inférence, affichage et export | API client, types | `App.tsx` |
| `frontend/src/api/client.ts` | Appels HTTP, validations et URLs d'images | `types/index.ts`, `fetch` | Les deux pages |
| `frontend/src/types/index.ts` | Contrats TypeScript | Aucun module runtime | Client et pages |
| `frontend/src/styles/styles.css` | Thèmes clair/sombre et responsive | Classes des composants | `main.tsx` |
| `frontend/vite.config.ts` | Proxy local `/api/v1` vers FastAPI | Vite | Serveur Vite |
| `backend/app/main.py` | Fabrique FastAPI, CORS et cycle de vie | Router, settings, middleware, jobs | Uvicorn |
| `backend/app/api/v1/router.py` | Agrégation des routes versionnées | Routes catalog et segmentations | `main.py` |
| `backend/app/api/v1/routes/catalog.py` | Endpoints de lecture du projet | Services catalog et rendering | Router v1 |
| `backend/app/api/v1/routes/segmentations.py` | Création, suivi, aperçu et export | Préprocessing, services jobs/catalog/rendering | Router v1 |
| `backend/app/services/catalog.py` | Catalogue allowlist, CSV, modèle et NPZ | Config et cœur preprocessing/results | Routes catalog et segmentations |
| `backend/app/services/jobs.py` | File bornée, modèles, inférence et métriques | Cœur métier et paramètres settings | Routes segmentations, état FastAPI |
| `backend/app/services/rendering.py` | Génération de PNG | `PatientData`, NumPy et Pillow | Routes catalog et segmentations |
| `backend/app/settings.py` | Paramètres runtime et limites | Configuration du projet | `main.py`, services |
| `backend/app/schemas.py` | Réponses et erreurs validées | Pydantic | Routes |
| `backend/app/middleware.py` | Limite du corps HTTP multipart | ASGI | `main.py` |
| `streamlit_legacy/config.py` | Contrat des classes et chemins partagés | `config/config.yaml`, variables d'environnement | Backend et Streamlit |
| `streamlit_legacy/core/preprocessing.py` | Chargement/validation NPZ et NIfTI | Config, NumPy, NiBabel | Catalogue, routes, tâches Streamlit |
| `streamlit_legacy/core/model_loader.py` | Chargement Keras avec validation de formes | Config, TensorFlow, checkpoint local | `services/jobs.py`, Streamlit |
| `streamlit_legacy/core/inference.py` | Prédiction par lots de coupes | Config, modèle Keras | `services/jobs.py`, Streamlit |
| `streamlit_legacy/core/postprocessing.py` | Restauration et export des labels | `PatientData`, NumPy, NiBabel | `services/jobs.py` |
| `streamlit_legacy/core/results.py` | Lecture des CSV expérimentaux et splits | Configuration de chemins, pandas | Service catalogue |
| `backend/.env.example` | Modèle des overrides locaux API | Paramètres `NEUROSEG_*` | Démarrage local |
| `config/README.md` | Explique la séparation config recherche / interface | Configuration à la racine, `.env.example` | Développeurs |
| `documentation/01_ARCHITECTURE.md` | Vue d'ensemble de l'architecture | Architecture courante | Documentation |
| `documentation/03_API_DOCUMENTATION.md` | Contrats HTTP | Schémas et routes réelles | Développeurs frontend/backend |
| `README.md` | Installation et présentation de l'application | Captures et commandes | Utilisateurs/développeurs |

## 8. Résultat retourné au frontend

Après création, l'API renvoie un identifiant de tâche et un statut. Le navigateur interroge le statut puis affiche la progression, les éventuelles métriques et les images de coupe. Les routes de rendu ne retournent que des PNG ; le téléchargement renvoie un fichier NPZ ou NIfTI selon le type de source. Les chemins internes, les tableaux MRI complets et les traces Python ne sont pas exposés au navigateur.
