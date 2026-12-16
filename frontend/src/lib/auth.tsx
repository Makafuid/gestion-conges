"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, definirSurSessionExpiree, enregistrerJeton, lireJeton } from "@/lib/api";
import type { Utilisateur } from "@/lib/types";

interface ContexteAuth {
  utilisateur: Utilisateur | null;
  /** Vrai tant qu'on vérifie si une session existe déjà (au chargement de la page). */
  chargement: boolean;
  connecter: (email: string, motDePasse: string) => Promise<void>;
  deconnecter: () => void;
}

const Contexte = createContext<ContexteAuth | null>(null);

/** Retrouve la session après un rechargement : le jeton stocké est revalidé par l'API.
 *  L'utilisateur est relu côté serveur, donc un changement de rôle s'applique tout de suite. */
async function restaurerSession(): Promise<Utilisateur | null> {
  if (!lireJeton()) return null;
  try {
    return await api.moi();
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null);
  const [chargement, setChargement] = useState(true);

  useEffect(() => {
    let actif = true;
    restaurerSession().then((profil) => {
      if (actif) {
        setUtilisateur(profil);
        setChargement(false);
      }
    });
    // Une réponse 401 en cours d'utilisation (jeton expiré) déconnecte l'utilisateur.
    definirSurSessionExpiree(() => setUtilisateur(null));
    return () => {
      actif = false;
      definirSurSessionExpiree(null);
    };
  }, []);

  const connecter = useCallback(async (email: string, motDePasse: string) => {
    const reponse = await api.connexion(email.trim(), motDePasse);
    enregistrerJeton(reponse.access_token);
    setUtilisateur(reponse.utilisateur);
  }, []);

  const deconnecter = useCallback(() => {
    enregistrerJeton(null);
    setUtilisateur(null);
  }, []);

  const valeur = useMemo(
    () => ({ utilisateur, chargement, connecter, deconnecter }),
    [utilisateur, chargement, connecter, deconnecter],
  );

  return <Contexte.Provider value={valeur}>{children}</Contexte.Provider>;
}

export function useAuth(): ContexteAuth {
  const contexte = useContext(Contexte);
  if (!contexte) {
    throw new Error("useAuth doit être utilisé à l’intérieur de <AuthProvider>.");
  }
  return contexte;
}