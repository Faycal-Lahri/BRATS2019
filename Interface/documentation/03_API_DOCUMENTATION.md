# Contrat de l'API NeuroSeg

## Base et formats

- Base locale : `http://127.0.0.1:8000/api/v1`
- Documentation interactive : `http://127.0.0.1:8000/api/v1/docs`
- Les réponses structurées sont en JSON UTF-8 ; les prévisualisations sont des PNG.
- Les noms de modèle sont des identifiants fermés : `cnn_2d` et `unet_2d`.
- L'API ne retourne ni les chemins du dépôt, ni les tableaux MRI complets en JSON.

## Santé et catalogue

### `GET /health`

Retourne l'état du processus et indique si le dossier patient configuré existe.

```json
{
  "status": "ok",
  "service": "NeuroSeg API",
  "api_version": "v1",
  "patient_catalog_available": true
}
```

### `GET /models`

Retourne les deux architectures et la disponibilité locale de leurs fichiers. `available` signifie que le checkpoint existe ; le chargement Keras reste validé au moment de l'inférence.

### `GET /patients`

Retourne les identifiants NPZ disponibles et leur split connu. Cette route ne décompresse pas tous les NPZ ; les métadonnées d'un seul patient sont chargées à la demande.

```json
{
  "patients": [
    {"patient_id": "BraTS19_2013_0_1", "split": "train"}
  ],
  "total": 335
}
```

### `GET /patients/{patient_id}`

Retourne les formes, le nombre de coupes, l'intervalle axial conservé, la disponibilité d'un masque de référence, les modalités et les labels. Un identifiant non présent dans le catalogue retourne `404`.

### `GET /patients/{patient_id}/slices/{slice_index}/preview.png`

Produit une planche PNG des quatre canaux de la coupe demandée. Un indice hors limites retourne `404`.

### `GET /patients/{patient_id}/slices/{slice_index}/reference.png`

Retourne le masque de référence de la coupe en PNG. Si le patient n'a pas de masque, la route retourne `404`.

### `GET /results/comparison`

Retourne les dix métriques globales existantes, lues depuis les artefacts comparatifs, ainsi que l'effectif de test commun. Les valeurs sont des moyennes expérimentales, pas une prédiction pour le patient sélectionné.

## Créer et suivre une segmentation

### `POST /segmentations`

La requête est `multipart/form-data` et retourne `202 Accepted` avec l'identifiant de tâche.

**Patient interne :**

```text
model_id=unet_2d
patient_id=BraTS19_2013_0_1
```

**Import externe NIfTI :**

```text
model_id=cnn_2d
t1=<fichier .nii ou .nii.gz>
t1ce=<fichier .nii ou .nii.gz>
t2=<fichier .nii ou .nii.gz>
flair=<fichier .nii ou .nii.gz>
reference=<fichier .nii ou .nii.gz, facultatif>
```

Il faut fournir soit un `patient_id` interne, soit les quatre modalités externes ; les sources ne peuvent pas être combinées. L'import NIfTI refuse les géométries incompatibles, les dimensions différentes, les axes autres que LPS, un espacement différent de `(1, 1, 1)` mm, des affines non concordantes, les données non finies et les labels de référence inattendus. Les limites de taille sont décrites dans [BACKEND.md](./BACKEND.md).

Une réponse typique est :

```json
{
  "job_id": "e8f901...",
  "status": "queued",
  "progress": 0.0,
  "model_id": "unet_2d",
  "source_patient_id": "BraTS19_2013_0_1",
  "created_at": "2026-12-12T12:00:00Z",
  "updated_at": "2026-12-12T12:00:00Z",
  "slice_count": 135,
  "z_start": 6,
  "z_end": 141,
  "reference_available": true,
  "metrics": null,
  "class_counts": null,
  "error": null,
  "download_url": null
}
```

La progression est une fraction entre `0` et `1`. Les états possibles sont `queued`, `running`, `succeeded` et `failed`.

### `GET /segmentations/{job_id}`

Retourne l'état courant. Une réussite inclut les comptes de pixels prédits, les métriques calculées lorsqu'un masque de référence existe et un `download_url`. Une sensibilité indéfinie est `null`, jamais remplacée par zéro. Une tâche échouée contient un code et un message explicite sans trace Python ni chemin local.

### `GET /segmentations/{job_id}/slices/{slice_index}/preview.png`

Après succès, retourne une planche PNG FLAIR, labels prédits et superposition. Avant succès, la route retourne `409`; un indice absent retourne `404`.

### `GET /segmentations/{job_id}/slices/{slice_index}/modalities.png`

Retourne la planche PNG des quatre modalités d'entrée pour la tâche. Elle est disponible dès que la tâche existe.

### `GET /segmentations/{job_id}/slices/{slice_index}/reference.png`

Retourne le masque de référence de la coupe si la tâche en possède un. Une référence absente retourne `404`.

### `GET /segmentations/{job_id}/download`

Télécharge le masque restauré à la géométrie source. Une entrée NIfTI produit `.nii.gz` avec affine/en-tête source ; un patient NPZ produit `.npz`. Le téléchargement n'est disponible qu'après succès.

## Erreurs et codes HTTP

| Code | Signification |
|---|---|
| `202` | tâche acceptée |
| `400` | requête mal formée |
| `404` | patient, coupe ou tâche absent |
| `409` | résultat demandé avant fin de tâche |
| `413` | taille de fichier ou requête supérieure à la limite |
| `422` | modèle, source, géométrie ou données invalides |
| `429` | capacité de tâches atteinte |
| `503` | checkpoint, catalogue ou résultats nécessaires indisponibles |

Les erreurs de validation sont explicites, mais ne révèlent pas les chemins locaux ou les traces internes. Les détails d'implémentation et les commandes de démarrage figurent dans [BACKEND.md](./BACKEND.md) et [07_INSTALLATION_ET_UTILISATION.md](./07_INSTALLATION_ET_UTILISATION.md).
