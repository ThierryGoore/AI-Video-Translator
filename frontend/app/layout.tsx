import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Dubbing Studio — traduction vidéo par IA", description: "Doublez vos vidéos dans une autre langue." };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
