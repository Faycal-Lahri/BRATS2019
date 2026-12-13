# BRATS2019

Projet de recherche et de développement autour de la segmentation des gliomes sur IRM multimodales BraTS 2019. Le dépôt conserve séparément les données, les expériences, les résultats, le rapport et l'application de démonstration.

- **Recherche** : prétraitement, notebooks, modèles et résultats sont maintenus dans leurs dossiers de projet existants.
- **Application NeuroSeg** : frontend React, API FastAPI, prototype Streamlit et documentation technique sont regroupés sous [`webapp/`](webapp/).

Pour présenter, installer et lancer l'application, consulter le [README NeuroSeg](webapp/README.md).

> NeuroSeg est un prototype académique et pédagogique. Il ne constitue pas un dispositif médical et ne doit pas être utilisé pour établir un diagnostic ou guider une décision clinique.

Les volumes IRM, masques, checkpoints et fichiers d'environnement locaux ne doivent pas être publiés. La configuration de recherche racine `config/config.yaml` reste à son emplacement car elle est partagée avec les notebooks et scripts.
