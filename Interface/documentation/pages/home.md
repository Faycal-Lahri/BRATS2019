# Page d’accueil (`HomePage.tsx` — `/`)

- **Rôle** : présentation scientifique complète du projet **BRATS2019**.
- **Sections affichées** :
  1. En-tête et statut de l’API locale (`GET /api/v1/health`).
  2. Problématique & objectif (comparaison **CNN 2D** vs **U-Net 2D**).
  3. Dataset BraTS 2019 (335 patients : 259 HGG, 76 LGG, 4 modalités, régions WT/TC/ET) + figures.
  4. Prétraitement (Z-score, recadrage axial, remappage `4 → 3`, `.npz`) et découpage stratifié (`234 / 50 / 51`).
  5. Architectures **CNN 2D** et **U-Net 2D** (`ModelCard` + schémas).
  6. Entraînement (5 époques, batch 2, lr `1e-4`, temps U-Net `56 589,87 s`, courbes).
  7. Métriques (`Dice`, `IoU`, `Accuracy`, `Sensitivity`, note `HD95` non calculée) et résultats comparatifs sur 51 patients (`MetricComparison`).
  8. Conclusion scientifique et limites.
