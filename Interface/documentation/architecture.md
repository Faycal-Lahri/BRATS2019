# Architecture technique de l’interface NeuroSeg

## 1. Vue d’ensemble

L’interface web **NeuroSeg** est composée de deux sous-systèmes découplés :
- **Frontend (`Interface/frontend/`)** : application monopage **React 19 + TypeScript + Vite**, communiquant avec l’API via `/api/v1` (proxy Vite vers `http://127.0.0.1:8000`).
- **Backend (`Interface/backend/`)** : API REST **FastAPI** chargeant les checkpoints Keras (`best_cnn.keras`, `best_unet.keras`), les volumes prétraités `.npz` et les résultats CSV/JSON depuis `BRATS2019_Project/`.

## 2. Flux de données

```text
[React Frontend (5173)]  --HTTP/JSON-->  [FastAPI Backend (8000)]
                                              ├── app/settings.py -> BRATS2019_Project/config/config.yaml
                                              ├── app/services/catalog.py -> splits/*.csv + results/*.csv
                                              ├── app/services/jobs.py -> app/core/inference.py + metrics.py
                                              └── app/services/rendering.py -> images PNG (coupes + masques)
```
