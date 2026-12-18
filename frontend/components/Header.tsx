"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { User } from "@/lib/types";

export default function Header() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [minutes, setMinutes] = useState<number | null>(null);

  useEffect(() => {
    api<User>("/auth/me").then(setUser).catch(() => {});
    api<{ minutes: number }>("/billing/balance/").then((b) => setMinutes(b.minutes)).catch(() => {});
  }, []);

  async function logout() {
    await api("/auth/logout", { method: "POST" });
    router.push("/login");
  }

  return (
    <header className="border-b border-ink-700">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
        <Link href="/dashboard" className="font-display text-xl">Dubbing <span className="text-amber-signal">Studio</span></Link>
        <div className="flex items-center gap-5 text-sm">
          {minutes !== null && <span className="font-mono text-ink-400" title="Crédits restants">{minutes} min</span>}
          {user && <span className="hidden text-ink-400 sm:inline">{user.email}</span>}
          <button className="btn btn-ghost !py-1" onClick={logout}>Déconnexion</button>
        </div>
      </div>
    </header>
  );
}
