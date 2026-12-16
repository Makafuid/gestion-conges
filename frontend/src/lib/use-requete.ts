import { useCallback, useEffect, useState } from "react";
import { messageErreur } from "@/lib/api";

/** Charge des données depuis l'API et expose l'état de la requête.
 *
 *  `fonction` doit avoir une identité stable : une fonction de l'objet `api` (api.mesDemandes)
 *  ou une fonction enveloppée dans useCallback. Pour recharger, appeler `recharger()`. */
export function useRequete<T>(fonction: () => Promise<T>) {
  const [donnees, setDonnees] = useState<T | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [chargement, setChargement] = useState(true);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    // `actif` évite de mettre à jour un composant démonté ou une requête dépassée.
    let actif = true;
    fonction().then(
      (resultat) => {
        if (!actif) return;
        setDonnees(resultat);
        setErreur(null);
        setChargement(false);
      },
      (e) => {
        if (!actif) return;
        setErreur(messageErreur(e));
        setChargement(false);
      },
    );
    return () => {
      actif = false;
    };
  }, [fonction, version]);

  const recharger = useCallback(() => setVersion((v) => v + 1), []);
  return { donnees, erreur, chargement, recharger };
}