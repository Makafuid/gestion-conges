"use client";

import { useCallback, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { DetailDemande } from "@/components/detail-demande";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur, Chargement, EtatVide } from "@/components/retours";
import { TableDemandes } from "@/components/table-demandes";
import { api } from "@/lib/api";
import { dernierJourAbsence, versIso } from "@/lib/format";
import type { Demande } from "@/lib/types";
import { useRequete } from "@/lib/use-requete";

const LETTRES_JOURS = ["D", "L", "M", "M", "J", "V", "S"];

type EtatJour = "valide" | "attente" | null;

/** Grille du mois : une ligne par agent, une colonne par jour.
 *  Vert = absence validée, jaune = demande en attente. La dernière ligne compte les
 *  absents validés de chaque jour : c'est ce chiffre que borne la règle des 50 %. */
function GrillePlanning({ demandes, annee, mois }: { demandes: Demande[]; annee: number; mois: number }) {
  const nbJours = new Date(annee, mois + 1, 0).getDate();
  const jours = Array.from({ length: nbJours }, (_, i) => i + 1);
  const jourSemaine = (jour: number) => new Date(annee, mois, jour).getDay();
  const estWeekEnd = (jour: number) => jourSemaine(jour) === 0 || jourSemaine(jour) === 6;

  // Regroupement des demandes par agent.
  const parAgent = new Map<number, { nom: string; demandes: Demande[] }>();
  for (const demande of demandes) {
    const entree = parAgent.get(demande.demandeur.id) ?? {
      nom: demande.demandeur.nom_complet,
      demandes: [],
    };
    entree.demandes.push(demande);
    parAgent.set(demande.demandeur.id, entree);
  }
  const lignes = [...parAgent.values()].sort((a, b) => a.nom.localeCompare(b.nom, "fr"));

  function etatDuJour(agent: { demandes: Demande[] }, jour: number): EtatJour {
    const iso = versIso(new Date(annee, mois, jour));
    let etat: EtatJour = null;
    for (const d of agent.demandes) {
      if (iso >= d.date_debut && iso <= dernierJourAbsence(d)) {
        if (d.statut === "validee" || d.statut === "interrompue") return "valide";
        etat = "attente";
      }
    }
    return etat;
  }

  const absentsParJour = jours.map((jour) =>
    estWeekEnd(jour) ? 0 : lignes.filter((l) => etatDuJour(l, jour) === "valide").length,
  );

  return (
    <div className="carte overflow-x-auto">
      <table className="w-full border-collapse text-xs">
        <caption className="sr-only">Absences du mois, par agent et par jour</caption>
        <thead>
          <tr>
            <th scope="col" className="sticky left-0 z-10 min-w-44 border-b border-ligne bg-white px-3 py-2 text-left font-semibold">
              Agent
            </th>
            {jours.map((jour) => (
              <th
                key={jour}
                scope="col"
                className={`min-w-7 border-b border-ligne px-0.5 py-1 text-center font-medium ${
                  estWeekEnd(jour) ? "bg-gris-clair text-encre-douce" : ""
                }`}
              >
                <span className="block text-[10px]">{LETTRES_JOURS[jourSemaine(jour)]}</span>
                <span className="block font-semibold">{jour}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lignes.map((agent) => (
            <tr key={agent.nom}>
              <th scope="row" className="sticky left-0 z-10 border-b border-ligne bg-white px-3 py-2 text-left font-medium">
                {agent.nom}
              </th>
              {jours.map((jour) => {
                const etat = estWeekEnd(jour) ? null : etatDuJour(agent, jour);
                const fond = estWeekEnd(jour)
                  ? "bg-gris-clair"
                  : etat === "valide"
                    ? "bg-vert"
                    : etat === "attente"
                      ? "bg-jaune"
                      : "";
                return (
                  <td key={jour} className={`h-8 border-b border-l border-ligne p-0 ${fond}`}>
                    {etat && (
                      <span className="sr-only">
                        {etat === "valide" ? "Absent" : "Demande en attente"}, le {jour}
                      </span>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" className="sticky left-0 z-10 bg-fond px-3 py-2 text-left font-semibold">
              Absents validés
            </th>
            {absentsParJour.map((nombre, i) => (
              <td key={jours[i]} className="border-l border-ligne bg-fond py-2 text-center font-semibold">
                {nombre > 0 ? nombre : ""}
              </td>
            ))}
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

/** Contenu d'un mois. Le composant est recréé à chaque changement de mois (voir `key`),
 *  ce qui réaffiche l'indicateur de chargement. */
function ContenuPlanning({ annee, mois }: { annee: number; mois: number }) {
  const debut = versIso(new Date(annee, mois, 1));
  const fin = versIso(new Date(annee, mois + 1, 0));
  const charger = useCallback(() => api.planning(debut, fin), [debut, fin]);
  const { donnees, erreur, chargement, recharger } = useRequete(charger);
  const [idSelection, setIdSelection] = useState<number | null>(null);
  const selection = donnees?.find((d) => d.id === idSelection) ?? null;

  return (
    <>
      {chargement && <Chargement />}
      {erreur && <BandeauErreur message={erreur} surReessayer={recharger} />}

      {donnees && donnees.length === 0 && (
        <EtatVide titre="Aucune absence" texte="Aucune absence n’est prévue ou demandée ce mois-ci." />
      )}

      {donnees && donnees.length > 0 && (
        <div className="space-y-6">
          <GrillePlanning demandes={donnees} annee={annee} mois={mois} />

          <ul className="flex flex-wrap gap-x-6 gap-y-2 text-xs text-encre-douce">
            <li className="flex items-center gap-2">
              <span className="size-3 rounded-sm bg-vert" aria-hidden="true" />
              Absence validée
            </li>
            <li className="flex items-center gap-2">
              <span className="size-3 rounded-sm bg-jaune" aria-hidden="true" />
              Demande en attente
            </li>
            <li className="flex items-center gap-2">
              <span className="size-3 rounded-sm bg-gris-clair" aria-hidden="true" />
              Week-end
            </li>
          </ul>

          <section aria-labelledby="titre-liste">
            <h2 id="titre-liste" className="mb-3 text-base font-semibold">
              Détail des absences
            </h2>
            <TableDemandes demandes={donnees} afficherAgent onSelect={(d) => setIdSelection(d.id)} />
          </section>
        </div>
      )}

      {selection && <DetailDemande demande={selection} onFermer={() => setIdSelection(null)} />}
    </>
  );
}

export default function PagePlanning() {
  const maintenant = new Date();
  const [periode, setPeriode] = useState({ annee: maintenant.getFullYear(), mois: maintenant.getMonth() });

  function decaler(delta: number) {
    setPeriode((courante) => {
      const date = new Date(courante.annee, courante.mois + delta, 1);
      return { annee: date.getFullYear(), mois: date.getMonth() };
    });
  }

  const libelleMois = new Date(periode.annee, periode.mois, 1).toLocaleDateString("fr-FR", {
    month: "long",
    year: "numeric",
  });

  return (
    <>
      <EntetePage
        titre="Planning des absences"
        description="Absences demandées et validées du service (tous les services pour la RH)."
        actions={
          <div className="flex items-center gap-2">
            <button type="button" onClick={() => decaler(-1)} aria-label="Mois précédent" className="btn-secondaire px-3">
              <ChevronLeft className="size-4" aria-hidden="true" />
            </button>
            <span aria-live="polite" className="min-w-36 text-center text-sm font-semibold capitalize">
              {libelleMois}
            </span>
            <button type="button" onClick={() => decaler(1)} aria-label="Mois suivant" className="btn-secondaire px-3">
              <ChevronRight className="size-4" aria-hidden="true" />
            </button>
          </div>
        }
      />
      <ContenuPlanning key={`${periode.annee}-${periode.mois}`} annee={periode.annee} mois={periode.mois} />
    </>
  );
}