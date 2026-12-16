# Architecture de l'application Web NeuroSeg

## 1. Objectif et principes

`webapp/` regroupe le frontend React/TypeScript, l'API FastAPI, l'application Streamlit historique, les configurations propres aux interfaces et leur documentation. Les deux interfaces utilisent le même cœur métier et les mêmes checkpoints locaux.

Principes retenus :

- le navigateur ne lit jamais le système de fichiers du projet et ne charge jamais de checkpoint ;
- l'API est le seul point d'accès aux données locales et aux modèles ;
- les modèles sont chargés en lecture seule, sans code d'entraînement dans le service ;
- les patients prétraités constituent le parcours nominal ; un import externe n'est annoncé comme actif qu'après validation de sa géométrie ;
- une inférence longue est une tâche suivie par identifiant, pas une requête bloquante ;
- les résultats sont calculés depuis les fichiers existants, sans inventer ni recalculer les résultats de l'étude ;
- le service est local par défaut, sans compte utilisateur, base de données ni dépendance à un service externe.

## 2. Vue d'ensemble

```text
Navigateur
  React + TypeScript + Vite
  Accueil | Segmentation
          | JSON / multipart + polling
          v
  FastAPI /api/v1
  routes -> services (catalogue, tâches, visualisation, export)
          |
          +--> webapp.streamlit_legacy.core.preprocessing
          +--> webapp.streamlit_legacy.core.model_loader / inference
          +--> webapp.streamlit_legacy.core.metrics / postprocessing / results
          |
          +--> NPZ et CSV locaux en lecture seule
          +--> checkpoints Keras locaux en lecture seule
```

Le navigateur reste indépendant des chemins Windows, des formats de checkpoints et des bibliothèques d'imagerie. L'API transforme ces détails en contrats JSON et en téléchargements explicitement typés.

## 3. Organisation des composants

```text
webapp/
  frontend/
    src/
      api/                  client HTTP
      components/           navigation et comparaison de métriques
      pages/                accueil et segmentation
      types/index.ts        types de l'API
      styles/styles.css     design responsive clair/sombre
      App.tsx
      main.tsx
    index.html
    package.json
    vite.config.ts
  backend/
    app/
      main.py                 création FastAPI, CORS local et erreurs communes
      api/v1/routes/          santé, catalogue, résultats, segmentations
      services/               catalogue, tâches, rendus PNG
      schemas.py              contrats Pydantic
      settings.py             configuration runtime
      middleware.py           limite de corps HTTP
    tests/
    requirements.txt
    .env.example
  streamlit_legacy/
    app.py
    core/                     prétraitement, inférence, métriques, export
    pages/                    tableau de bord, segmentation, comparaison, aide
    components/
    styles/
    assets/
    tests/
    requirements.txt
  config/                     notes de configuration Web
  documentation/
    screenshots/
  .streamlit/config.toml
  README.md
  .gitignore
```

## 4. Dépendances et sens des imports

### Backend

Les routes dépendent des schémas et services. Les services réutilisent `webapp.streamlit_legacy.core` pour le prétraitement, l'inférence, les métriques et l'export, au lieu de créer une seconde implémentation. Le cœur partagé ne dépend pas de FastAPI, d'un navigateur ou d'un chemin fourni par la requête.

L'API est lancée depuis la racine avec le nom de module `webapp.backend.app.main`. Streamlit conserve ses imports historiques `core`, `pages` et `components` en lançant `streamlit_legacy/app.py` depuis `webapp/`, ce qui charge également `.streamlit/config.toml`.

`webapp.streamlit_legacy.core.model_loader` charge TensorFlow à la demande ; l'API ne doit initialiser les deux modèles qu'au premier usage valide et les réutilise ensuite. Le chargement contrôle les formes `(None, 240, 240, 4)` en entrée et `(None, 240, 240, 4)` en sortie. Un échec de chargement reste une erreur explicite et ne rend pas le modèle « disponible ».

### Frontend

Le frontend ne connaît ni les chemins du dépôt, ni TensorFlow, ni les fichiers CSV internes. Le client HTTP et les types TypeScript sont la seule frontière avec `/api/v1`. Les composants ne reconstituent pas eux-mêmes les métriques et ne déclarent pas qu'une tâche a réussi avant l'état `succeeded` reçu de l'API.

### Configuration

La configuration de recherche `config/config.yaml` reste à la racine du dépôt et demeure la source des chemins par défaut vers les données, checkpoints et résultats. `webapp/backend/.env.example` documente les overrides propres au service. Les identifiants de modèles exposés au navigateur sont des clés fermées (`cnn_2d`, `unet_2d`) résolues par le serveur vers des chemins configurés ; l'API ne reçoit jamais un chemin arbitraire.

## 5. Contrats HTTP

Toutes les routes métier sont sous `/api/v1`. Les contrats exacts et exemples figurent dans [03_API_DOCUMENTATION.md](./03_API_DOCUMENTATION.md).

