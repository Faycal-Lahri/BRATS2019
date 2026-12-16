import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BrainCircuit,
  Clock,
  Database,
  Layers3,
  ShieldAlert,
  UsersRound,
} from "lucide-react";
import { Link } from "react-router-dom";

import {
  getComparison,
  getHealth,
  getModels,
  getPatients,
} from "../api/client";
import MetricComparison from "../components/MetricComparison";
import type {
  ComparisonData,
  HealthData,
  ModelInfo,
  PatientListEntry,
} from "../types";

function ErrorState({ message, retry }: { message: string; retry: () => void }) {
  return (
    <div className="notice error-notice" role="alert">
      <div>
        <strong>Impossible de charger les données du projet</strong>
        <p>{message}</p>
      </div>
      <button className="button button-secondary" onClick={retry}>
        Réessayer
      </button>
    </div>
  );
}

function ModelCard({ model }: { model: ModelInfo }) {
  const isUnet = model.id === "unet_2d";
  return (
    <article className={`model-card ${isUnet ? "model-unet" : "model-cnn"}`}>
      <div className="model-card-top">
        <span className="model-icon">
          {isUnet ? <Layers3 size={21} /> : <BrainCircuit size={21} />}
        </span>
        <span className={`availability ${model.available ? "available" : "unavailable"}`}>
          <i />
          {model.available ? "Checkpoint présent" : "Checkpoint absent"}
        </span>
      </div>
      <h3>{model.name}</h3>
      <p>
        {isUnet
          ? "Encodeur-décodeur 2D avec connexions de saut (skip connections) préservant les détails spatiaux fins pour la délimitation des contours tumoraux."
          : "Réseau convolutionnel 2D de référence (2 blocs Conv2D + MaxPool + 2 Conv2DTranspose) sans connexions de saut, appliqué coupe par coupe."}
      </p>
      <div className="model-specs">
        <span>
          <strong>{model.parameters.toLocaleString("fr-FR")}</strong> paramètres
        </span>
        <span>
          <strong>4</strong> modalités
        </span>
        <span>
          <strong>4</strong> classes
        </span>
        <span>
          <strong>240 × 240</strong> px
        </span>
      </div>
    </article>
  );
}

