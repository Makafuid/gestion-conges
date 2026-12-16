/** Types TypeScript qui reflètent les réponses de l'API (voir backend/app/schemas). */

export type Role = "agent" | "chef_service" | "gestionnaire_rh";

export type Statut =
  | "en_attente_chef"
  | "en_attente_rh"
  | "validee"
  | "refusee"
  | "annulee"
  | "interrompue";

export type TypeConge = "annuel" | "exceptionnel";
export type Periode = "matin" | "apres_midi";

export type ActionHistorique =
  | "soumise"
  | "validee_chef"
  | "refusee_chef"
  | "approuvee_rh"
  | "refusee_rh"
  | "annulee"
  | "interrompue";

export interface Service {
  id: number;
  nom: string;
}

export interface Utilisateur {
  id: number;
  email: string;
  nom_complet: string;
  role: Role;
  service: Service;
  /** Vrai si l'utilisateur est l'intérimaire de son service aujourd'hui. */
  interim_actif: boolean;
}

export interface UtilisateurResume {
  id: number;
  nom_complet: string;
  role: Role;
}

export interface ConnexionReponse {
  access_token: string;
  token_type: string;
  utilisateur: Utilisateur;
}

export interface EntreeHistorique {
  id: number;
  action: ActionHistorique;
  nouveau_statut: Statut;
  commentaire: string | null;
  date_action: string;
  acteur: UtilisateurResume;
}

export interface Demande {
  id: number;
  type: TypeConge;
  date_debut: string; // format AAAA-MM-JJ
  periode_debut: Periode;
  date_fin: string;
  periode_fin: Periode;
  nb_demi_journees: number;
  nb_jours: number;
  motif: string | null;
  statut: Statut;
  date_retour_anticipe: string | null;
  demi_journees_prises: number | null;
  jours_pris: number | null;
  cree_le: string;
  demandeur: UtilisateurResume;
  historique: EntreeHistorique[];
}

/** Solde exprimé en jours (les demi-journées donnent des .5). */
export interface Solde {
  annee: number;
  report: number;
  report_consomme: number;
  report_restant: number;
  dotation_annuelle: number;
  dotation_consommee: number;
  dotation_restante: number;
  en_attente: number;
  permission_consommee: number;
  permission_restante: number;
  plafond_permission: number;
  disponible: number;
}

export interface Duree {
  nb_demi_journees: number;
  nb_jours: number;
}

export interface Interim {
  id: number;
  date_debut: string;
  date_fin: string;
  interimaire: UtilisateurResume;
  designe_par: UtilisateurResume;
}