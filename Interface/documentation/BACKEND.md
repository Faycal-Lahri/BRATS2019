# Backend NeuroSeg

## Rôle

Le backend FastAPI est l'unique frontière entre le navigateur et les fichiers locaux. Il expose le catalogue des patients, les résultats comparatifs, les aperçus PNG, les tâches de segmentation et les exports. Les routes et leurs formats sont détaillés dans [03_API_DOCUMENTATION.md](./03_API_DOCUMENTATION.md).

Le service réutilise `webapp.streamlit_legacy.core` pour la validation des patients, le prétraitement NIfTI, l'inférence, les métriques et la restauration des masques. Les poids sont chargés à la demande depuis les chemins configurés et ne sont jamais modifiés.

## Démarrage local

Depuis la racine du dépôt, après installation des dépendances Python décrite dans le [README Web](../README.md) :

```powershell
webapp\streamlit_legacy\.venv\Scripts\python.exe -m uvicorn webapp.backend.app.main:app --host 127.0.0.1 --port 8000
```

- Santé : `GET http://127.0.0.1:8000/api/v1/health`
- Documentation OpenAPI : `http://127.0.0.1:8000/api/v1/docs`
- Racine versionnée : `http://127.0.0.1:8000/api/v1`

Le démarrage suppose que `config/config.yaml`, les données nécessaires et les checkpoints attendus existent localement. Un checkpoint manquant ou incompatible produit une erreur explicite lors de l'inférence.

## Configuration

Les chemins de projet et de modèle sont résolus par `webapp.streamlit_legacy.config`. Les variables de chemin déjà prises en charge sont `NEUROSEG_PROJECT_ROOT`, `NEUROSEG_PATIENTS_DIR`, `NEUROSEG_CNN_MODEL` et `NEUROSEG_UNET_MODEL`.

| Variable backend | Valeur par défaut | Rôle |
|---|---:|---|
| `NEUROSEG_CORS_ORIGINS` | `http://127.0.0.1:5173,http://localhost:5173` | Origines navigateur autorisées |
| `NEUROSEG_MAX_UPLOAD_FILE_BYTES` | `67108864` | Taille maximale d'un fichier (64 Mio) |
| `NEUROSEG_MAX_UPLOAD_TOTAL_BYTES` | `268435456` | Taille maximale de la requête (256 Mio) |
| `NEUROSEG_MAX_RETAINED_JOBS` | `2` | Nombre maximal de tâches conservées |

Les limites doivent être des entiers strictement positifs. Pour les remplacer sous PowerShell, définir la variable dans le terminal qui lancera l'API, par exemple :

```powershell
$env:NEUROSEG_MAX_UPLOAD_FILE_BYTES = "67108864"
```

## Exécution et cycle de vie

Les tâches sont conservées en mémoire et exécutées par un seul worker TensorFlow. Le client reçoit un identifiant, puis consulte l'état `queued`, `running`, `succeeded` ou `failed`. La progression est une fraction de `0` à `1`.

La capacité est bornée. Lorsque la file est pleine, l'API répond `429` plutôt que d'accumuler des inférences. Les anciennes tâches terminées peuvent être supprimées pour faire de la place. Un redémarrage de l'API perd l'état des tâches ; une configuration multi-worker n'est pas prise en charge.

Les uploads NIfTI sont limités avant leur traitement, validés par le cœur métier et conservés temporairement en mémoire. Les fichiers ne sont pas ajoutés au catalogue ni gardés comme archives permanentes. Les détails d'acceptation et d'export sont dans [04_PREPROCESSING_ET_INFERENCE.md](./04_PREPROCESSING_ET_INFERENCE.md).

## Erreurs et journaux

Les erreurs de requête sont renvoyées avec un code HTTP et un message exploitable. Les erreurs internes d'inférence sont consignées dans les journaux locaux ; la réponse au navigateur ne contient ni trace Python ni chemin local.

L'API écoute sur la boucle locale par défaut. Ne pas l'exposer sur un réseau non fiable sans authentification, autorisation, politique de conservation et revue de sécurité adaptées.
