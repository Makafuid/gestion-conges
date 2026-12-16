import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AuthProvider } from "@/lib/auth";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Gestion des congés",
    template: "%s | Gestion des congés",
  },
  description: "Application de gestion des congés des agents d’une administration publique.",
};

export default function LayoutRacine({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body>
        {/* Le fournisseur d'authentification enveloppe toute l'application : la session
            est disponible partout via useAuth(). */}
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}