export default function HomePage() {
  const [health, setHealth] = useState<HealthData | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [patients, setPatients] = useState<PatientListEntry[]>([]);
  const [comparison, setComparison] = useState<ComparisonData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [healthData, modelData, patientData, comparisonData] = await Promise.all([
        getHealth(),
        getModels(),
        getPatients(),
        getComparison(),
      ]);
      setHealth(healthData);
      setModels(modelData.models);
      setPatients(patientData.patients);
      setComparison(comparisonData);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Erreur inattendue du backend.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  const splitCounts = {
    train: patients.filter((p) => p.split === "train").length || 234,
    validation: patients.filter((p) => p.split === "validation").length || 50,
    test: patients.filter((p) => p.split === "test").length || 51,
  };
  const totalPatients = patients.length || 335;

  if (loading) {
    return (
      <div className="page-loading" aria-live="polite">
        <span className="spinner" />
        <span>Chargement des données scientifiques du projet…</span>
      </div>
    );
  }

  return (
    <div className="page page-home">
      {/* 1. Présentation générale */}
      <header className="page-header">
        <div>
          <div className="breadcrumb">
            <span>BRATS2019</span>
            <i /> Présentation scientifique
          </div>
          <h1>BRATS2019 — Segmentation de tumeurs cérébrales par Deep Learning</h1>
          <p>
            Étude comparative entre <strong>CNN 2D</strong> et <strong>U-Net 2D</strong> sur IRM
            multimodales (T1, T1ce, T2, FLAIR). Projet expérimental et pédagogique — ne constitue
            pas un dispositif médical destiné au diagnostic clinique.
          </p>
        </div>
        <div className="header-status">
          <span className={`status-dot ${health?.status === "ok" ? "online" : "offline"}`} />
          {health?.status === "ok" ? "API locale active" : "API indisponible"}
        </div>
      </header>

      {error && <ErrorState message={error} retry={() => void load()} />}

      <section className="hero-banner">
        <div className="hero-copy">
          <span className="eyebrow">Problématique &amp; Objectif</span>
          <h2>Automatiser la délimitation des sous-régions de gliomes sur IRM 2D</h2>
          <p>
            La segmentation manuelle des tumeurs cérébrales est longue et sujette à la variabilité
            inter-observateur. Ce projet évalue l’apport des connexions de saut de{" "}
            <strong>U-Net 2D</strong> face à un <strong>CNN 2D</strong> de référence sur les{" "}
            <strong>{totalPatients} patients</strong> de BraTS 2019, avec un protocole strict sans
            fuite de données.
          </p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/segmentation">
              Ouvrir l’espace de segmentation <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </section>

      {/* 2. Dataset BraTS 2019 */}
      <section className="panel" aria-labelledby="dataset-title">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">01 · Cohorte &amp; Modalités</span>
            <h2 id="dataset-title">Dataset BraTS 2019 ({totalPatients} patients)</h2>
          </div>
          <span className="pill">
            <Database size={14} /> 259 HGG · 76 LGG
          </span>
        </div>
        <p>
          Chaque patient dispose de 4 volumes IRM recalés (<code>240 × 240 × 155</code> voxels,{" "}
          <code>1 × 1 × 1 mm³</code>) et d’un masque de référence à 4 classes après remappage{" "}
          (<code>0</code> Fond, <code>1</code> NCR/NET, <code>2</code> ED, <code>4 → 3</code> ET),
          évalués selon les régions officielles <strong>WT</strong> (1+2+3), <strong>TC</strong>{" "}
          (1+3) et <strong>ET</strong> (3).
        </p>
        <div className="two-col-grid">
          <figure className="figure-card">
            <img src="/figures/irm_sequences.png" alt="Quatre modalités IRM BraTS 2019" />
            <figcaption>Modalités complémentaires : T1, T1ce, T2 et FLAIR.</figcaption>
          </figure>
          <figure className="figure-card">
            <img src="/figures/brats_regions.png" alt="Régions tumorales WT, TC et ET" />
            <figcaption>Régions d’évaluation : Whole Tumor (WT), Tumor Core (TC), Enhancing Tumor (ET).</figcaption>
          </figure>
        </div>
      </section>

      {/* 3. Prétraitement & 4. Répartition Train / Val / Test */}
      <section className="panel" aria-labelledby="split-title">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">02 · Pipeline &amp; Séparation</span>
            <h2 id="split-title">Prétraitement et découpage par patient (0 fuite de données)</h2>
          </div>
          <span className="pill">
            <UsersRound size={14} /> 46 809 coupes 2D
          </span>
        </div>
        <p>
          Les volumes sont normalisés par <strong>Z-score</strong> sur les voxels non nuls, recadrés
          sur l’axe axial (suppression des coupes vides, moyenne 139,73 coupes/patient), remappés
          (<code>4 → 3</code>) et sauvegardés en <code>.npz</code>. La séparation est effectuée{" "}
          <strong>au niveau des patients</strong> (stratifiée HGG/LGG, graine 42,{" "}
          <strong>0 chevauchement</strong>) :
        </p>
        <div className="metrics-grid">
          <div className="metric-card">
            <span className="metric-label">Entraînement (Train)</span>
            <strong className="metric-value">{splitCounts.train} patients</strong>
            <span className="metric-sub">32 669 coupes · Apprentissage</span>
          </div>
          <div className="metric-card">
            <span className="metric-label">Validation</span>
            <strong className="metric-value">{splitCounts.validation} patients</strong>
            <span className="metric-sub">6 988 coupes · Sélection checkpoint</span>
          </div>
          <div className="metric-card">
            <span className="metric-label">Test final</span>
            <strong className="metric-value">{splitCounts.test} patients</strong>
            <span className="metric-sub">7 152 coupes · Évaluation finale</span>
          </div>
        </div>
        <figure className="figure-card" style={{ marginTop: "14px" }}>
          <img src="/figures/repartition_patients.png" alt="Répartition Train, Validation et Test" />
          <figcaption>Répartition stratifiée HGG/LGG sur les 335 patients.</figcaption>
        </figure>
      </section>

      {/* 5. Architectures Deep Learning */}
      <section className="panel" aria-labelledby="arch-title">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">03 · Architectures</span>
            <h2 id="arch-title">CNN 2D vs U-Net 2D</h2>
          </div>
        </div>
        <div className="models-grid">
          {models.map((model) => (
            <ModelCard key={model.id} model={model} />
          ))}
        </div>
        <div className="two-col-grid" style={{ marginTop: "14px" }}>
          <figure className="figure-card">
            <img src="/figures/architecture_cnn.png" alt="Architecture CNN 2D" />
            <figcaption>Architecture CNN 2D de référence (sans skip connections).</figcaption>
          </figure>
          <figure className="figure-card">
            <img src="/figures/architecture_unet.png" alt="Architecture U-Net 2D" />
            <figcaption>Architecture U-Net 2D (encodeur-décodeur avec skip connections).</figcaption>
          </figure>
        </div>
      </section>

      {/* 6. Entraînement des modèles */}
      <section className="panel" aria-labelledby="train-title">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">04 · Entraînement</span>
            <h2 id="train-title">Configuration et courbes d’apprentissage</h2>
          </div>
          <span className="pill">
            <Clock size={14} /> 5 époques · Batch 2 · lr 1e-4
          </span>
        </div>
        <div className="table-scroll">
          <table className="metrics-table">
            <thead>
              <tr>
                <th>Modèle</th>
                <th>Époques</th>
                <th>Optimiseur / Perte</th>
                <th>Meilleure val_loss</th>
                <th>Temps total enregistré</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">CNN 2D</th>
                <td>5</td>
                <td>lr = 0,0001 · CE + Dice</td>
                <td>0,4420 (époque 5)</td>
                <td>Non enregistré dans les logs</td>
              </tr>
              <tr>
                <th scope="row">U-Net 2D</th>
                <td>5</td>
                <td>Adam · lr = 0,0001 · Dice weight 1,0</td>
                <td>0,8216 (époque 3)</td>
                <td>56 589,87 s (~15 h 43 min sur CPU)</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="two-col-grid" style={{ marginTop: "14px" }}>
          <figure className="figure-card">
            <img src="/figures/courbes_entrainement_cnn.png" alt="Courbes entraînement CNN 2D" />
            <figcaption>Courbes d’entraînement et validation — CNN 2D.</figcaption>
          </figure>
          <figure className="figure-card">
            <img src="/figures/courbes_entrainement_unet.png" alt="Courbes entraînement U-Net 2D" />
            <figcaption>Courbes d’entraînement et validation — U-Net 2D.</figcaption>
          </figure>
        </div>
      </section>

      {/* 7. Métriques & 8. Résultats comparatifs */}
      <section className="panel" aria-labelledby="results-title">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">05 · Évaluation sur 51 patients de test</span>
            <h2 id="results-title">Métriques et comparaison CNN 2D vs U-Net 2D</h2>
          </div>
          <span className="pill">
            <Activity size={14} /> Dice · IoU · Sensibilité · Accuracy
          </span>
        </div>
        <p>
          <strong>Dice</strong> (<code>2|A∩B| / (|A|+|B|)</code>) et <strong>IoU</strong> (
          <code>|A∩B| / |A∪B|</code>) mesurent le chevauchement réel. L’<strong>Accuracy</strong>{" "}
          (&gt; 99 %) reste trompeuse seule car le fond domine. La distance{" "}
          <strong>HD95</strong> est une métrique complémentaire de frontière non calculée dans ces
          expériences (<code>hd95_computed: false</code>).
        </p>

        {comparison && (
          <MetricComparison
            metrics={comparison.metrics}
            testPatientCount={comparison.test_patient_count}
          />
        )}

        <div className="two-col-grid" style={{ marginTop: "14px" }}>
          <figure className="figure-card">
            <img src="/figures/comparaison_dice.png" alt="Comparaison Dice CNN vs U-Net" />
            <figcaption>Comparaison des scores Dice sur WT, TC et ET (51 patients).</figcaption>
          </figure>
          <figure className="figure-card">
            <img src="/figures/unet_prediction_example.png" alt="Exemple prédiction U-Net 2D" />
            <figcaption>Exemple de prédiction U-Net 2D sur BraTS19_TMC_30014_1 (coupe 106).</figcaption>
          </figure>
        </div>
      </section>

      {/* 9. Conclusion & Limites */}
      <section className="panel" aria-labelledby="limits-title">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">06 · Bilan scientifique</span>
            <h2 id="limits-title">Conclusion et limites expérimentales</h2>
          </div>
          <span className="pill">
            <ShieldAlert size={14} /> Usage académique uniquement
          </span>
        </div>
        <div className="notice neutral-notice">
          <AlertTriangle size={18} />
          <div>
            <strong>Points clés :</strong> U-Net 2D surpasse nettement le CNN 2D sur toutes les
            régions (<strong>Dice WT : 0,8410 vs 0,6822</strong>). Limites : approche 2D sans
            contexte inter-coupes 3D, fort déséquilibre des classes (ET plus difficile), entraînement
            limité à 5 époques sur CPU, et absence de validation clinique.
          </div>
        </div>
      </section>
    </div>
  );
}
