# Page de segmentation (`SegmentationPage.tsx` — `/segmentation`)

- **Rôle** : exécuter l’inférence locale avec **CNN 2D** ou **U-Net 2D** et explorer les coupes axiales.
- **Interactions** :
  - Choix de la source : **Patient du projet** (335 patients `.npz`) ou **Import NIfTI** (4 fichiers T1, T1ce, T2, FLAIR).
  - Sélection du modèle (`CNN 2D` ou `U-Net 2D`).
  - Slider **Coupe axiale** : met à jour l’affichage des 4 modalités, du masque de référence et de la prédiction pour la coupe choisie (conservée après le lancement de la segmentation).
  - Bouton **Lancer la segmentation** : appelle `POST /api/v1/segmentations`, suit la progression via polling (`GET /api/v1/segmentations/{job_id}`), puis affiche la prédiction, la superposition FLAIR et les métriques patient (`Dice`, `IoU`, `Sensitivity`, `Accuracy`).
