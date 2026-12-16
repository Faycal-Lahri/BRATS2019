# NeuroSeg

NeuroSeg est une application de démonstration pour explorer les données IRM BraTS 2019, lancer l'inférence avec les checkpoints CNN 2D et U-Net 2D existants et comparer leurs résultats expérimentaux.

> Cette application est un prototype pédagogique. Elle ne constitue pas un dispositif médical, ne fournit pas de diagnostic et ne doit pas être utilisée pour orienter une décision clinique.

## Prérequis

- Windows 10/11 et Python 3.10 à 3.13 (64 bits).
- Les checkpoints `best_cnn.keras` et `best_unet.keras`.
- Les données prétraitées du projet pour le mode « patient du projet ».
- Un environnement disposant de TensorFlow 2.21.0, NumPy 2.1.3 et des dépendances de `requirements.txt`.

Les versions de TensorFlow et NumPy sont épinglées pour correspondre à l'environnement d'entraînement indiqué pour les modèles. L'inférence utilise exclusivement les poids sauvegardés ; aucun entraînement ni modification des checkpoints n'est effectué.

## Installation

Depuis la racine du dépôt :

```powershell
py -3.12 -m venv webapp\streamlit_legacy\.venv
webapp\streamlit_legacy\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r webapp\streamlit_legacy\requirements.txt
```

Si l'exécution des scripts PowerShell est désactivée, activez l'environnement dans `cmd.exe` avec :

```bat
webapp\streamlit_legacy\.venv\Scripts\activate.bat
```

## Configuration des chemins

Les chemins par défaut sont résolus à partir de la racine du dépôt et du fichier `config/config.yaml`. Ils peuvent être remplacés sans éditer le code :

| Variable | Rôle |
|---|---|
| `NEUROSEG_PROJECT_ROOT` | Racine du dépôt |
| `NEUROSEG_PATIENTS_DIR` | Dossier des patients prétraités |
| `NEUROSEG_CNN_MODEL` | Checkpoint CNN 2D |
| `NEUROSEG_UNET_MODEL` | Checkpoint U-Net 2D |

Par défaut, l'application utilise `BRATS2019_Project/processed_data/patients`, `checkpoints/cnn/best_cnn.keras` et `checkpoints/unet/best_unet.keras`.

## Lancement

Depuis la racine du dépôt, avec l'environnement virtuel activé :

```powershell
Set-Location webapp
$env:PYTHONPATH = (Resolve-Path ..).Path
.\streamlit_legacy\.venv\Scripts\python.exe -m streamlit run .\streamlit_legacy\app.py
```

Streamlit ouvre l'application dans le navigateur. Les checkpoints sont chargés à la demande et mis en cache en mémoire.

## Pages

- **Accueil** : taille des ensembles, état des checkpoints et résumé des résultats expérimentaux.
- **Segmentation** : visualisation des modalités, choix du modèle, inférence par coupes et téléchargement du masque prédit.
- **Comparaison des modèles** : comparaison des dix métriques du CNN et du U-Net depuis les résultats existants.
- **À propos** : contexte BraTS, modalités, régions tumorales, modèles et limites.

L'interface utilise un thème clair cohérent, une typographie système, des transitions
discrètes et une mise en page adaptée aux écrans étroits. Les animations respectent le
réglage système de réduction des mouvements.

## Formats acceptés et prétraitement

### Patient du projet

Les fichiers NPZ internes sont validés avant affichage. Ils doivent contenir `images` de forme `(Z, 240, 240, 4)` et, si disponibles, `masks` de forme `(Z, 240, 240)`. L'ordre des canaux est T1, T1ce, T2, FLAIR et les labels sont 0 à 3. Ces images ont déjà reçu le prétraitement de l'entraînement.

### Importation externe

- **NPZ** : un seul fichier prétraité avec `images` dans la forme exacte `(Z, 240, 240, 4)` ; `masks` est facultatif.
- **NIfTI** : quatre volumes 3D `.nii` ou `.nii.gz`, un par modalité. Ils doivent être co-enregistrés sur la même grille BraTS, de forme `(240, 240, 155)`, avec des affines identiques. La normalisation Z-score est appliquée séparément sur les voxels non nuls, puis les coupes axiales vides sont retirées avec la marge utilisée pendant le prétraitement du projet. Les volumes dont la géométrie diffère sont refusés ; aucun rééchantillonnage ou recalage approximatif n'est effectué.
- **NumPy** : quatre fichiers `.npy` 3D, un par modalité, de forme `(240, 240, 155)`, déjà co-enregistrés et correspondant aux intensités des volumes d'origine. Le même Z-score et le même recadrage axial que le pipeline du projet sont appliqués. NPY ne contenant ni affine ni en-tête, il est impossible de vérifier la géométrie physique.

Une segmentation de référence est facultative. Pour NIfTI, elle peut être fournie en `.nii`/`.nii.gz` sur la même grille ; pour NumPy, en `.npy`. Les labels originaux BraTS 0, 1, 2 et 4 sont remappés vers 0, 1, 2 et 3. Les références déjà remappées 0 à 3 sont aussi acceptées.

Une extension valide ne suffit pas : dimensions, valeurs finies, alignement, canaux et labels sont contrôlés. Les entrées non compatibles sont refusées plutôt que transformées par approximation.

## Export

Pour une entrée NIfTI, le masque prédit est reconstruit dans la grille d'origine et exporté en NIfTI avec l'affine et l'en-tête de T1. Pour les NPZ/NPY, l'export est un NPZ contenant le masque et les informations de recadrage disponibles. L'application ne crée pas de fichier NIfTI avec une géométrie inventée.

## Captures d'écran pour le rapport

Les anciennes captures du rapport, prises depuis l'application Streamlit exécutée, ont été déplacées dans `../documentation/screenshots/` :

1. `dashboard.png` — accueil et synthèse ;
2. `segmentation.png` — espace d'inférence en thème clair ;
3. `comparison.png` — comparaison des métriques ;
4. `about_project.png` — repères scientifiques et limites.

Le fichier `segmentation.png` de cette série contient une coupe MRI patient et reste ignoré par Git afin de ne pas la publier. Les captures publiables de la nouvelle interface Web, dont un résultat d'inférence sur données synthétiques, sont répertoriées dans le [README de NeuroSeg](../README.md).

## Limites et problèmes fréquents

- Les volumes externes doivent déjà être enregistrés dans le même espace BraTS ; le recalage n'est pas réalisé par NeuroSeg.
- NPY ne conserve pas l'affine ni les métadonnées NIfTI.
- Le temps d'inférence dépend du processeur ; les coupes sont traitées par petits lots pour limiter la mémoire.
- Les performances affichées proviennent des résultats expérimentaux existants et ne prédisent pas la performance sur un patient importé.
- Si TensorFlow ne peut pas charger un checkpoint, vérifiez l'environnement Python, TensorFlow/Keras, le chemin du modèle et l'intégrité du fichier.
- Si un fichier est refusé, vérifiez son nombre de dimensions, son ordre d'axes, son alignement, ses valeurs non finies et le canal correspondant.

## Validation

Les tests unitaires locaux peuvent être exécutés depuis la racine :

```powershell
Set-Location webapp\streamlit_legacy
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Le chargement des checkpoints et l'inférence de bout en bout nécessitent les dépendances installées ainsi que les données prétraitées.
