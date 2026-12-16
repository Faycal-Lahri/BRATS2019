# BRATS2019 – Brain Tumor Segmentation Using 2D Deep Learning Models

**NeuroSeg** is an academic research and engineering project for automated multi-class brain tumor segmentation on multimodal MRI (**T1**, **T1ce**, **T2**, **FLAIR**) using the **MICCAI BraTS 2019** dataset, comparing a baseline **2D CNN** against a **2D U-Net** and providing a full-stack web application (**FastAPI + React/TypeScript**).

---

## 1. Overview

Manual delineation of brain gliomas on MRI is time-consuming and subject to inter-observer variability. This project:
- Implements a reproducible preprocessing, patient-level splitting, training, and evaluation pipeline on **BraTS 2019**.
- Compares **2D CNN** (without skip connections) and **2D U-Net** (encoder-decoder with skip connections) on the exact same **51 test patients**.
- Delivers **NeuroSeg**, an interactive web interface to inspect cohort metrics and run local inference on preprocessed `.npz` patients or uploaded NIfTI volumes.

---

## 2. Main Features

- **MRI Preprocessing**: Z-score normalization on non-zero voxels, axial cropping of empty slices, label remapping (`4 → 3`), and compressed `.npz` export.
- **2D CNN & 2D U-Net Segmentation**: Multi-class pixel-wise prediction (`Background`, `NCR/NET`, `ED`, `ET`).
- **Patient-Level Evaluation**: `Dice`, `IoU`, `Sensitivity`, and `Accuracy` across **WT** (*Whole Tumor*), **TC** (*Tumor Core*), and **ET** (*Enhancing Tumor*).
- **NIfTI Input Support**: Upload 4-modality NIfTI files (`T1`, `T1ce`, `T2`, `FLAIR`) or select any of the 335 cohort patients.
- **Interactive Web Interface**: Slice-by-slice axial navigation, ground-truth vs. prediction comparison, and FLAIR overlay visualization.

---

## 3. Project Architecture

```text
BRATS2019/
├── README.md
├── requirements.txt
├── .gitignore
├── archive.zip                          # Raw Kaggle archive (local only)
├── Data_Brats/                          # Extracted BraTS 2019 NIfTI volumes (local only)
├── BRATS2019_Project/                   # Scientific pipeline & experiments
│   ├── notebooks/                       # 00_extract_brats_archive.ipynb .. 07_model_comparison.ipynb
│   ├── src/                             # Modular Python code (data, metrics, models, training, visualization)
│   ├── config/config.yaml               # Centralized path configuration
│   ├── checkpoints/                     # Trained models (best_cnn.keras, best_unet.keras, classical ML)
│   ├── processed_data/                  # 335 preprocessed .npz patients & patient-level splits
│   ├── results/                         # Training logs, CSV/JSON metrics, comparison reports & plots
│   └── documentation/
├── Interface/                           # NeuroSeg Web Application
│   ├── backend/                         # FastAPI REST API + inference/rendering services + tests
│   ├── frontend/                        # React 19 + TypeScript + Vite web interface
│   └── documentation/                   # Technical docs & real screenshots
└── Report/                              # Academic LaTeX report (main.tex, references.bib, figures/)
```

---

## 4. Dataset

- **Source**: MICCAI BraTS 2019 Training Set (**335 patients**: **259 HGG** + **76 LGG**).
- **Modalities**: `T1`, `T1ce`, `T2`, `FLAIR` (`240 × 240 × 155` voxels, `1 × 1 × 1 mm³`).
- **Labels**: `0` (Background), `1` (NCR/NET), `2` (ED), `4 → 3` (ET).
- **Patient-Level Stratified Split** (`seed=42`, **0 data leakage**):
  - **Train**: 234 patients (32,669 slices)
  - **Validation**: 50 patients (6,988 slices)
  - **Test**: 51 patients (7,152 slices)

*Note: Raw BraTS 2019 medical data (`archive.zip`, `Data_Brats/`) are not distributed in this repository. Download them from the official BraTS / Kaggle source.*

---

## 5. Models

Both models are pre-trained and loaded from `BRATS2019_Project/checkpoints/` for inference:
- **CNN 2D** (`best_cnn.keras`, 0.55 MB): 2D convolutional encoder-decoder baseline without skip connections.
- **U-Net 2D** (`best_unet.keras`, 22.52 MB): 2D encoder-decoder with skip connections preserving fine spatial boundaries.

