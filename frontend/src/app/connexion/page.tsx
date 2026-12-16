import type { Metadata } from "next";
import { FormulaireConnexion } from "@/components/formulaire-connexion";

export const metadata: Metadata = { title: "Connexion" };

export default function PageConnexion() {
  return <FormulaireConnexion />;
}