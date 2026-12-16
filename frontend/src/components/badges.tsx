import type { StatutAffiche } from "@/lib/format";
import { libelleRole } from "@/lib/libelles";
import type { Role } from "@/lib/types";

const BASE =
  "inline-flex items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-semibold";

// Un statut = un libellé + des couleurs. « En cours » et « Terminée » ne sont pas
// stockés en base : ils sont déduits des dates d'une demande validée (voir format.ts).
const STATUTS: Record<StatutAffiche, { libelle: string; classes: string }> = {
  en_attente_chef: {
    libelle: "En attente du chef",
    classes: "border-jaune bg-jaune-clair text-jaune-texte",
  },
  en_attente_rh: {
    libelle: "En attente RH",
    classes: "border-orange/60 bg-orange-clair text-orange-texte",
  },
  validee: { libelle: "Validée", classes: "border-vert/40 bg-vert-clair text-vert-fonce" },
  en_cours: { libelle: "En cours", classes: "border-vert bg-vert text-white" },
  terminee: { libelle: "Terminée", classes: "border-vert/40 bg-white text-vert-fonce" },
  refusee: { libelle: "Refusée", classes: "border-rouge/40 bg-rouge-clair text-rouge-fonce" },
  annulee: { libelle: "Annulée", classes: "border-gris-texte/30 bg-gris-clair text-gris-texte" },
  interrompue: { libelle: "Interrompue", classes: "border-gris-fonce bg-gris-fonce text-white" },
};

/** Badge de statut d'une demande : texte seul, couleur selon l'état. */
export function StatutBadge({ statut }: { statut: StatutAffiche }) {
  const { libelle, classes } = STATUTS[statut];
  return <span className={`${BASE} ${classes}`}>{libelle}</span>;
}

const ROLES: Record<Role, string> = {
  agent: "border-gris-texte/30 bg-gris-clair text-gris-texte",
  chef_service: "border-vert/40 bg-vert-clair text-vert-fonce",
  gestionnaire_rh: "border-vert-fonce bg-vert text-white",
};

/** Badge du rôle d'un utilisateur. */
export function RoleBadge({ role }: { role: Role }) {
  return <span className={`${BASE} ${ROLES[role]}`}>{libelleRole(role)}</span>;
}

/** Badge d'un intérim : en cours aujourd'hui, ou à venir. */
export function EtatInterimBadge({ enCours }: { enCours: boolean }) {
  const classes = enCours
    ? "border-vert bg-vert text-white"
    : "border-jaune bg-jaune-clair text-jaune-texte";
  return <span className={`${BASE} ${classes}`}>{enCours ? "En cours" : "À venir"}</span>;
}