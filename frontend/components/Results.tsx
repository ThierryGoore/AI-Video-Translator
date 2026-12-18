"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { bytes, timecode } from "@/lib/format";
import type { Output, Speaker, TranslatedSeg, Voice } from "@/lib/types";

export default function Results({ projectId, targetLang, runKey }: { projectId: string; targetLang: string; runKey: string }) {
  const [outputs, setOutputs] = useState<Output[]>([]);
  const [segs, setSegs] = useState<TranslatedSeg[]>([]);
  const [speakers, setSpeakers] = useState<Speaker[]>([]);
  const [voices, setVoices] = useState<Voice[]>([]);

  useEffect(() => {
    const base = `/projects/${projectId}`;
    api<Output[]>(`${base}/outputs/`).then(setOutputs).catch(() => {});
    api<TranslatedSeg[]>(`${base}/translation/`).then(setSegs).catch(() => {});
    api<Speaker[]>(`${base}/speakers/`).then(setSpeakers).catch(() => {});
    api<Voice[]>(`/voices/?lang=${targetLang}`).then(setVoices).catch(() => {});
  }, [projectId, targetLang, runKey]);

  async function setVoice(s: Speaker, voice: string) {
    const updated = await api<Speaker>(`/projects/${projectId}/speakers/${s.id}/`, { method: "PATCH", json: { voice } });
    setSpeakers((all) => all.map((x) => (x.id === s.id ? updated : x)));
  }

  const out = outputs[0];
  const dl = (path: string) => `/api/v1/projects/${projectId}${path}`;
  return (
    <div className="space-y-8">
      {out && (
        <section className="space-y-3">
          <video className="w-full rounded-lg border border-ink-700 bg-black" controls src={dl(`/outputs/${out.id}/download`)} />
          <div className="flex flex-wrap items-center gap-3">
            <a className="btn btn-primary" href={dl(`/outputs/${out.id}/download`)} download>Télécharger la vidéo (MP4)</a>
            <a className="btn btn-ghost" href={dl("/subtitles/?format=srt")} download>Sous-titres .srt</a>
            <a className="btn btn-ghost" href={dl("/subtitles/?format=vtt")} download>Sous-titres .vtt</a>
            <span className="font-mono text-xs text-ink-400">{bytes(out.size_bytes)}{out.duration_ms ? ` · ${timecode(out.duration_ms)}` : ""}</span>
          </div>
        </section>
      )}
      {speakers.length > 0 && (
        <section>
          <h3 className="mb-3 font-display text-xl">Voix par intervenant</h3>
          <ul className="grid gap-3 sm:grid-cols-2">
            {speakers.map((s) => (
              <li key={s.id} className="panel space-y-2 p-4">
                <p className="font-mono text-xs text-ink-400">{s.label}</p>
                <select aria-label={`Voix de ${s.label}`} value={s.voice ?? ""} onChange={(e) => setVoice(s, e.target.value)}>
                  {voices.map((v) => <option key={v.id} value={v.id}>{v.label}</option>)}
                </select>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-ink-400">Un changement de voix s’applique au prochain doublage (« Relancer »).</p>
        </section>
      )}
      {segs.length > 0 && (
        <section>
          <h3 className="mb-3 font-display text-xl">Dialogues</h3>
          <div className="panel max-h-96 divide-y divide-ink-700 overflow-auto">
            {segs.map((s) => (
              <div key={s.id} className="grid gap-1 p-3 text-sm md:grid-cols-[90px_1fr_1fr]">
                <span className="font-mono text-xs text-amber-signal">{timecode(s.start_ms)}{s.speaker ? ` · ${s.speaker.slice(-2)}` : ""}</span>
                <span className="text-ink-400">{s.source_text}</span><span>{s.text}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
