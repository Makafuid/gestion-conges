/** Client HTTP de l'API : jeton, en-têtes, erreurs lisibles et session expirée. */
import type {
  ConnexionReponse,
  Demande,
  Duree,
  Interim,
  Periode,
  Solde,
  TypeConge,
  Utilisateur,
  UtilisateurResume,
} from "@/lib/types";

export const URL_API = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);

const CLE_JETON = "conges.jeton";

export class ErreurApi extends Error {
  readonly statut: number;

  constructor(statut: number, message: string) {
    super(message);
    this.name = "ErreurApi";
    this.statut = statut;
  }
}

/** Message lisible pour n'importe quelle erreur attrapée dans un composant. */
export function messageErreur(erreur: unknown): string {
  return erreur instanceof ErreurApi ? erreur.message : "Une erreur inattendue est survenue.";
}

export function lireJeton(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(CLE_JETON);
  } catch {
    return null;
  }
}

export function enregistrerJeton(jeton: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (jeton) {
      window.localStorage.setItem(CLE_JETON, jeton);
    } else {
      window.localStorage.removeItem(CLE_JETON);
    }
  } catch {
    // Une navigation privée peut bloquer le stockage local.
  }
}

let surSessionExpiree: (() => void) | null = null;

export function definirSurSessionExpiree(fonction: (() => void) | null): void {
  surSessionExpiree = fonction;
}

interface Options {
  methode?: "GET" | "POST";
  corps?: unknown;
  parametres?: Record<string, string | number | undefined>;
  authentifie?: boolean;
}

function extraireMessage(corps: unknown, statut: number): string {
  if (corps && typeof corps === "object" && "detail" in corps) {
    const detail = (corps as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return "Les informations saisies sont invalides. Vérifiez les champs du formulaire.";
    }
  }
  if (statut >= 500) return "Le serveur a rencontré une erreur. Réessayez dans un instant.";
  return "La requête a échoué.";
}

export async function appelerApi<T>(chemin: string, options: Options = {}): Promise<T> {
  const { methode = "GET", corps, parametres, authentifie = true } = options;

  const url = new URL(`${URL_API}${chemin}`);
  for (const [cle, valeur] of Object.entries(parametres ?? {})) {
    if (valeur !== undefined) url.searchParams.set(cle, String(valeur));
  }

  const entetes: Record<string, string> = {};
  if (corps !== undefined) entetes["Content-Type"] = "application/json";
  const jeton = authentifie ? lireJeton() : null;
  if (jeton) entetes["Authorization"] = `Bearer ${jeton}`;

  let reponse: Response;
  try {
    reponse = await fetch(url, {
      method: methode,
      headers: entetes,
      body: corps === undefined ? undefined : JSON.stringify(corps),
    });
  } catch {
    throw new ErreurApi(
      0,
      "Impossible de joindre le serveur. Vérifiez que l’API est lancée (python run.py).",
    );
  }

  let donnees: unknown = null;
  try {
    donnees = await reponse.json();
  } catch {
    // Corps vide ou non JSON : on s'en tient au code de statut.
  }

  if (!reponse.ok) {
    if (reponse.status === 401 && authentifie) {
      enregistrerJeton(null);
      surSessionExpiree?.();
    }
    throw new ErreurApi(reponse.status, extraireMessage(donnees, reponse.status));
  }
  return donnees as T;
}

export interface DonneesDemande {
  type: TypeConge;
  date_debut: string;
  periode_debut: Periode;
  date_fin: string;
  periode_fin: Periode;
  motif: string | null;
}

export const api = {
  connexion: (email: string, motDePasse: string) =>
    appelerApi<ConnexionReponse>("/auth/connexion", {
      methode: "POST",
      corps: { email, mot_de_passe: motDePasse },
      authentifie: false,
    }),

  moi: () => appelerApi<Utilisateur>("/auth/moi"),

  solde: () => appelerApi<Solde>("/solde"),

  mesDemandes: () => appelerApi<Demande[]>("/demandes/mes"),

  duree: (p: {
    date_debut: string;
    date_fin: string;
    periode_debut: Periode;
    periode_fin: Periode;
  }) => appelerApi<Duree>("/demandes/duree", { parametres: { ...p } }),

  creerDemande: (donnees: DonneesDemande) =>
    appelerApi<Demande>("/demandes", { methode: "POST", corps: donnees }),

  annuler: (id: number) =>
    appelerApi<Demande>(`/demandes/${id}/annuler`, { methode: "POST" }),

  decider: (id: number, approuver: boolean, commentaire: string | null) =>
    appelerApi<Demande>(`/demandes/${id}/decision`, {
      methode: "POST",
      corps: { approuver, commentaire },
    }),

  interrompre: (id: number, dateRetour: string, commentaire: string | null) =>
    appelerApi<Demande>(`/demandes/${id}/interruption`, {
      methode: "POST",
      corps: { date_retour: dateRetour, commentaire },
    }),

  validations: () => appelerApi<Demande[]>("/validations"),

  planning: (debut: string, fin: string) =>
    appelerApi<Demande[]>("/planning", { parametres: { debut, fin } }),

  congesEnCours: () => appelerApi<Demande[]>("/rh/conges-en-cours"),

  agentsDuService: () => appelerApi<UtilisateurResume[]>("/service/agents"),

  interims: () => appelerApi<Interim[]>("/service/interims"),

  designerInterim: (interimaireId: number, dateDebut: string, dateFin: string) =>
    appelerApi<Interim>("/service/interims", {
      methode: "POST",
      corps: { interimaire_id: interimaireId, date_debut: dateDebut, date_fin: dateFin },
    }),
};