| Route | Usage |
|---|---|
| `GET /health` | état du service et configuration non sensible |
| `GET /models` | modèles connus, disponibilité et forme attendue |
| `GET /patients` | patients prétraités réellement disponibles |
| `GET /patients/{patient_id}` | métadonnées validées d'un patient |
| `GET /patients/{patient_id}/slices/{index}/preview.png` | planche des quatre modalités |
| `GET /patients/{patient_id}/slices/{index}/reference.png` | masque de référence, si disponible |
| `GET /results/comparison` | métriques expérimentales globales existantes |
| `POST /segmentations` | crée une tâche pour un patient interne ou des modalités NIfTI validées |
| `GET /segmentations/{job_id}` | état, progression, résultat et erreur structurée |
| `GET /segmentations/{job_id}/slices/{index}/modalities.png` | planche des modalités |
| `GET /segmentations/{job_id}/slices/{index}/reference.png` | masque de référence, si présent |
| `GET /segmentations/{job_id}/slices/{index}/preview.png` | FLAIR, prédiction et superposition |
| `GET /segmentations/{job_id}/download` | masque complet restauré, avec son format de sortie |

Une création de tâche ne retourne un identifiant que si la source, le modèle et la capacité de traitement sont valides. Une erreur de validation retourne un statut HTTP 4xx avec un message actionnable ; une panne interne est journalisée et retourne une erreur 5xx générique sans chemin local.

## 6. Cycle d'une inférence

```text
requête validée -> queued -> running (progress 0..1) -> succeeded | failed
```

Un gestionnaire en mémoire et un exécuteur sériel empêchent les appels TensorFlow concurrents de saturer la RAM. La capacité de la file est bornée ; une file pleine est signalée au client (HTTP 429), au lieu d'accumuler des travaux sans limite. Le callback de `predict_volume` met à jour la progression par lots.

Les identifiants de tâche et résultats sont valides pour la durée de vie du processus seulement. Le service local n'est pas un ordonnanceur distribué : un redémarrage perd l'état des tâches et une configuration multi-worker n'est pas prise en charge. Ces limites sont visibles dans l'interface et la documentation.

## 7. Données, géométrie et export

### Patients internes

Le catalogue n'expose que les fichiers `.npz` disponibles dans le dossier configuré. Un identifiant reçu doit appartenir à ce catalogue avant qu'un chemin soit construit. `load_internal_patient` continue de vérifier les clés, les formes, les types, les labels, la finitude des valeurs et les métadonnées de coupe.

### Entrée NIfTI externe

L'import NIfTI est actif et exige les quatre modalités `.nii` ou `.nii.gz`. Les fichiers sont reçus en mémoire, avec limites strictes de taille ; leurs noms ne sont jamais utilisés comme chemins arbitraires. La validation garantit :

- volume 3D de forme `(240, 240, 155)` ;
- codes d'axes `LPS` et espacement `(1, 1, 1)` mm observés dans les volumes T1 de l'entraînement ;
- affines identiques entre modalités et, le cas échéant, entre le masque et T1 ;
- valeurs finies, variance non nulle pour chaque modalité et labels de référence admis.

Aucun rééchantillonnage, recalage, orientation automatique ou approximation n'est appliqué. Un volume incompatible est refusé avec une explication. Les tests backend incluent un NIfTI synthétique ; la compatibilité des données réelles reste conditionnée au respect de cette grille stricte.

### Résultat

Les logits sont convertis en labels par `argmax`. Les métriques patient ne sont calculées que si une référence valide existe ; les sensibilités non définies sont représentées comme nulles/indisponibles, jamais comme zéro. La prédiction est replacée dans le volume d'origine avec les bornes du crop. Un export NIfTI conserve l'affine et l'en-tête d'origine ; les patients internes ont un export NPZ, sans inventer d'affine.

## 8. Configuration d'exécution et sécurité locale

- Vite écoute sur `127.0.0.1:5173` et le backend sur `127.0.0.1:8000` en développement.
- CORS n'autorise que l'origine Vite locale configurée. L'API ne doit pas utiliser `*` avec une origine de navigateur plus large.
- Le backend n'accepte pas de chemin de fichier, nom de modèle libre, commande shell ou destination de téléchargement venant du client.
- Le nombre de fichiers, la taille cumulée du multipart et chaque taille individuelle sont limités avant décodage NIfTI. Les exceptions de parseur sont transformées en erreurs de validation contrôlées.
- Les fichiers uploadés, tableaux de travail, prévisualisations et sorties de tâches sont supprimés à leur expiration et lors d'un échec.
- La console ne consigne ni contenu d'image, ni masque, ni données binaires. Les erreurs destinées au client ne révèlent pas les chemins locaux ou les traces internes.
- `.env`, environnements virtuels, `node_modules`, `dist`, cache et résultats d'upload sont exclus de Git.

La configuration détaillée et les commandes de démarrage sont dans [07_INSTALLATION_ET_UTILISATION.md](./07_INSTALLATION_ET_UTILISATION.md).

## 9. Évolutivité et limites assumées

L'architecture est adaptée à une démonstration locale mono-utilisateur. Aucun besoin ne justifie à ce stade une base de données, Redis, Celery, un stockage objet ou un déploiement cloud. Si plusieurs utilisateurs ou une disponibilité persistante deviennent nécessaires, l'état en mémoire et l'écoute locale devront être remplacés par une file persistante, une isolation des sessions, une authentification, un stockage à durée contrôlée et une analyse de menace dédiée.

Cette architecture n'est pas un dispositif médical. Les scores disponibles proviennent de l'évaluation expérimentale BraTS 2019 ; ils ne démontrent ni généralisation externe ni sécurité clinique.
