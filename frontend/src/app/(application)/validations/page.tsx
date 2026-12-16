"use client";

import { useState } from "react";
import { DetailDemande } from "@/components/detail-demande";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur, BandeauSucces, Chargement, EtatVide } from "@/components/retours";
import { TableDemandes } from "@/components/table-demandes";
import { api, messageErreur } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Demande } from "@/lib/types";
import { useRequete } from "@/lib/use-requete";

/** Décision sur une demande : approbation, ou refus avec motif obligatoire. */
function FormulaireDecision({ demande, surDecision }: { demande: Demande; surDecision: () => void }) {
  const [commentaire, setCommentaire] = useState("");
  const [envoi, setEnvoi] = useState<"approuver" | "refuser" | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);

  const etape =
    demande.statut === "en_attente_chef"
      ? "Validation du chef de service"
      : "Accord final de la RH";

  async function decider(approuver: boolean) {
    // Le refus doit être motivé : on le vérifie ici pour répondre tout de suite ;
    // le backend applique la même règle.
    if (!approuver && commentaire.trim() === "") {
      setErreur("Un refus doit être motivé : saisissez le motif.");
      return;
    }
    setErreur(null);
    setEnvoi(approuver ? "approuver" : "refuser");
    try {
      await api.decider(demande.id, approuver, commentaire.trim() || null);
      surDecision();
    } catch (e) {
      setErreur(messageErreur(e));
      setEnvoi(null);
    }
  }

  return (
    <div>
      <h3 className="text-sm font-semibold">Votre décision</h3>
      <p className="mt-1 text-xs text-encre-douce">Étape : {etape}</p>
      <label htmlFor="commentaire" className="etiquette mt-4">
        Commentaire <span className="font-normal text-encre-douce">(obligatoire en cas de refus)</span>
      </label>
      <textarea
        id="commentaire"
        rows={3}
        maxLength={500}
        value={commentaire}
        onChange={(e) => setCommentaire(e.target.value)}
        className="champ"
      />
      {erreur && (
        <div className="mt-3">
          <BandeauErreur message={erreur} />
        </div>
      )}
      <div className="mt-4 flex flex-wrap gap-3">
        <button type="button" onClick={() => decider(true)} disabled={envoi !== null} className="btn-primaire">
          {envoi === "approuver" ? "Enregistrement…" : "Approuver"}
        </button>
        <button type="button" onClick={() => decider(false)} disabled={envoi !== null} className="btn-danger">
          {envoi === "refuser" ? "Enregistrement…" : "Refuser"}
        </button>
      </div>
    </div>
  );
}

export default function PageValidations() {
  const { utilisateur } = useAuth();
  const { donnees, erreur, chargement, recharger } = useRequete(api.validations);
  const [idSelection, setIdSelection] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const selection = donnees?.find((d) => d.id === idSelection) ?? null;
  const description =
    utilisateur?.role === "gestionnaire_rh"
      ? "Demandes validées par les chefs de service, en attente de votre accord final."
      : "Demandes des agents de votre service, en attente de votre validation.";

  return (
    <>
      <EntetePage titre="Validations" description={description} />

      {message && <BandeauSucces message={message} />}
      {chargement && <Chargement />}
      {erreur && <BandeauErreur message={erreur} surReessayer={recharger} />}

      {donnees && donnees.length === 0 && (
        <EtatVide titre="Aucune demande à traiter" texte="Les nouvelles demandes apparaîtront ici." />
      )}
      {donnees && donnees.length > 0 && (
        <TableDemandes
          demandes={donnees}
          afficherAgent
          libelleAction="Examiner"
          onSelect={(d) => {
            setMessage(null);
            setIdSelection(d.id);
          }}
        />
      )}

      {selection && (
        <DetailDemande demande={selection} onFermer={() => setIdSelection(null)}>
          <FormulaireDecision
            demande={selection}
            surDecision={() => {
              setIdSelection(null);
              setMessage("Décision enregistrée.");
              recharger();
            }}
          />
        </DetailDemande>
      )}
    </>
  );
}