"use client";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import Header from "@/components/Header";
import Results from "@/components/Results";
import RunProgress from "@/components/RunProgress";
import { api, ApiError, uploadFile } from "@/lib/api";
import { bytes, timecode } from "@/lib/format";
import type { Lang, Project, Run } from "@/lib/types";

const isActive = (r?: Run | null) => !!r && (r.status === "pending" || r.status === "running");

export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [langs, setLangs] = useState<Lang[]>([]);
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState("");
  const [uploadPct, setUploadPct] = useState<number | null>(null);
  const [burn, setBurn] = useState(false);
  const [keepOriginal, setKeepOriginal] = useState(true);
  const fileRef = useRef<HTMLInputElement>(null);

  const guard = useCallback(async <T,>(fn: () => Promise<T>) => {
    setError("");
    try { return await fn(); } catch (e) { setError(e instanceof ApiError ? e.message : "Opération impossible."); }
  }, []);

  const reload = useCallback(async () => {
    const [p, runs] = await Promise.all([api<Project>(`/projects/${id}/`), api<Run[]>(`/projects/${id}/runs/`)]);
    setProject(p); setRun(runs[0] ?? null);
  }, [id]);

  useEffect(() => {
    guard(reload);
    api<Lang[]>("/languages/").then(setLangs).catch(() => {});
  }, [reload, guard]);

  // Live progress: SSE, falling back to polling if the stream drops.
  const runId = run?.id, active = isActive(run);
  useEffect(() => {
    if (!runId || !active) return;
    let closed = false, timer: ReturnType<typeof setTimeout>;
    const apply = (r: Run) => { setRun(r); if (!isActive(r)) { closed = true; es.close(); reload(); } };
    const poll = () => { if (closed) return; api<Run>(`/projects/${id}/runs/${runId}/`).then(apply).catch(() => {}); timer = setTimeout(poll, 3000); };
    const es = new EventSource(`/api/v1/projects/${id}/runs/${runId}/events`, { withCredentials: true });
    es.addEventListener("run", (e) => apply(JSON.parse((e as MessageEvent).data)));
    es.onerror = () => { es.close(); poll(); };
    return () => { closed = true; es.close(); clearTimeout(timer); };
  }, [id, runId, active, reload]);

  async function onFile(file: File) {
    await guard(async () => {
      setUploadPct(0);
      try { await uploadFile(`/projects/${id}/upload/`, file, setUploadPct); await reload(); } finally { setUploadPct(null); }
    });
  }
  const patchLangs = (patch: Partial<Project>) => guard(async () => setProject(await api<Project>(`/projects/${id}/`, { method: "PATCH", json: patch })));
  const start = () => guard(async () => { setRun(await api<Run>(`/projects/${id}/runs/`, { method: "POST", json: { burn_subtitles: burn, keep_original_audio: keepOriginal } })); setProject((p) => p && { ...p, status: "processing" }); });
  const cancel = () => guard(async () => { await api(`/projects/${id}/runs/${run!.id}/cancel`, { method: "POST" }); await reload(); });
  const retry = () => guard(async () => { await api(`/projects/${id}/runs/${run!.id}/retry`, { method: "POST" }); await reload(); });

  if (!project) return <><Header /><main className="mx-auto max-w-5xl px-6 py-10">{error ? <p role="alert" className="text-bad">{error}</p> : <p className="text-ink-400">Chargement…</p>}</main></>;

  const asset = project.source_asset;
  const busy = isActive(run);
  return (
    <>
      <Header />
      <main className="mx-auto max-w-5xl space-y-8 px-6 py-10">
        <div><p className="font-mono text-xs uppercase tracking-widest text-ink-400">Projet</p><h1 className="font-display text-4xl">{project.title}</h1></div>
        {error && <p role="alert" className="rounded-md border border-bad/40 bg-bad/10 p-3 text-sm text-bad">{error}</p>}

        <section className="panel grid gap-6 p-6 md:grid-cols-2">
          <div className="space-y-3">
            <label>Vidéo source</label>
            {asset ? <p className="text-sm">{asset.name} <span className="font-mono text-xs text-ink-400">· {asset.duration_ms ? timecode(asset.duration_ms) : "?"} · {bytes(asset.size_bytes)}</span></p>
                   : <p className="text-sm text-ink-400">Aucune vidéo importée.</p>}
            <input ref={fileRef} type="file" accept="video/*,.mkv" hidden onChange={(e) => e.target.files?.[0] && onFile(e.target.files[0])} />
            <button className="btn btn-ghost" disabled={busy || uploadPct !== null} onClick={() => fileRef.current?.click()}>
              {uploadPct !== null ? `Envoi… ${uploadPct}%` : asset ? "Remplacer la vidéo" : "Importer une vidéo"}</button>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2"><label htmlFor="src">Langue source</label>
              <select id="src" disabled={busy} value={project.source_lang} onChange={(e) => patchLangs({ source_lang: e.target.value })}>
                <option value="auto">Détection auto</option>{langs.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}</select></div>
            <div className="space-y-2"><label htmlFor="tgt">Langue cible</label>
              <select id="tgt" disabled={busy} value={project.target_lang} onChange={(e) => patchLangs({ target_lang: e.target.value })}>
                {langs.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}</select></div>
            <label className="col-span-2 flex items-center gap-2 !normal-case !tracking-normal !text-sm !text-ink-200"><input className="!w-auto" type="checkbox" checked={keepOriginal} onChange={(e) => setKeepOriginal(e.target.checked)} />Garder l’audio d’origine en arrière-plan</label>
            <label className="col-span-2 flex items-center gap-2 !normal-case !tracking-normal !text-sm !text-ink-200"><input className="!w-auto" type="checkbox" checked={burn} onChange={(e) => setBurn(e.target.checked)} />Incruster les sous-titres dans l’image</label>
          </div>
          <div className="flex flex-wrap items-center gap-3 md:col-span-2">
            <button className="btn btn-primary" disabled={!asset || busy} onClick={start}>{run?.status === "succeeded" ? "Relancer le doublage" : "Lancer le doublage"}</button>
            {asset?.duration_ms ? <span className="font-mono text-xs text-ink-400">coût : {Math.max(1, Math.ceil(asset.duration_ms / 60000))} min de crédit</span> : null}
          </div>
        </section>

        {run && (
          <section className="panel space-y-5 p-6">
            <div className="flex items-center justify-between"><h2 className="font-display text-2xl">Traitement</h2>
              {busy && <button className="btn btn-danger" onClick={cancel}>Annuler</button>}
              {run.status === "failed" && <button className="btn btn-primary" onClick={retry}>Reprendre à l’étape en échec</button>}
              {run.status === "canceled" && <span className="font-mono text-xs text-ink-400">ANNULÉ</span>}</div>
            <RunProgress run={run} />
          </section>
        )}
        {run?.status === "succeeded" && <Results projectId={id} targetLang={project.target_lang} runKey={run.id} />}
      </main>
    </>
  );
}
