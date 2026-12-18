export type Lang = { code: string; name: string };
export type Paginated<T> = { count: number; results: T[] };
export type User = { id: string; email: string; first_name: string };
export type SourceAsset = { id: string; name: string; duration_ms: number | null; size_bytes: number };
export type Project = {
  id: string; title: string; source_lang: string; target_lang: string;
  status: "draft" | "processing" | "completed" | "failed"; source_asset: SourceAsset | null; created_at: string;
};
export type Stage = { name: string; order: number; status: "pending" | "running" | "succeeded" | "failed"; progress: number; attempts: number; error: string };
export type Run = {
  id: string; status: "pending" | "running" | "succeeded" | "failed" | "canceled";
  progress: number; error: string; credits_reserved: number; stages: Stage[]; created_at: string;
};
export type Speaker = { id: string; label: string; name: string; voice: string | null };
export type Voice = { id: string; voice_id: string; label: string; language: string };
export type TranslatedSeg = { id: string; start_ms: number; end_ms: number; source_text: string; text: string; speaker: string | null };
export type Output = { id: string; size_bytes: number; duration_ms: number | null; created_at: string };
