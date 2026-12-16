import type {
  ComparisonData,
  HealthData,
  ModelId,
  ModelInfo,
  PatientDetail,
  PatientListEntry,
  SegmentationJob,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
const MAX_FILE_BYTES = 64 * 1024 * 1024;
const MAX_TOTAL_BYTES = 256 * 1024 * 1024;

export class APIError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "APIError";
    this.status = status;
  }
}

async function requestJSON<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...init?.headers,
      },
    });
  } catch {
    throw new APIError(
      "Le backend est injoignable. Vérifiez qu'il est lancé sur le port 8000.",
      0,
    );
  }

  if (!response.ok) {
    let message = `La requête a échoué (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      message = `La réponse du backend est invalide (${response.status}).`;
    }
    throw new APIError(message, response.status);
  }
  return (await response.json()) as T;
}

export function getHealth(): Promise<HealthData> {
  return requestJSON<HealthData>("/health");
}

export function getModels(): Promise<{ models: ModelInfo[] }> {
  return requestJSON<{ models: ModelInfo[] }>("/models");
}

export function getPatients(): Promise<{
  patients: PatientListEntry[];
  total: number;
}> {
  return requestJSON<{ patients: PatientListEntry[]; total: number }>("/patients");
}

export function getPatient(patientId: string): Promise<PatientDetail> {
  return requestJSON<PatientDetail>(`/patients/${encodeURIComponent(patientId)}`);
}

export function getComparison(): Promise<ComparisonData> {
  return requestJSON<ComparisonData>("/results/comparison");
}

export function patientPreviewURL(patientId: string, sliceIndex: number): string {
  return `${API_BASE}/patients/${encodeURIComponent(patientId)}/slices/${sliceIndex}/preview.png`;
}

export function referencePreviewURL(
  patientId: string,
  sliceIndex: number,
): string {
  return `${API_BASE}/patients/${encodeURIComponent(patientId)}/slices/${sliceIndex}/reference.png`;
}

export function segmentationPreviewURL(
  jobId: string,
  sliceIndex: number,
): string {
  return `${API_BASE}/segmentations/${encodeURIComponent(jobId)}/slices/${sliceIndex}/preview.png`;
}

export function segmentationModalitiesURL(
  jobId: string,
  sliceIndex: number,
): string {
  return `${API_BASE}/segmentations/${encodeURIComponent(jobId)}/slices/${sliceIndex}/modalities.png`;
}

export function segmentationReferenceURL(
  jobId: string,
  sliceIndex: number,
): string {
  return `${API_BASE}/segmentations/${encodeURIComponent(jobId)}/slices/${sliceIndex}/reference.png`;
}

export async function createSegmentation(input: {
  modelId: ModelId;
  patientId?: string;
  files?: Partial<Record<"t1" | "t1ce" | "t2" | "flair" | "reference", File>>;
}): Promise<SegmentationJob> {
  const form = new FormData();
  form.append("model_id", input.modelId);

  if (input.patientId) {
    form.append("patient_id", input.patientId);
  } else if (input.files) {
    const required = ["t1", "t1ce", "t2", "flair"] as const;
    const missing = required.filter((key) => !input.files?.[key]);
    if (missing.length) {
      throw new APIError("Sélectionnez les quatre modalités NIfTI.", 0);
    }

    let totalBytes = 0;
    for (const [key, file] of Object.entries(input.files)) {
      if (!file) continue;
      if (!file.name.toLowerCase().endsWith(".nii") && !file.name.toLowerCase().endsWith(".nii.gz")) {
        throw new APIError(`${key.toUpperCase()} doit être un fichier .nii ou .nii.gz.`, 0);
      }
      if (file.size > MAX_FILE_BYTES) {
        throw new APIError(`${file.name} dépasse la limite de 64 Mio.`, 0);
      }
      totalBytes += file.size;
      form.append(key, file);
    }
    if (totalBytes > MAX_TOTAL_BYTES) {
      throw new APIError("La taille totale dépasse la limite de 256 Mio.", 0);
    }
  } else {
    throw new APIError("Choisissez un patient ou importez les quatre modalités.", 0);
  }

  return requestJSON<SegmentationJob>("/segmentations", { method: "POST", body: form });
}
