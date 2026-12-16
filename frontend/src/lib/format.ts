/** Formatage des dates, durées et libellés. Les dates de l'API sont au format AAAA-MM-JJ.
 *  On évite new Date("AAAA-MM-JJ") (interprété en UTC, il décale parfois d'un jour). */
import type { ActionHistorique, Demande, Statut, TypeConge } from "@/lib/types";

/** Statut à l'écran : les états stockés, plus « en cours » et « terminée » déduits des dates. */
export type StatutAffiche = Statut | "en_cours" | "terminee";

function composer(annee: number, mois: number, jour: number): string {
  return `${annee}-${String(mois).padStart(2, "0")}-${String(jour).padStart(2, "0")}`;
}

function depuisIso(iso: string): Date {
  const [annee, mois, jour] = iso.split("-").map(Number);
  return new Date(annee, mois - 1, jour);
}

export function versIso(date: Date): string {
  return composer(date.getFullYear(), date.getMonth() + 1, date.getDate());
}

export function aujourdhuiIso(): string {
  return versIso(new Date());
}

export function ajouterJours(iso: string, nombre: number): string {
  const date = depuisIso(iso);
  date.setDate(date.getDate() + nombre);
  return versIso(date);
}

export function formaterDate(iso: string): string {
  return depuisIso(iso).toLocaleDateString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/** Horodatage de l'API (UTC). Sans indication de fuseau, on le lit comme de l'UTC. */
export function formaterDateHeure(iso: string): string {
  const brut = /(Z|[+-]\d{2}:?\d{2})$/.test(iso) ? iso : `${iso}Z`;
  return new Date(brut).toLocaleString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formaterJours(nombre: number): string {
  return `${nombre.toLocaleString("fr-FR", { maximumFractionDigits: 1 })} j`;
}

const TYPES: Record<TypeConge, string> = {
  annuel: "Congé annuel",
  exceptionnel: "Permission exceptionnelle",
};

export function libelleType(type: TypeConge): string {
  return TYPES[type];
}

const ACTIONS: Record<ActionHistorique, string> = {
  soumise: "Demande déposée",
  validee_chef: "Validée par le chef de service",
  refusee_chef: "Refusée par le chef de service",
  approuvee_rh: "Approuvée par la RH",
  refusee_rh: "Refusée par la RH",
  annulee: "Annulée par l’agent",
  interrompue: "Congé interrompu par la RH",
};

export function libelleAction(action: ActionHistorique): string {
  return ACTIONS[action];
}

type Periodes = Pick<Demande, "date_debut" | "date_fin" | "periode_debut" | "periode_fin">;

/** « du 8 juin 2026 au 12 juin 2026 », avec la mention des demi-journées. */
export function formaterPeriode(demande: Periodes): string {
  if (demande.date_debut === demande.date_fin) {
    let demi = "";
    if (demande.periode_debut === demande.periode_fin) {
      demi = demande.periode_debut === "matin" ? " (matin)" : " (après-midi)";
    }
    return formaterDate(demande.date_debut) + demi;
  }
  const debut =
    formaterDate(demande.date_debut) + (demande.periode_debut === "apres_midi" ? " (après-midi)" : "");
  const fin = formaterDate(demande.date_fin) + (demande.periode_fin === "matin" ? " (matin)" : "");
  return `du ${debut} au ${fin}`;
}

/** Statut affiché : un congé validé devient « en cours » puis « terminé » selon la date. */
export function statutAffiche(demande: Demande, aujourdhui: string): StatutAffiche {
  if (demande.statut === "validee") {
    if (demande.date_fin < aujourdhui) return "terminee";
    if (demande.date_debut <= aujourdhui) return "en_cours";
  }
  return demande.statut;
}

/** Dernier jour d'absence : la veille du retour anticipé si le congé a été interrompu. */
export function dernierJourAbsence(demande: Demande): string {
  if (demande.statut === "interrompue" && demande.date_retour_anticipe) {
    return ajouterJours(demande.date_retour_anticipe, -1);
  }
  return demande.date_fin;
}