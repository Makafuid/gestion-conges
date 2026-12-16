/** Client HTTP de l'API : jeton, en-têtes, erreurs lisibles et session expirée. */
import type { ConnexionReponse, Utilisateur } from "@/lib/types";

export const URL_API = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);

const CLE_JETON = "conges.jeton";

/** Erreur renvoyée par l'API, avec un message déjà lisible par l'utilisateur. */
export class ErreurApi extends Error {
  readonly statut: number;

  constructor(statut: number, message: string) {
    super(message);
    this.name = "ErreurApi";
    this.statut = statut;
  }
}

// --- Jeton d'accès -----------------------------------------------------------
// Stocké dans localStorage : il survit au rechargement de la page. Les accès sont
// protégés par try/catch car le stockage peut être indisponible (navigation privée).

export function lireJeton(): string | null {
  try {
    return window.localStorage.getItem(CLE_JETON);
  } catch {
    return null;
  }
}

export function enregistrerJeton(jeton: string | null): void {
  try {
    if (jeton) {
      window.localStorage.setItem(CLE_JETON, jeton);
    } else {
      window.localStorage.removeItem(CLE_JETON);
    }
  } catch {
    // Stockage indisponible : la session ne survivra pas au rechargement, sans plus.
  }
}

// --- Session expirée ---------------------------------------------------------
// Quand l'API répond 401 à une requête authentifiée, on prévient le fournisseur
// d'authentification, qui efface l'utilisateur et renvoie vers la connexion.

let surSessionExpiree: (() => void) | null = null;

export function definirSurSessionExpiree(fonction: (() => void) | null): void {
  surSessionExpiree = fonction;
}

// --- Requêtes ----------------------------------------------------------------

interface Options {
  methode?: "GET" | "POST";
  corps?: unknown;
  parametres?: Record<string, string | number | undefined>;
  /** Faux uniquement pour la connexion, qui n'a pas encore de jeton. */
  authentifie?: boolean;
}

/** Les erreurs de règle de gestion arrivent en {"detail": "message"} ; les erreurs de
 *  format de FastAPI arrivent en {"detail": [...]} : on les ramène à un texte français. */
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

/** Fonctions typées, une par route utilisée par l'interface. */
export const api = {
  connexion: (email: string, motDePasse: string) =>
    appelerApi<ConnexionReponse>("/auth/connexion", {
      methode: "POST",
      corps: { email, mot_de_passe: motDePasse },
      authentifie: false,
    }),

  moi: () => appelerApi<Utilisateur>("/auth/moi"),
};