---

## 6. Results (51 Common Test Patients)

Values from `BRATS2019_Project/results/comparison/cnn_unet_comparison_report.json`:

| Metric | Region | CNN 2D | U-Net 2D | Relative Improvement |
| :--- | :--- | :---: | :---: | :---: |
| **Dice** | WT | 0.6822 | **0.8410** | +23.26% |
| **Dice** | TC | 0.5431 | **0.7034** | +29.53% |
| **Dice** | ET | 0.4548 | **0.6419** | +41.12% |
| **IoU** | WT | 0.5490 | **0.7467** | +36.02% |
| **IoU** | TC | 0.4155 | **0.6050** | +45.60% |
| **IoU** | ET | 0.3456 | **0.5410** | +56.54% |
| **Sensitivity** | WT | 0.5672 | **0.8310** | +46.51% |
| **Sensitivity** | TC | 0.4776 | **0.6981** | +46.19% |
| **Sensitivity** | ET | 0.4128 | **0.7457** | +80.66% |
| **Accuracy** | Global | 0.9938 | **0.9956** | +0.18% |

---

## 7. Visual Results

![MRI Modalities](report/figures/chapitre%201/irm_sequences.png)
*Four BraTS 2019 MRI modalities (T1, T1ce, T2, FLAIR) for a single patient.*

![U-Net 2D Architecture](report/figures/chapitre%205/architecture_unet.png)
*2D U-Net architecture with skip connections.*

![Dice Comparison](report/figures/chapitre%206/comparaison_dice.png)
*Dice score comparison between 2D CNN and 2D U-Net across WT, TC, and ET.*

![NeuroSeg Home](Interface/documentation/screenshots/accueil_neuroseg.png)
*NeuroSeg web interface – Scientific overview.*

![NeuroSeg Segmentation](Interface/documentation/screenshots/segmentation_resultat.png)
*NeuroSeg web interface – Interactive segmentation result.*

---

## 8. Technology Stack

- **ML / Data**: Python 3.12/3.13, TensorFlow/Keras, NumPy, NiBabel, SciPy, Pandas, Scikit-learn, Matplotlib
- **Backend**: FastAPI, Uvicorn, Pydantic, Pillow
- **Frontend**: React 19, TypeScript, Vite, Lucide Icons
- **Report**: LaTeX (`report` class)

---

## 9. Installation and Setup

### Backend (FastAPI)
```bash
git clone https://github.com/Faycal-Lahri/BRATS2019.git
cd BRATS2019/Interface/backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend (React + Vite)
```bash
cd BRATS2019/Interface/frontend
npm install
npm run dev
```

---

## 10. Usage

1. Start the FastAPI backend (`http://127.0.0.1:8000`) and Vite frontend (`http://127.0.0.1:5173`).
2. Open `http://127.0.0.1:5173/segmentation`.
3. Select a preprocessed cohort patient or upload 4 NIfTI modalities (`T1`, `T1ce`, `T2`, `FLAIR`).
4. Choose **CNN 2D** or **U-Net 2D** and click **Lancer la segmentation**.
5. Navigate axial slices and inspect the predicted mask, FLAIR overlay, and patient metrics.

---

## 11. Limitations & Future Improvements

- **Limitations**: 2D slice-by-slice approach (no 3D inter-slice context), class imbalance (especially ET), CPU-only local execution in the tested environment, and no clinical validation.
- **Future Improvements**: 3D U-Net volumetric segmentation, GPU acceleration, NIfTI mask export from the React UI, and HD95 boundary evaluation.

---

## 12. Scientific Report & Disclaimer

- **Report**: The complete LaTeX report and figures are located in `Report/main.tex` and `Report/figures/`.
- **Disclaimer**: **NeuroSeg** is an academic and experimental research project and is **not** a certified medical device for clinical diagnosis.

---

## 13. References

- Menze et al. (2015), *The Multimodal Brain Tumor Image Segmentation Benchmark (BRATS)*, IEEE TMI.
- Bakas et al. (2017, 2018), *BraTS Challenge & TCGA Glioma Collections*.
- Ronneberger et al. (2015), *U-Net: Convolutional Networks for Biomedical Image Segmentation*, MICCAI.
