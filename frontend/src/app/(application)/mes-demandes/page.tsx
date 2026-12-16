"use client";

import Link from "next/link";
import { useState } from "react";
import { DetailDemande } from "@/components/detail-demande";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur, Chargement, EtatVide } from "@/components/retours";
import { TableDemandes } from "@/components/table-demandes";
import { api } from "@/lib/api";
import type { Statut } from "@/lib/types";
import { useRequete } from "@/lib/use-requete";

type Filtre = "toutes" | "attente" | "validees" | "refusees" | "autres";

const FILTRES: { valeur: Filtre; libelle: string; statuts: Statut[] | null }[] = [
  { valeur: "toutes", libelle: "Toutes les demandes", statuts: null },
  { valeur: "attente", libelle: "En attente", statuts: ["en_attente_chef", "en_attente_rh"] },
  { valeur: "validees", libelle: "Validées", statuts: ["validee"] },
  { valeur: "refusees", libelle: "Refusées", statuts: ["refusee"] },
  { valeur: "autres", libelle: "Annulées ou interrompues", statuts: ["annulee", "interrompue"] },
];

export default function PageMesDemandes() {
  const { donnees, erreur, chargement, recharger } = useRequete(api.mesDemandes);
  const [filtre, setFiltre] = useState<Filtre>("toutes");
  const [idSelection, setIdSelection] = useState<number | null>(null);

  const statutsFiltres = FILTRES.find((f) => f.valeur === filtre)?.statuts ?? null;
  const visibles = (donnees ?? []).filter((d) => !statutsFiltres || statutsFiltres.includes(d.statut));
  // On retrouve la demande par son identifiant : après un rechargement, le détail est à jour.
  const selection = donnees?.find((d) => d.id === idSelection) ?? null;

  return (
    <>
      <EntetePage
        titre="Mes demandes"
        description="Suivez vos demandes, consultez leur historique ou annulez-les."
        actions={
          <Link href="/nouvelle-demande" className="btn-primaire">
            Nouvelle demande
          </Link>
        }
      />

      {chargement && <Chargement />}
      {erreur && <BandeauErreur message={erreur} surReessayer={recharger} />}

      {donnees && donnees.length === 0 && (
        <EtatVide
          titre="Aucune demande"
          texte="Vous n’avez encore déposé aucune demande de congé."
          action={
            <Link href="/nouvelle-demande" className="btn-primaire">
              Déposer une demande
            </Link>
          }
        />
      )}

      {donnees && donnees.length > 0 && (
        <>
          <div className="mb-4 max-w-xs">
            <label htmlFor="filtre" className="etiquette">
              Afficher
            </label>
            <select
              id="filtre"
              value={filtre}
              onChange={(e) => setFiltre(e.target.value as Filtre)}
              className="champ"
            >
              {FILTRES.map((f) => (
                <option key={f.valeur} value={f.valeur}>
                  {f.libelle}
                </option>
              ))}
            </select>
          </div>
          {visibles.length === 0 ? (
            <EtatVide titre="Aucun résultat" texte="Aucune demande ne correspond à ce filtre." />
          ) : (
            <TableDemandes demandes={visibles} onSelect={(d) => setIdSelection(d.id)} />
          )}
        </>
      )}

      {selection && (
        <DetailDemande
          demande={selection}
          onFermer={() => setIdSelection(null)}
          surChangement={recharger}
        />
      )}
    </>
  );
}