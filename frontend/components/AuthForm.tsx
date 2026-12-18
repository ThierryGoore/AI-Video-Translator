"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import Waveform from "./Waveform";

export default function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const isLogin = mode === "login";

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await api(`/auth/${mode}`, { method: "POST", json: { email, password } });
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Connexion impossible.");
    } finally { setBusy(false); }
  }

  return (
    <main className="mx-auto grid min-h-screen max-w-5xl items-center gap-12 px-6 md:grid-cols-2">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-amber-signal">Dubbing Studio</p>
        <h1 className="mt-4 font-display text-5xl leading-[1.05]">Votre voix,<br />dans toutes les langues.</h1>
        <p className="mt-5 max-w-sm text-ink-400">Transcription, traduction, voix de synthèse et sous-titres, assemblés en un seul fichier vidéo.</p>
        <div className="mt-10"><Waveform progress={62} /></div>
      </div>
      <form onSubmit={submit} className="panel space-y-5 p-7">
        <h2 className="font-display text-2xl">{isLogin ? "Connexion" : "Créer un compte"}</h2>
        <div className="space-y-2"><label htmlFor="email">E-mail</label>
          <input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div className="space-y-2"><label htmlFor="password">Mot de passe</label>
          <input id="password" type="password" required minLength={isLogin ? 1 : 8} autoComplete={isLogin ? "current-password" : "new-password"} value={password} onChange={(e) => setPassword(e.target.value)} /></div>
        {error && <p role="alert" className="text-sm text-bad">{error}</p>}
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? "…" : isLogin ? "Se connecter" : "Créer mon compte"}</button>
        <p className="text-center text-sm text-ink-400">
          {isLogin ? <>Pas encore de compte ? <Link className="text-amber-signal" href="/register">S’inscrire</Link></>
                   : <>Déjà inscrit ? <Link className="text-amber-signal" href="/login">Se connecter</Link></>}
        </p>
      </form>
    </main>
  );
}
