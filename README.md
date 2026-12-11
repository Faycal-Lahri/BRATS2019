# BRATS2019

Projet universitaire de segmentation de tumeurs cérébrales à partir des IRM BraTS 2019.

## Organisation

- `data/` : points d'accès documentés aux données brutes et prétraitées.
- `notebooks/` : exploration, prétraitement, séparation des patients, évaluations et expériences.
- `src/` : modules Python organisés par responsabilité (`data`, `models`, `training`, `metrics`, `visualization`).
- `checkpoints/` : modèles classiques déjà entraînés et emplacements réservés à CNN/U-Net.
- `results/` : résultats existants et emplacements pour les expériences et figures.
- `interface/` : point de départ de l'interface.
- `report/` : rapport LaTeX et figures.
- `config/config.yaml` : chemins relatifs centralisés.

## Emplacements des données

Pour éviter de déplacer ou dupliquer plusieurs dizaines de gigaoctets, les données volumineuses restent à leur emplacement existant :

- données brutes : `Data_Brats/MICCAI_BraTS_2019_Data_Training/` et `archive.zip` à la racine ;
- données prétraitées et CSV de séparation : `BRATS2019_Project/processed_data/`.

Les dossiers `data/raw/`, `data/processed/` et `data/splits/` documentent ces emplacements. Les chemins utilisés par les notebooks sont résolus depuis `config/config.yaml` via `src/project_config.py`.

Les notebooks sont lancés depuis ce dépôt ou depuis `notebooks/`. Le chargeur de configuration recherche `config/config.yaml` dans le dossier courant et ses parents.

## Expériences

Les notebooks existants ont été conservés et renommés d'après leur rôle. Les notebooks `04_cnn_experiment.ipynb`, `05_unet_experiment.ipynb` et `06_model_comparison.ipynb` sont des squelettes vides : aucune architecture ni aucun entraînement n'a été ajouté.

Les fichiers Python de `src/` et `interface/app.py` sont des points de départ documentés, sans implémentation de modèle.

## Dépendances

`requirements.txt` est un emplacement initial pour les dépendances. Cette restructuration n'a installé aucune bibliothèque.
