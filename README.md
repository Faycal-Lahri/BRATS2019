# BRATS2019 — Segmentation de tumeurs cérébrales par Deep Learning

Projet universitaire consacré à la segmentation de tumeurs cérébrales à partir des IRM multimodales du dataset BraTS 2019. L'objectif expérimental est de comparer un CNN 2D simple à U-Net 2D.

## Aperçu

Les volumes BraTS fournissent quatre modalités IRM — T1, T1ce, T2 et FLAIR — ainsi qu'un masque de référence. Le prétraitement produit des coupes 2D de taille `240 × 240`, avec quatre canaux d'entrée et des labels remappés de `0, 1, 2, 4` vers `0, 1, 2, 3`.

Les séparations train, validation et test sont effectuées au niveau des patients afin d'éviter qu'un même patient se retrouve dans plusieurs ensembles.

## Illustrations

### Modalités et segmentation

<p align="center">
  <img src="report/figures/chapitre%201/irm_sequences.png" alt="Modalités IRM T1, T1ce, T2 et FLAIR" width="49%">
  <img src="report/figures/chapitre%201/segmentation.png" alt="Image FLAIR et masque de segmentation de référence" width="49%">
</p>

La figure de segmentation illustre les labels BraTS d'origine, où la tumeur rehaussée porte le label `4`. Dans les fichiers prétraités, ce label est remappé vers `3`.

### Prétraitement et architectures

<p align="center">
  <img src="report/figures/chapitre%203/pipeline_pretraitement.png" alt="Étapes de prétraitement des volumes BraTS" width="100%">
</p>

<p align="center">
  <img src="report/figures/chapitre%202/unet_2d_brats.png" alt="Schéma de référence d'une architecture U-Net 2D" width="100%">
</p>

Le schéma U-Net est une illustration théorique de l'architecture étudiée ; l'expérience correspondante reste à compléter dans le notebook dédié.

## Organisation du dépôt

- `notebooks/` : extraction, exploration, prétraitement, séparation des patients, protocole d'évaluation et expériences.
- `src/` : modules de données, modèles, entraînement, métriques et visualisation.
- `config/config.yaml` : chemins du projet centralisés.
- `data/` : fichiers README décrivant les emplacements des données locales.
- `checkpoints/` : checkpoints des modèles et dossiers réservés aux expériences.
- `results/` : figures, journaux et résultats d'évaluation.
- `report/` : rapport LaTeX et illustrations utilisées dans le rapport et ce README.
- `interface/` : point de départ de l'interface de démonstration.

## Données

Les volumes BraTS sont volumineux et restent stockés localement, sans être copiés dans ce dépôt :

- données brutes : `Data_Brats/MICCAI_BraTS_2019_Data_Training/` et `archive.zip` à la racine ;
- données prétraitées et CSV de séparation : `BRATS2019_Project/processed_data/`.

Ces emplacements sont exclus du suivi Git. Les dossiers `data/raw/`, `data/processed/` et `data/splits/` documentent l'organisation locale. Les notebooks résolvent les chemins depuis `config/config.yaml` via `src/project_config.py`.

## État des expériences

- `04_cnn_experiment.ipynb` : pipeline d'entraînement et d'évaluation du CNN 2D, avec augmentation limitée à l'entraînement. Les résultats doivent être confirmés après exécution.
- `05_unet_experiment.ipynb` : expérience U-Net 2D à implémenter.
- `06_model_comparison.ipynb` : comparaison des modèles à compléter après les expériences.
- `04_evaluation_protocol.ipynb` : protocole et fonctions d'évaluation.
- `05_classical_ml_experiment.ipynb` : notebook historique conservé dans le dépôt ; le périmètre actuel du projet est centré sur le Deep Learning.

Le CNN est configuré pour une exécution prudente sur CPU (`batch size = 2`, cinq époques). L'entraînement peut néanmoins demander plusieurs heures selon la machine ; il est préférable de vérifier la mémoire disponible avant de le lancer.

## Environnement

`requirements.txt` est encore un fichier placeholder et doit être complété selon l'environnement choisi. Les données BraTS ne sont pas téléchargées automatiquement.

Lance Jupyter depuis la racine du dépôt ou depuis `notebooks/` ; le chargeur recherche `config/config.yaml` dans le dossier courant et ses parents.
