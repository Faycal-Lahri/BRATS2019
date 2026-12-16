import { useEffect, useState } from "react";
import { Activity, ArrowRight, BrainCircuit, Database, Layers3, UsersRound } from "lucide-react";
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
      <button className="button button-secondary" onClick={retry}>Réessayer</button>
    </div>
  );
}

function ModelCard({ model }: { model: ModelInfo }) {
  const isUnet = model.id === "unet_2d";
  return (
    <article className={`model-card ${isUnet ? "model-unet" : "model-cnn"}`}>
      <div className="model-card-top">
        <span className="model-icon">{isUnet ? <Layers3 size={21} /> : <BrainCircuit size={21} />}</span>
        <span className={`availability ${model.available ? "available" : "unavailable"}`}>
          <i />
          {model.available ? "Checkpoint présent" : "Checkpoint absent"}
        </span>
      </div>
      <h3>{model.name}</h3>
      <p>
        {isUnet
          ? "Encodeur-décodeur avec connexions de saut pour préserver les détails spatiaux."
          : "Réseau convolutionnel de référence appliqué coupe par coupe."}
      </p>
      <div className="model-specs">
        <span><strong>{model.parameters.toLocaleString("fr-FR")}</strong> paramètres</span>
        <span><strong>4</strong> modalités</span>
        <span><strong>4</strong> classes</span>
        <span><strong>240 × 240</strong> pixels</span>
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
    let active = true;
    async function initialLoad() {
      setLoading(true);
      try {
        const [healthData, modelData, patientData, comparisonData] = await Promise.all([
          getHealth(),
          getModels(),
          getPatients(),
          getComparison(),
        ]);
        if (!active) return;
        setHealth(healthData);
        setModels(modelData.models);
        setPatients(patientData.patients);
        setComparison(comparisonData);
      } catch (reason) {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Erreur inattendue du backend.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void initialLoad();
    return () => { active = false; };
  }, []);

  const splitCounts = {
    train: patients.filter((patient) => patient.split === "train").length,
    validation: patients.filter((patient) => patient.split === "validation").length,
    test: patients.filter((patient) => patient.split === "test").length,
  };
  const modelCount = models.filter((model) => model.available).length;

  if (loading) {
    return (
      <div className="page-loading" aria-live="polite">
        <span className="spinner" />
        <span>Lecture des données locales du projet…</span>
      </div>
    );
  }

  return (
    <div className="page page-home">
      <header className="page-header">
        <div>
          <div className="breadcrumb"><span>NeuroSeg</span><i /> Vue d’ensemble</div>
          <h1>Un regard plus clair sur la segmentation cérébrale.</h1>
          <p>
            Explorez la cohorte BraTS 2019, comparez deux modèles 2D et examinez leurs
            prédictions, tout en gardant chaque limite expérimentale visible.
          </p>
        </div>
        <div className="header-status">
          <span className={`status-dot ${health?.status === "ok" ? "online" : "offline"}`} />
          {health?.status === "ok" ? "API locale active" : "API indisponible"}
        </div>
      </header>

      {error && <ErrorState message={error} retry={() => void load()} />}

      {health && !health.patient_catalog_available && (
        <div className="notice warning-notice" role="status">
          Le dossier des patients prétraités n’est pas accessible. Vérifiez la configuration locale.
        </div>
      )}

      <section className="hero-panel">
        <div className="hero-copy">
          <span className="eyebrow">IRM multimodales · segmentation 2D</span>
          <h2>Quatre séquences. Deux architectures. Une exploration responsable.</h2>
          <p>
            Les modèles sauvegardés sont utilisés tels quels : aucune étape d’entraînement
            n’est lancée par l’application.
          </p>
          <Link className="button button-primary hero-cta" to="/segmentation">
            Ouvrir l’espace de segmentation <ArrowRight size={17} />
          </Link>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="scan-ring ring-one" />
          <div className="scan-ring ring-two" />
          <div className="scan-core"><BrainCircuit size={58} strokeWidth={1.15} /></div>
          <span className="scan-tag tag-t1">T1</span>
          <span className="scan-tag tag-t2">T2</span>
          <span className="scan-tag tag-flair">FLAIR</span>
        </div>
      </section>

      <section className="section-block" aria-labelledby="overview-title">
        <div className="section-title-row">
          <div>
            <span className="eyebrow">Votre espace de travail</span>
            <h2 id="overview-title">Le projet en un coup d’œil</h2>
          </div>
          <span className="data-source"><Database size={15} /> Données locales</span>
        </div>
        <div className="stat-grid">
          <article className="stat-card">
            <span className="stat-icon indigo"><UsersRound size={18} /></span>
            <span className="stat-label">Patients prétraités</span>
            <strong>{patients.length.toLocaleString("fr-FR")}</strong>
            <small>Archives NPZ disponibles</small>
          </article>
          <article className="stat-card">
            <span className="stat-icon teal"><Layers3 size={18} /></span>
            <span className="stat-label">Jeu d’entraînement</span>
            <strong>{splitCounts.train.toLocaleString("fr-FR")}</strong>
            <small>Patients, séparation dédiée</small>
          </article>
          <article className="stat-card">
            <span className="stat-icon violet"><Activity size={18} /></span>
            <span className="stat-label">Validation</span>
            <strong>{splitCounts.validation.toLocaleString("fr-FR")}</strong>
            <small>Patients, séparés du test</small>
          </article>
          <article className="stat-card">
            <span className="stat-icon amber"><UsersRound size={18} /></span>
            <span className="stat-label">Jeu de test commun</span>
            <strong>{comparison?.test_patient_count ?? splitCounts.test}</strong>
            <small>Patients évalués par les deux modèles</small>
          </article>
          <article className="stat-card">
            <span className="stat-icon green"><BrainCircuit size={18} /></span>
            <span className="stat-label">Checkpoints présents</span>
            <strong>{modelCount} / 2</strong>
            <small>Aucun réentraînement lancé</small>
          </article>
          <article className="stat-card">
            <span className="stat-icon blue"><Activity size={18} /></span>
            <span className="stat-label">Modalités IRM</span>
            <strong>4</strong>
            <small>T1 · T1ce · T2 · FLAIR</small>
          </article>
        </div>
      </section>

      <section className="section-block" aria-labelledby="models-title">
        <div className="section-title-row">
          <div>
            <span className="eyebrow">Architectures conservées</span>
            <h2 id="models-title">Les modèles disponibles</h2>
          </div>
          <Link className="text-link" to="/segmentation">Tester une segmentation <ArrowRight size={15} /></Link>
        </div>
        <div className="model-grid">
          {models.map((model) => <ModelCard key={model.id} model={model} />)}
        </div>
      </section>

      {comparison && (
        <MetricComparison
          metrics={comparison.metrics}
          testPatientCount={comparison.test_patient_count}
        />
      )}

      <section className="section-block class-section">
        <div className="section-title-row">
          <div>
            <span className="eyebrow">Repères de segmentation</span>
            <h2>Quatre labels, trois régions cliniques d’intérêt.</h2>
          </div>
          <span className="class-note">Labels internes utilisés par le modèle</span>
        </div>
        <div className="class-grid">
          <div className="class-item"><i className="class-swatch background" /><span><strong>0 · Fond</strong><small>En dehors des régions tumorales</small></span></div>
          <div className="class-item"><i className="class-swatch ncr" /><span><strong>1 · NCR/NET</strong><small>Nécrose et tumeur non rehaussée</small></span></div>
          <div className="class-item"><i className="class-swatch edema" /><span><strong>2 · Œdème (ED)</strong><small>Région œdémateuse</small></span></div>
          <div className="class-item"><i className="class-swatch et" /><span><strong>3 · Tumeur rehaussée (ET)</strong><small>Label BraTS 4 remappé vers 3</small></span></div>
        </div>
        <p className="region-note">
          WT regroupe 1, 2 et 3 ; TC regroupe 1 et 3 ; ET correspond au label 3.
          Ces conventions suivent le protocole du projet.
        </p>
      </section>

      <div className="medical-disclaimer">
        <span className="disclaimer-mark">i</span>
        <p>
          <strong>Démonstration pédagogique uniquement.</strong> NeuroSeg ne fournit
          aucun diagnostic et ne doit pas guider une décision clinique. Les scores
          présentés décrivent uniquement les expériences documentées sur BraTS 2019.
        </p>
      </div>
    </div>
  );
}
