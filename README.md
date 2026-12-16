# Segmentation de tumeurs cérébrales sur IRM (BraTS 2019)

Projet académique de segmentation automatique des sous-régions de gliomes cérébraux à partir d'IRM multimodales (**T1**, **T1ce**, **T2**, **FLAIR**) sur le jeu de données **BraTS 2019**, comparant des approches de **Deep Learning** (**CNN 2D** et **U-Net 2D**) et incluant une interface web complète (**FastAPI + React/TypeScript**).

---

## 1. Objectif scientifique

La délimitation manuelle des tumeurs cérébrales sur IRM est longue et sujette à la variabilité inter-observateur. Ce projet vise à :
- automatiser la segmentation multiclasse pixel par pixel des gliomes (`Fond`, `NCR/NET`, `ED`, `ET`) ;
- évaluer les performances sur les trois régions cliniques officielles du challenge BraTS : **WT** (*Whole Tumor*), **TC** (*Tumor Core*) et **ET** (*Enhancing Tumor*) ;
- comparer rigoureusement un **CNN 2D** de référence et une architecture **U-Net 2D** sur les mêmes 51 patients de test ;
- fournir une application web interactive permettant de charger des volumes IRM et de visualiser les segmentations prédites.

---

## 2. Dataset BraTS 2019 & modalités IRM

Le jeu de données utilisé provient du challenge **MICCAI BraTS 2019** et contient **335 patients** annotés :
- **259 HGG** (*High-Grade Glioma*)
- **76 LGG** (*Low-Grade Glioma*)

Chaque patient dispose de **4 modalités IRM** recalées (`240 × 240 × 155` voxels, résolution `1 × 1 × 1 mm³`) et d'un masque de segmentation de référence :
- **T1** : anatomie générale du cerveau ;
- **T1ce** : T1 avec produit de contraste (met en évidence la tumeur active / rehaussée **ET**) ;
- **T2** : tissus riches en eau et œdème ;
- **FLAIR** : suppression du signal du liquide cérébrospinal (met en évidence l'œdème péritumoral **ED**).

![Modalités IRM BraTS 2019](Report/figures/chapitre%201/irm_sequences.png)

![Régions d'évaluation WT, TC, ET](Report/figures/chapitre%201/brats_regions.png)

---

## 3. Pipeline complet

1. **Extraction & vérification** (`00_extract_brats_archive.ipynb`, `01_data_exploration.ipynb`) : contrôle des 335 patients, 0 fichier manquant, dimensions uniformes `(240, 240, 155)`.
2. **Prétraitement** (`02_preprocessing.ipynb`) : normalisation Z-score sur les voxels non nuls par modalité, suppression des coupes axiales vides (46 809 coupes conservées, moyenne 139,73 coupes/patient), remappage des labels `4 -> 3` (`0: Fond`, `1: NCR/NET`, `2: ED`, `3: ET`), sauvegarde compressée `.npz` (`float16`/`uint8`).
3. **Découpage stratifié par patient** (`03_patient_split.ipynb`) : `234` entraînement (69,85 %) / `50` validation (14,93 %) / `51` test (15,22 %), stratifié HGG/LGG, **0 fuite de données** entre ensembles.
4. **Protocole d'évaluation** (`04_evaluation_protocol.ipynb`) : métriques **Dice**, **IoU**, **Sensibilité** et **Accuracy** évaluées par patient sur `WT`, `TC` et `ET`.
5. **Entraînement & comparaison** (`05_cnn_experiment.ipynb`, `06_unet_experiment.ipynb`, `07_model_comparison.ipynb`).

![Déséquilibre des classes](Report/figures/chapitre%201/desequilibre_classes.png)

---

## 4. Architectures étudiées

- **CNN 2D** (`BRATS2019_Project/src/models/cnn.py`) : réseau convolutif 2D de référence prenant en entrée 4 canaux (`240 × 240 × 4`).
- **U-Net 2D** (`BRATS2019_Project/src/models/unet.py`) : architecture encodeur-décodeur avec *skip connections* préservant les détails spatiaux fins pour la délimitation des contours tumoraux.

![Architecture U-Net 2D](Report/figures/chapitre%205/architecture_unet.png)

---

## 5. Résultats réels (51 patients de test)

Les deux modèles ont été évalués sur les **51 mêmes patients de test** (`BRATS2019_Project/results/comparison/cnn_unet_comparison_report.json`) :

| Métrique | CNN 2D | U-Net 2D | Amélioration relative |
| :--- | :---: | :---: | :---: |
| **Dice WT** | 0,6822 | **0,8410** | +23,26 % |
| **Dice TC** | 0,5431 | **0,7034** | +29,53 % |
| **Dice ET** | 0,4548 | **0,6419** | +41,12 % |
| **IoU WT** | 0,5490 | **0,7467** | +36,02 % |
| **IoU TC** | 0,4155 | **0,6050** | +45,60 % |
| **IoU ET** | 0,3456 | **0,5410** | +56,54 % |
| **Sensibilité WT** | 0,5672 | **0,8310** | +46,51 % |
| **Sensibilité TC** | 0,4776 | **0,6981** | +46,19 % |
| **Sensibilité ET** | 0,4128 | **0,7457** | +80,66 % |
| **Accuracy** | 0,9938 | **0,9956** | +0,18 % |

![Comparaison des scores Dice](Report/figures/chapitre%206/comparaison_dice.png)

![Exemple de prédiction U-Net 2D](BRATS2019_Project/results/unet/unet_prediction_BraTS19_TMC_30014_1_slice_106.png)

---

## 6. Organisation du dépôt

```text
BRATS2019/
├── README.md                  # Documentation principale
├── archive.zip                # Archive Kaggle brute (locale uniquement)
├── Data_Brats/                # Données NIfTI extraites (335 patients, locales uniquement)
├── BRATS2019_Project/         # Partie scientifique : notebooks, src/, config/, checkpoints/, processed_data/, results/
├── Interface/                 # Applications web : backend/ (FastAPI), frontend/ (React/TS/Vite), streamlit_legacy/
└── Report/                    # Rapport académique LaTeX (main.tex, references.bib, figures/, chapters/)
```

---

## 7. Technologies utilisées

- **Data & Deep Learning** : Python 3.13, NumPy, Pandas, NiBabel, SciPy, Scikit-learn, TensorFlow/Keras, PyTorch, Matplotlib
- **Backend** : FastAPI, Uvicorn, Pydantic, Pytest
- **Frontend** : React, TypeScript, Vite
- **Rapport** : LaTeX (`report` class, `booktabs`, `amsmath`, `hyperref`)

---

## 8. Installation et exécution

### Backend (FastAPI)
```bash
cd Interface/backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend (React + Vite)
```bash
cd Interface/frontend
npm install
npm run dev
```

### Rapport LaTeX
Compiler `Report/main.tex` (deux passes `pdflatex` + `bibtex` si nécessaire).

---

## 9. Limitations

- **Approche 2D coupe par coupe** : le contexte inter-coupes 3D n'est pas directement modélisé.
- **Déséquilibre des classes** : l'arrière-plan représente la grande majorité des voxels, rendant la région **ET** plus difficile à segmenter.
- **Généralisation** : modèles entraînés uniquement sur BraTS 2019 (données prétraitées et recalées).
- **Usage académique** : l'interface développée est un outil de démonstration et ne constitue pas un dispositif médical.
