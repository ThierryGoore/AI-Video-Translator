export function timecode(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(total / 3600), m = Math.floor((total % 3600) / 60), s = total % 60;
  const mm = String(m).padStart(2, "0"), ss = String(s).padStart(2, "0");
  return h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}

export function bytes(n: number): string {
  if (n < 1024) return `${n} o`;
  const units = ["Ko", "Mo", "Go"];
  let v = n / 1024, i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(v < 10 ? 1 : 0)} ${units[i]}`;
}

export const STAGE_LABELS: Record<string, string> = {
  ingest: "Extraction audio", transcription: "Transcription", diarization: "Intervenants",
  segmentation: "Segmentation", translation: "Traduction", tts: "Synthèse vocale",
  synchronization: "Synchronisation", subtitles: "Sous-titres", rendering: "Assemblage final",
};
