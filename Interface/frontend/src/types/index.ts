export type ModelId = "cnn_2d" | "unet_2d";
export type JobStatus = "queued" | "running" | "succeeded" | "failed";
export type SplitName = "train" | "validation" | "test" | null;

export interface ModelInfo {
  id: ModelId;
  name: string;
  available: boolean;
  input_shape: [number, number, number];
  output_classes: number;
  parameters: number;
}

export interface PatientListEntry {
  patient_id: string;
  split: SplitName;
}

export interface PatientDetail {
  patient_id: string;
  slice_count: number;
  image_shape: [number, number, number, number];
  reference_available: boolean;
  z_start: number;
  z_end: number;
  split: SplitName;
  modalities: ["T1", "T1ce", "T2", "FLAIR"];
  labels: Record<string, string>;
}

export interface MetricRow {
  metric: string;
  cnn_2d: number;
  unet_2d: number;
}

export interface ComparisonData {
  test_patient_count: number;
  metrics: MetricRow[];
}

export interface SegmentationJob {
  job_id: string;
  status: JobStatus;
  progress: number;
  model_id: ModelId;
  source_patient_id: string;
  created_at: string;
  updated_at: string;
  slice_count: number;
  z_start: number;
  z_end: number;
  reference_available: boolean;
  metrics: Record<string, number | null> | null;
  class_counts: Record<string, number> | null;
  error: { code: string; message: string } | null;
  download_url: string | null;
}

export interface HealthData {
  status: "ok";
  service: string;
  api_version: string;
  patient_catalog_available: boolean;
}
