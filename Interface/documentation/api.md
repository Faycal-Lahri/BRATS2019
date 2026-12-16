# Documentation de l’API FastAPI (`/api/v1`)

- `GET /api/v1/health` : état de l’API, disponibilité du catalogue patients et des checkpoints.
- `GET /api/v1/models` : liste des modèles (`CNN 2D`, `U-Net 2D`), nombre de paramètres et disponibilité.
- `GET /api/v1/patients` : liste des 335 patients prétraités avec leur split (`train`, `validation`, `test`) et groupe (`HGG`, `LGG`).
- `GET /api/v1/patients/{patient_id}` : métadonnées d’un patient (nombre de coupes, axes `z_start`–`z_end`, présence du masque de référence).
- `GET /api/v1/patients/{patient_id}/slices/{slice_index}` : rendu PNG des 4 modalités IRM et du masque de référence pour une coupe donnée.
- `GET /api/v1/comparison` : métriques comparatives réelles (`CNN 2D` vs `U-Net 2D`) sur les 51 patients de test.
- `POST /api/v1/segmentations` : lance une tâche asynchrone d’inférence (patient du projet ou upload de 4 fichiers NIfTI).
- `GET /api/v1/segmentations/{job_id}` : statut (`queued`, `running`, `succeeded`, `failed`), progression et métriques patient.
- `GET /api/v1/segmentations/{job_id}/slices/{slice_index}` : rendu PNG de la prédiction et superposition sur FLAIR.
