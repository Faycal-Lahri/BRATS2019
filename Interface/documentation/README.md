# Documentation de l'interface Web (NeuroSeg — BraTS 2019)

Ce dossier contient l'interface web complète permettant de visualiser les résultats du projet et d'exécuter des segmentations de tumeurs cérébrales sur IRM multimodales (**T1**, **T1ce**, **T2**, **FLAIR**) à l'aide des modèles **CNN 2D** et **U-Net 2D**.

---

## 1. Architecture de l'interface

```text
Interface/
├── backend/                    # API REST FastAPI
│   ├── app/
│   │   ├── main.py             # Point d'entrée FastAPI + configuration CORS
│   │   ├── settings.py         # Résolution des chemins (BRATS2019_Project/config/config.yaml, checkpoints, results)
│   │   ├── schemas.py          # Modèles Pydantic (requêtes / réponses)
│   │   ├── middleware.py       # Middlewares HTTP
│   │   ├── api/v1/
│   │   │   ├── router.py       # Routeur principal /api/v1
│   │   │   └── routes/
│   │   │       ├── catalog.py          # Liste des patients, modèles et métriques globales
│   │   │       └── segmentations.py    # Lancement et récupération des jobs de segmentation
│   │   └── services/
│   │       ├── catalog.py      # Lecture des splits et résultats (CNN / U-Net)
│   │       ├── jobs.py         # Exécution et gestion des tâches de segmentation
│   │       └── rendering.py    # Génération des rendus visuels (coupes + masques superposés)
│   ├── tests/test_api.py       # Tests automatisés de l'API
│   └── requirements.txt        # Dépendances Python du backend
│
├── frontend/                   # Application React + TypeScript + Vite
│   ├── src/
│   │   ├── App.tsx             # Routage principal (Accueil / Segmentation)
│   │   ├── api/client.ts       # Client HTTP vers le backend FastAPI
│   │   ├── pages/
│   │   │   ├── HomePage.tsx            # Vue d'ensemble et comparaison CNN 2D vs U-Net 2D
│   │   │   └── SegmentationPage.tsx    # Sélection patient / upload et visualisation coupe par coupe
│   │   ├── components/
│   │   │   ├── Navigation.tsx
│   │   │   └── MetricComparison.tsx
│   │   └── types/index.ts
│   ├── package.json
│   └── vite.config.ts
│
└── documentation/
    └── README.md               # Présent document
```

---

## 2. Pipeline de données et d'inférence

1. **Résolution de la configuration (`settings.py`)** :
   - Recherche automatiquement `BRATS2019_Project/config/config.yaml` à la racine du dépôt.
   - Localise les patients prétraités (`BRATS2019_Project/processed_data/patients/*.npz`), les splits (`train`, `validation`, `test`), les modèles entraînés (`best_cnn.keras`, `best_unet.keras`) et les fichiers de résultats (`results/cnn/`, `results/unet/`, `results/comparison/`).
2. **Catalogue et métriques (`/api/v1/...`)** :
   - Le service `catalog.py` lit les CSV de comparaison (`comparaison_metriques_globales.csv`, `patients_communs.csv`) et expose les performances réelles au frontend (`HomePage.tsx`).
3. **Segmentation d'un patient (`/api/v1/segmentations`)** :
   - Le patient est soit sélectionné depuis le jeu de test prétraité (`.npz`), soit fourni via upload de fichiers NIfTI.
   - Les 4 modalités (`T1`, `T1ce`, `T2`, `FLAIR`) sont normalisées et empilées en entrée `(240, 240, 4)`.
   - Le modèle choisi (**CNN 2D** ou **U-Net 2D**) prédit les probabilités des 4 classes (`0: Fond`, `1: NCR/NET`, `2: ED`, `3: ET`).
   - `rendering.py` génère les images de coupes et les superpositions couleur, puis les métriques (`Dice`, `IoU`, `Sensitivity` sur `WT`, `TC`, `ET`) sont calculées et retournées au frontend.

---

## 3. Lancement en local

### Backend (FastAPI)
```bash
cd Interface/backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- API disponible sur : `http://127.0.0.1:8000`
- Documentation interactive Swagger : `http://127.0.0.1:8000/docs`

### Frontend (React + Vite)
```bash
cd Interface/frontend
npm install
npm run dev
```
- Interface web disponible sur : `http://localhost:5173`
