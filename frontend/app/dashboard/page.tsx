"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Header from "@/components/Header";
import { api, ApiError } from "@/lib/api";
import { timecode } from "@/lib/format";
import type { Lang, Paginated, Project } from "@/lib/types";

const STATUS: Record<Project["status"], { label: string; cls: string }> = {
  draft: { label: "Brouillon", cls: "text-ink-400" },
  processing: { label: "En cours", cls: "text-amber-signal" },
  completed: { label: "Terminé", cls: "text-ok" },
  failed: { label: "Échec", cls: "text-bad" },
};

export default function Dashboard() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [langs, setLangs] = useState<Lang[]>([]);
  const [title, setTitle] = useState("");
  const [target, setTarget] = useState("en");
  const [error, setError] = useState("");

  useEffect(() => {
    api<Paginated<Project>>("/projects/").then((p) => setProjects(p.results)).catch((e) => setError(e.message));
    api<Lang[]>("/languages/").then(setLangs).catch(() => {});
  }, []);

  async function create(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try {
      const p = await api<Project>("/projects/", { method: "POST", json: { title, target_lang: target, source_lang: "auto" } });
      window.location.href = `/projects/${p.id}`;
    } catch (err) { setError(err instanceof ApiError ? err.message : "Création impossible."); }
  }

  return (
    <>
      <Header />
      <main className="mx-auto max-w-5xl space-y-10 px-6 py-10">
        <form onSubmit={create} className="panel grid gap-4 p-6 md:grid-cols-[1fr_200px_auto] md:items-end">
          <div className="space-y-2"><label htmlFor="title">Nouveau projet</label>
            <input id="title" required maxLength={200} placeholder="Titre de la vidéo" value={title} onChange={(e) => setTitle(e.target.value)} /></div>
          <div className="space-y-2"><label htmlFor="target">Langue cible</label>
            <select id="target" value={target} onChange={(e) => setTarget(e.target.value)}>
              {langs.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}</select></div>
          <button className="btn btn-primary">Créer</button>
          {error && <p role="alert" className="text-sm text-bad md:col-span-3">{error}</p>}
        </form>

        <section>
          <h2 className="mb-4 font-display text-2xl">Vos projets</h2>
          {projects === null ? <p className="text-ink-400">Chargement…</p> : projects.length === 0 ? (
            <p className="panel p-8 text-center text-ink-400">Aucun projet pour l’instant. Créez-en un ci-dessus, puis importez une vidéo.</p>
          ) : (
            <ul className="grid gap-3">
              {projects.map((p) => (
                <li key={p.id}>
                  <Link href={`/projects/${p.id}`} className="panel flex items-center justify-between gap-4 p-4 transition hover:border-ink-400">
                    <div><p className="font-medium">{p.title}</p>
                      <p className="mt-1 font-mono text-xs text-ink-400">
                        {p.source_lang === "auto" ? "auto" : p.source_lang} → {p.target_lang}
                        {p.source_asset?.duration_ms ? ` · ${timecode(p.source_asset.duration_ms)}` : ""}</p></div>
                    <span className={`font-mono text-xs uppercase tracking-widest ${STATUS[p.status].cls}`}>{STATUS[p.status].label}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
    </>
  );
}
