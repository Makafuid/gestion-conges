"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { CoqueApplication } from "@/components/coque-application";
import { EcranChargement } from "@/components/etats";
import { useAuth } from "@/lib/auth";

/** Garde de toutes les pages de l'application : sans session, retour à la connexion. */
export default function LayoutApplication({ children }: { children: ReactNode }) {
  const { utilisateur, chargement } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!chargement && !utilisateur) {
      router.replace("/connexion");
    }
  }, [chargement, utilisateur, router]);

  if (chargement || !utilisateur) {
    return <EcranChargement />;
  }
  return <CoqueApplication utilisateur={utilisateur}>{children}</CoqueApplication>;
}