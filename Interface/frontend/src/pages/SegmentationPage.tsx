import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowDownToLine,
  CheckCircle2,
  Database,
  FileImage,
  Info,
  LoaderCircle,
  Play,
  RefreshCw,
  ScanLine,
  Upload,
} from "lucide-react";

import {
  createSegmentation,
  getModels,
  getPatient,
  getPatients,
  patientPreviewURL,
  referencePreviewURL,
  segmentationModalitiesURL,
  segmentationPreviewURL,
  segmentationReferenceURL,
} from "../api/client";
import type {
  JobStatus,
  ModelId,
  ModelInfo,
  PatientDetail,
  PatientListEntry,
  SegmentationJob,
} from "../types";

type SourceKind = "cohort" | "nifti";
type UploadKey = "t1" | "t1ce" | "t2" | "flair" | "reference";

const REQUIRED_UPLOADS: { key: Exclude<UploadKey, "reference">; label: string }[] = [
  { key: "t1", label: "T1" },
  { key: "t1ce", label: "T1ce" },
  { key: "t2", label: "T2" },
  { key: "flair", label: "FLAIR" },
];

const METRIC_LABELS: Record<string, string> = {
  Accuracy: "Exactitude pixel",
  Dice_WT: "Dice · tumeur entière (WT)",
  Dice_TC: "Dice · cœur tumoral (TC)",
  Dice_ET: "Dice · tumeur rehaussée (ET)",
  IoU_WT: "IoU · tumeur entière (WT)",
  IoU_TC: "IoU · cœur tumoral (TC)",
  IoU_ET: "IoU · tumeur rehaussée (ET)",
  Sensitivity_WT: "Sensibilité · WT",
  Sensitivity_TC: "Sensibilité · TC",
  Sensitivity_ET: "Sensibilité · ET",
};

function isActiveJob(status: JobStatus): boolean {
  return status === "queued" || status === "running";
}

function StatusNotice({
  status,
  progress,
}: {
  status: JobStatus;
  progress: number;
}) {
  if (status === "succeeded") {
    return (
      <div className="job-notice job-success" role="status">
        <CheckCircle2 size={19} />
        <div><strong>Segmentation terminée</strong><span>Le résultat est prêt à être examiné.</span></div>
      </div>
    );
  }
  if (status === "failed") {
    return null;
  }
  return (
    <div className="job-notice job-running" role="status" aria-live="polite">
      <LoaderCircle className="spin" size={19} />
      <div className="job-progress-copy">
        <strong>{status === "queued" ? "Tâche en attente" : "Inférence en cours"}</strong>
        <span>
          {status === "queued"
            ? "Le modèle commencera dès que le processeur sera disponible."
            : `${Math.round(progress * 100)} % des coupes traitées`}
        </span>
        <div
          className="progress-track"
          role="progressbar"
          aria-label="Progression de l’inférence"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round(progress * 100)}
        >
          <span style={{ width: `${Math.max(3, progress * 100)}%` }} />
        </div>
      </div>
    </div>
  );
}

