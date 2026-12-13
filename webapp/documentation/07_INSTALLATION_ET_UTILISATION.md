# Exploitation locale

## Prérequis et fichiers

- Windows 10/11, Python 3.12 64 bits, Node.js et npm.
- Dépendances Python de `webapp/streamlit_legacy/requirements.txt` et `webapp/backend/requirements.txt`.
- Dépendances frontend de `webapp/frontend/package-lock.json`.
- Données prétraitées configurées et checkpoints attendus sous `checkpoints/cnn/` et `checkpoints/unet/`.

L'installation initiale est détaillée dans le [README de NeuroSeg](../README.md). Les données BraTS ne sont pas téléchargées automatiquement.

## Lancement

Ouvrir deux terminaux depuis la racine du dépôt.

Terminal 1 — API :

```powershell
webapp\streamlit_legacy\.venv\Scripts\python.exe -m uvicorn webapp.backend.app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend :

```powershell
Set-Location webapp\frontend
npm run dev
```

Ouvrir `http://127.0.0.1:5173`. Vite relaie `/api/v1` vers l'API sur le port 8000. Pour arrêter un processus de développement, utiliser `Ctrl+C` dans son terminal.

L'ancienne interface reste indépendante :

```powershell
Set-Location webapp
$env:PYTHONPATH = (Resolve-Path ..).Path
.\streamlit_legacy\.venv\Scripts\python.exe -m streamlit run .\streamlit_legacy\app.py
```

## Configuration et supervision

Les chemins par défaut sont lus depuis `config/config.yaml` à la racine du dépôt. Les overrides `NEUROSEG_PROJECT_ROOT`, `NEUROSEG_PATIENTS_DIR`, `NEUROSEG_CNN_MODEL` et `NEUROSEG_UNET_MODEL` sont documentés dans `webapp/backend/.env.example`. Les origines CORS et les limites sont décrites dans [BACKEND.md](./BACKEND.md).

Les deux processus affichent leurs journaux dans leur console. Vérifier l'API avec `GET /api/v1/health` ou ouvrir `/api/v1/docs`. Une disponibilité de checkpoint indique seulement que son fichier existe ; sa compatibilité est vérifiée lors du chargement.

Les tâches et résultats sont en mémoire et ne survivent pas au redémarrage. La capacité conservée est bornée. Les fichiers chargés ne sont pas archivés par le service. Les exports téléchargés restent sous le contrôle de l'utilisateur et du navigateur.

## Build local

```powershell
Set-Location webapp\frontend
npm run build
npm run preview
```

Le build frontend est statique et n'est pas servi automatiquement par FastAPI. Ces commandes ne définissent pas un déploiement de production : l'application est conçue et configurée pour une démonstration locale mono-utilisateur.
