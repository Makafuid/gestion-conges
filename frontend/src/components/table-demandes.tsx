"use client";

import { StatutBadge } from "@/components/badges";
import {
  aujourdhuiIso,
  formaterJours,
  formaterPeriode,
  libelleType,
  statutAffiche,
} from "@/lib/format";
import type { Demande } from "@/lib/types";

/** Tableau de demandes, réutilisé par tous les écrans. Le bouton d'action ouvre le détail. */
export function TableDemandes({
  demandes,
  afficherAgent = false,
  libelleAction = "Détails",
  onSelect,
}: {
  demandes: Demande[];
  afficherAgent?: boolean;
  libelleAction?: string;
  onSelect: (demande: Demande) => void;
}) {
  const aujourdhui = aujourdhuiIso();
  const enTete = "px-4 py-3 font-semibold";

  return (
    <div className="carte overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[42rem] text-left text-sm">
          <thead className="border-b border-ligne bg-fond text-xs uppercase tracking-wide text-encre-douce">
            <tr>
              {afficherAgent && (
                <th scope="col" className={enTete}>
                  Agent
                </th>
              )}
              <th scope="col" className={enTete}>
                Type
              </th>
              <th scope="col" className={enTete}>
                Période
              </th>
              <th scope="col" className={enTete}>
                Durée
              </th>
              <th scope="col" className={enTete}>
                Statut
              </th>
              <th scope="col" className={enTete}>
                <span className="sr-only">Action</span>
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-ligne">
            {demandes.map((demande) => (
              <tr key={demande.id} className="align-top transition-colors hover:bg-fond/60">
                {afficherAgent && (
                  <td className="px-4 py-3 font-medium">{demande.demandeur.nom_complet}</td>
                )}
                <td className="px-4 py-3">{libelleType(demande.type)}</td>
                <td className="px-4 py-3">{formaterPeriode(demande)}</td>
                <td className="whitespace-nowrap px-4 py-3">{formaterJours(demande.nb_jours)}</td>
                <td className="px-4 py-3">
                  <StatutBadge statut={statutAffiche(demande, aujourdhui)} />
                </td>
                <td className="px-4 py-3 text-right">
                  <button
                    type="button"
                    onClick={() => onSelect(demande)}
                    className="rounded-md border border-ligne px-3 py-1.5 text-xs font-semibold transition-colors hover:bg-fond"
                  >
                    {libelleAction}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}