function MetricResults({ job }: { job: SegmentationJob }) {
  if (!job.reference_available || !job.metrics) {
    return (
      <div className="notice neutral-notice">
        <Info size={17} />
        <span>Aucun masque de référence : les métriques patient ne sont pas calculées.</span>
      </div>
    );
  }
  return (
    <div className="table-scroll">
      <table className="metrics-table patient-metrics">
        <thead><tr><th>Métrique</th><th>Résultat</th></tr></thead>
        <tbody>
          {Object.entries(job.metrics).map(([key, value]) => (
            <tr key={key}>
              <th scope="row">{METRIC_LABELS[key] ?? key}</th>
              <td>{value === null ? "Non défini" : `${(value * 100).toFixed(2)} %`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="table-note">Une sensibilité non définie est affichée comme telle, jamais remplacée par zéro.</p>
    </div>
  );
}

export default function SegmentationPage() {
  const [patients, setPatients] = useState<PatientListEntry[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [patient, setPatient] = useState<PatientDetail | null>(null);
  const [source, setSource] = useState<SourceKind>("cohort");
  const [patientId, setPatientId] = useState("");
  const [modelId, setModelId] = useState<ModelId>("unet_2d");
  const [files, setFiles] = useState<Partial<Record<UploadKey, File>>>({});
  const [job, setJob] = useState<SegmentationJob | null>(null);
  const [sliceIndex, setSliceIndex] = useState(0);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [patientLoading, setPatientLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pollingError, setPollingError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function loadCatalog() {
      setCatalogLoading(true);
      try {
        const [patientData, modelData] = await Promise.all([getPatients(), getModels()]);
        if (!active) return;
        setPatients(patientData.patients);
        setModels(modelData.models);
        if (patientData.patients.length) {
          setPatientId(patientData.patients[0].patient_id);
        }
        const preferred = modelData.models.find(
          (model) => model.id === "unet_2d" && model.available,
        ) ?? modelData.models.find((model) => model.available);
        if (preferred) setModelId(preferred.id);
      } catch (reason) {
        if (active) setError(reason instanceof Error ? reason.message : "Erreur inattendue du backend.");
      } finally {
        if (active) setCatalogLoading(false);
      }
    }
    void loadCatalog();
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (source !== "cohort" || !patientId) {
      setPatient(null);
      setPatientLoading(false);
      return;
    }
    let active = true;
    setPatientLoading(true);
    setPatient(null);
    void getPatient(patientId)
      .then((details) => {
        if (active) {
          setPatient(details);
          setSliceIndex(Math.floor(details.slice_count / 2));
        }
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "Le patient n’a pas pu être chargé.");
      })
      .finally(() => {
        if (active) setPatientLoading(false);
      });
    return () => { active = false; };
  }, [patientId, source]);

  useEffect(() => {
    if (!job || !isActiveJob(job.status) || pollingError) return;
    const timer = window.setTimeout(async () => {
      try {
        const response = await fetch(`/api/v1/segmentations/${encodeURIComponent(job.job_id)}`, {
          cache: "no-store",
          headers: { Accept: "application/json" },
        });
        if (!response.ok) {
          throw new Error(`Le suivi de la tâche a échoué (${response.status}).`);
        }
        setJob((await response.json()) as SegmentationJob);
      } catch (reason) {
        setPollingError(
          reason instanceof Error ? reason.message : "Le suivi de la tâche a échoué.",
        );
      }
    }, 900);
    return () => window.clearTimeout(timer);
  }, [job, pollingError]);

  const selectedModel = useMemo(
    () => models.find((model) => model.id === modelId),
    [models, modelId],
  );
  const sliceCount = job?.slice_count ?? patient?.slice_count ?? 0;
  const busy = submitting || Boolean(job && isActiveJob(job.status));
  const selectedFilesReady = REQUIRED_UPLOADS.every(({ key }) => files[key]);

  function resetResult() {
    setJob(null);
    setError(null);
    setPollingError(null);
  }

  function selectSource(next: SourceKind) {
    setSource(next);
    setFiles({});
    resetResult();
  }

  function updateFile(key: UploadKey, file?: File) {
    setFiles((current) => ({ ...current, [key]: file }));
    resetResult();
  }

  async function startSegmentation() {
    if (!selectedModel?.available) {
      setError("Le checkpoint sélectionné n’est pas disponible.");
      return;
    }
    if (source === "cohort" && !patientId) {
      setError("Sélectionnez un patient prétraité.");
      return;
    }
    if (source === "nifti" && !selectedFilesReady) {
      setError("Sélectionnez les quatre modalités NIfTI.");
      return;
    }

    setSubmitting(true);
    setError(null);
    setPollingError(null);
    setJob(null);
    try {
      const result = await createSegmentation({
        modelId,
        ...(source === "cohort"
          ? { patientId }
          : { files }),
      });
      setJob(result);
      if (source === "nifti") {
        setSliceIndex(Math.min(Math.floor(result.slice_count / 2), result.slice_count - 1));
      } else {
        setSliceIndex((current) => Math.max(0, Math.min(current, result.slice_count - 1)));
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "La tâche de segmentation a échoué.");
    } finally {
      setSubmitting(false);
    }
  }

  if (catalogLoading) {
    return (
      <div className="page-loading" aria-live="polite">
        <span className="spinner" />
        <span>Préparation de l’espace de segmentation…</span>
      </div>
    );
  }

  return (
    <div className="page page-segmentation">
      <header className="page-header">
        <div>
          <div className="breadcrumb"><span>NeuroSeg</span><i /> Analyse interactive</div>
          <h1>Espace de segmentation</h1>
          <p>Choisissez une source, un modèle, puis explorez les coupes prédites avec leur contexte.</p>
        </div>
        <span className="local-badge"><ScanLine size={15} /> Calcul local</span>
      </header>

      <div className="workflow-steps" aria-label="Étapes de l’analyse">
        <span className="workflow-step active"><b>01</b> Données</span>
        <i />
        <span className={`workflow-step ${job ? "active" : ""}`}><b>02</b> Modèle</span>
        <i />
        <span className={`workflow-step ${job?.status === "succeeded" ? "active" : ""}`}><b>03</b> Résultat</span>
      </div>

      {error && (
        <div className="notice error-notice" role="alert">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button className="icon-button" aria-label="Fermer le message" onClick={() => setError(null)}>×</button>
        </div>
      )}

      <div className="segmentation-layout">
        <section className="panel configuration-panel" aria-labelledby="setup-title">
          <div className="panel-heading compact-heading">
            <div>
              <span className="eyebrow">Configuration</span>
              <h2 id="setup-title">Préparer l’analyse</h2>
            </div>
            <span className="step-number">01</span>
          </div>

          <fieldset className="source-switch">
            <legend>Source des données</legend>
            <label className={source === "cohort" ? "selected" : ""}>
              <input
                type="radio"
                name="source"
                value="cohort"
                checked={source === "cohort"}
                onChange={() => selectSource("cohort")}
                disabled={busy}
              />
              <Database size={16} /> Patient du projet
            </label>
            <label className={source === "nifti" ? "selected" : ""}>
              <input
                type="radio"
                name="source"
                value="nifti"
                checked={source === "nifti"}
                onChange={() => selectSource("nifti")}
                disabled={busy}
              />
              <Upload size={16} /> Import NIfTI
            </label>
          </fieldset>

          {source === "cohort" ? (
            <div className="field-group">
              <label htmlFor="patient-select">Patient prétraité</label>
              <select
                id="patient-select"
                value={patientId}
                onChange={(event) => {
                  setPatientId(event.target.value);
                  resetResult();
                }}
                disabled={!patients.length || busy}
              >
                {patients.map((entry) => (
                  <option key={entry.patient_id} value={entry.patient_id}>
                    {entry.patient_id}{entry.split ? ` · ${entry.split}` : ""}
                  </option>
                ))}
              </select>
              <small>{patients.length.toLocaleString("fr-FR")} patients disponibles · masque de référence inclus si présent</small>
            </div>
          ) : (
            <div className="upload-fields">
              <p className="field-label">Volumes NIfTI co-enregistrés</p>
              {REQUIRED_UPLOADS.map(({ key, label }) => (
                <label className="file-field" key={key}>
                  <span><FileImage size={16} />{label}<b>*</b></span>
                  <input
                    type="file"
                    accept=".nii,.nii.gz"
                    onChange={(event) => updateFile(key, event.target.files?.[0])}
                    disabled={busy}
                    aria-label={`Fichier NIfTI ${label}`}
                  />
                  <small>{files[key]?.name ?? "Sélectionner un fichier .nii/.nii.gz"}</small>
                </label>
              ))}
              <label className="file-field optional-file">
                <span><FileImage size={16} />Masque de référence <em>facultatif</em></span>
                <input
                  type="file"
                  accept=".nii,.nii.gz"
                  onChange={(event) => updateFile("reference", event.target.files?.[0])}
                  disabled={busy}
                  aria-label="Masque de référence NIfTI facultatif"
                />
                <small>{files.reference?.name ?? "Ajouter pour calculer les métriques patient"}</small>
              </label>
              <div className="upload-note">
                <Info size={16} />
                <p>
                  Grille BraTS requise : 240 × 240 × 155, orientation LPS, voxels 1 mm.
                  Maximum 64 Mio par fichier et 256 Mio au total. Aucun recalage n’est appliqué.
                </p>
              </div>
            </div>
          )}

          <div className="field-group model-field">
            <label htmlFor="model-select">Modèle de segmentation</label>
            <select
              id="model-select"
              value={modelId}
              onChange={(event) => {
                setModelId(event.target.value as ModelId);
                resetResult();
              }}
              disabled={busy}
            >
              {models.map((model) => (
                <option key={model.id} value={model.id} disabled={!model.available}>
                  {model.name}{model.available ? "" : " · indisponible"}
                </option>
              ))}
            </select>
            {selectedModel && (
              <small>
                {selectedModel.parameters.toLocaleString("fr-FR")} paramètres · sortie 4 classes · entrée 240 × 240 × 4
              </small>
            )}
          </div>

          <div className="medical-callout">
            <AlertCircle size={16} />
            <span>Résultat expérimental, sans valeur diagnostique.</span>
          </div>

          <button
            className="button button-primary start-button"
            onClick={() => void startSegmentation()}
            disabled={busy || !selectedModel?.available || patientLoading || (source === "nifti" && !selectedFilesReady)}
          >
            {submitting ? <LoaderCircle className="spin" size={17} /> : <Play size={16} fill="currentColor" />}
            {submitting ? "Préparation…" : job && isActiveJob(job.status) ? "Inférence en cours…" : "Lancer la segmentation"}
          </button>
          <p className="button-footnote">Le traitement s’exécute localement sur les checkpoints existants.</p>
        </section>

        <section className="panel patient-panel" aria-labelledby="patient-title">
          <div className="panel-heading compact-heading">
            <div>
              <span className="eyebrow">Vue des données</span>
              <h2 id="patient-title">{job?.source_patient_id ?? patient?.patient_id ?? "Patient"}</h2>
            </div>
            {patient?.split && <span className="sample-chip">Jeu {patient.split}</span>}
          </div>

          {patientLoading ? (
            <div className="inline-loading"><span className="spinner small" /> Chargement du patient…</div>
          ) : source === "cohort" && patient && !job ? (
            <>
              <div className="patient-meta">
                <span>{patient.slice_count} coupes</span><i />
                <span>Axes {patient.z_start}–{patient.z_end - 1}</span><i />
                <span>{patient.reference_available ? "Référence disponible" : "Sans référence"}</span>
              </div>
              <div className="slice-control">
                <label htmlFor="slice-range">Coupe axiale <strong>{sliceIndex + patient.z_start}</strong></label>
                <input
                  id="slice-range"
                  type="range"
                  min={0}
                  max={Math.max(patient.slice_count - 1, 0)}
                  value={Math.min(sliceIndex, Math.max(patient.slice_count - 1, 0))}
                  onChange={(event) => setSliceIndex(Number(event.target.value))}
                />
                <div className="range-endpoints"><span>{patient.z_start}</span><span>{patient.z_end - 1}</span></div>
              </div>
              <div className="image-preview-grid">
                <figure className="image-card modality-card">
                  <figcaption><span>Modalités IRM</span><small>T1 · T1ce · T2 · FLAIR</small></figcaption>
                  <img
                    src={patientPreviewURL(patient.patient_id, sliceIndex)}
                    alt={`Quatre modalités IRM à la coupe ${sliceIndex + patient.z_start}`}
                  />
                </figure>
                {patient.reference_available && (
                  <figure className="image-card reference-card">
                    <figcaption><span>Masque de référence</span><small>Labels BraTS remappés</small></figcaption>
                    <img
                      src={referencePreviewURL(patient.patient_id, sliceIndex)}
                      alt={`Masque de référence à la coupe ${sliceIndex + patient.z_start}`}
                    />
                  </figure>
                )}
              </div>
              <div className="class-legend">
                <span><i className="class-swatch ncr" /> NCR/NET</span>
                <span><i className="class-swatch edema" /> Œdème</span>
                <span><i className="class-swatch et" /> ET</span>
              </div>
            </>
          ) : job ? (
            <>
              <div className="patient-meta">
                <span>{job.slice_count} coupes</span><i />
                <span>Axes {job.z_start}–{job.z_end - 1}</span><i />
                <span>{job.reference_available ? "Référence disponible" : "Sans référence"}</span>
              </div>
              {sliceCount > 0 && (
                <div className="slice-control">
                  <label htmlFor="slice-range">Coupe axiale <strong>{sliceIndex + job.z_start}</strong></label>
                  <input
                    id="slice-range"
                    type="range"
                    min={0}
                    max={Math.max(job.slice_count - 1, 0)}
                    value={Math.min(sliceIndex, Math.max(job.slice_count - 1, 0))}
                    onChange={(event) => setSliceIndex(Number(event.target.value))}
                  />
                  <div className="range-endpoints"><span>{job.z_start}</span><span>{job.z_end - 1}</span></div>
                </div>
              )}
              <div className="image-preview-grid">
                <figure className="image-card modality-card">
                  <figcaption><span>Modalités IRM</span><small>T1 · T1ce · T2 · FLAIR</small></figcaption>
                  <img
                    src={segmentationModalitiesURL(job.job_id, sliceIndex)}
                    alt={`Quatre modalités IRM à la coupe ${sliceIndex + job.z_start}`}
                  />
                </figure>
                {job.reference_available && (
                  <figure className="image-card reference-card">
                    <figcaption><span>Masque de référence</span><small>Labels BraTS remappés</small></figcaption>
                    <img
                      src={segmentationReferenceURL(job.job_id, sliceIndex)}
                      alt={`Masque de référence à la coupe ${sliceIndex + job.z_start}`}
                    />
                  </figure>
                )}
              </div>
              {job.status === "succeeded" && (
                <>
                  <figure className="image-card prediction-card">
                    <figcaption><span>Prédiction du modèle</span><small>FLAIR · segmentation · superposition</small></figcaption>
                    <img
                      src={segmentationPreviewURL(job.job_id, sliceIndex)}
                      alt={`Prédiction et superposition à la coupe ${sliceIndex + job.z_start}`}
                    />
                  </figure>
                  <div className="class-legend">
                    <span><i className="class-swatch ncr" /> NCR/NET</span>
                    <span><i className="class-swatch edema" /> Œdème</span>
                    <span><i className="class-swatch et" /> ET</span>
                  </div>
                </>
              )}
            </>
          ) : source === "nifti" ? (
            <div className="empty-preview">
              <div className="empty-preview-icon"><Upload size={23} /></div>
              <strong>Les volumes apparaîtront après validation.</strong>
              <p>Choisissez les quatre séquences, puis lancez l’analyse pour prévisualiser les modalités.</p>
            </div>
          ) : (
            <div className="empty-preview">
              <div className="empty-preview-icon"><RefreshCw size={22} /></div>
              <strong>Aucun patient prétraité disponible.</strong>
              <p>Vérifiez le dossier de données configuré dans le backend.</p>
            </div>
          )}

          {job && isActiveJob(job.status) && (
            <StatusNotice status={job.status} progress={job.progress} />
          )}
          {job && isActiveJob(job.status) && pollingError && (
            <div className="notice warning-notice" role="status">
              <AlertCircle size={17} />
              <span>{pollingError} La tâche peut continuer côté backend.</span>
              <button
                className="button button-secondary"
                onClick={() => setPollingError(null)}
              >
                Reprendre le suivi
              </button>
            </div>
          )}
          {job?.status === "failed" && (
            <div className="notice error-notice" role="alert">
              <AlertCircle size={17} />
              <span>{job.error?.message ?? "La tâche a échoué."}</span>
            </div>
          )}
          {job?.status === "succeeded" && (
            <section className="job-results">
              <StatusNotice status={job.status} progress={job.progress} />
              <div className="class-count-grid">
                {[
                  ["Fond", 0],
                  ["NCR/NET", 1],
                  ["Œdème", 2],
                  ["ET", 3],
                ].map(([label, index]) => (
                  <div className="class-count" key={index}>
                    <span>{label}</span>
                    <strong>{(job.class_counts?.[String(index)] ?? 0).toLocaleString("fr-FR")}</strong>
                  </div>
                ))}
              </div>
              <h3>Métriques sur ce volume</h3>
              <MetricResults job={job} />
              {job.download_url && (
                <a className="button button-secondary download-button" href={job.download_url}>
                  <ArrowDownToLine size={17} /> Télécharger le masque prédit
                </a>
              )}
            </section>
          )}
        </section>
      </div>

      <div className="medical-disclaimer">
        <span className="disclaimer-mark">i</span>
        <p>
          <strong>Usage pédagogique uniquement.</strong> Une segmentation calculée par un modèle
          ne constitue pas un diagnostic. Les métriques ne sont affichées qu’en présence d’un
          masque de référence valide.
        </p>
      </div>
    </div>
  );
}
