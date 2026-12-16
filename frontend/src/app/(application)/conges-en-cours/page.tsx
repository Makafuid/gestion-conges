"use client";

import { useState, type FormEvent } from "react";
import { DetailDemande } from "@/components/detail-demande";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur, BandeauSucces, Chargement, EtatVide } from "@/components/retours";
import { TableDemandes } from "@/components/table-demandes";
import { api, messageErreur } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ajouterJours, aujourdhuiIso } from "@/lib/format";
import type { Demande } from "@/lib/types";
import { useRequete } from "@/lib/use-requete";

/** Enregistre le retour anticipé d'un agent : seuls les jours avant la reprise sont décomptés. */
function FormulaireInterruption({ demande, surInterruption }: { demande: Demande; surInterruption: () => void }) {
  const { utilisateur } = useAuth();
  const [dateRetour, setDateRetour] = useState("");
  const [commentaire, setCommentaire] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);

  // Règles du backend : le retour est après le premier jour, au plus tard le dernier jour, pas dans le passé.
  const aujourdhui = aujourdhuiIso();
  const lendemainDuDebut = ajouterJours(demande.date_debut, 1);
  const minimum = lendemainDuDebut > aujourdhui ? lendemainDuDebut : aujourdhui;

  if (utilisateur?.id === demande.demandeur.id) {
    return (
      <p className="text-sm text-encre-douce">
        Vous ne pouvez pas interrompre votre propre congé : un autre gestionnaire RH doit s’en charger.
      </p>
    );
  }

  async function interrompre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault();
    setErreur(null);
    setEnvoi(true);
    try {
      await api.interrompre(demande.id, dateRetour, commentaire.trim() || null);
      surInterruption();
    } catch (e) {
      setErreur(messageErreur(e));
      setEnvoi(false);
    }
  }

  return (
    <form onSubmit={interrompre}>
      <h3 className="text-sm font-semibold">Retour anticipé</h3>
      <p className="mt-1 text-xs text-encre-douce">
        La date de retour est le premier jour de reprise (le matin). Les jours qui la précèdent sont décomptés,
        les suivants sont restitués à l’agent.
      </p>
      <label htmlFor="date-retour" className="etiquette mt-4">
        Date de retour
      </label>
      <input
        id="date-retour"
        type="date"
        required
        min={minimum}
        max={demande.date_fin}
        value={dateRetour}
        onChange={(e) => setDateRetour(e.target.value)}
        className="champ"
      />
      <label htmlFor="commentaire-retour" className="etiquette mt-4">
        Commentaire <span className="font-normal text-encre-douce">(facultatif)</span>
      </label>
      <textarea
        id="commentaire-retour"
        rows={2}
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
      <button type="submit" disabled={envoi} className="btn-primaire mt-4">
        {envoi ? "Enregistrement…" : "Interrompre le congé"}
      </button>
    </form>
  );
}

export default function PageCongesEnCours() {
  const { donnees, erreur, chargement, recharger } = useRequete(api.congesEnCours);
  const [idSelection, setIdSelection] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const selection = donnees?.find((d) => d.id === idSelection) ?? null;

  return (
    <>
      <EntetePage
        titre="Congés en cours"
        description="Congés validés actuellement en cours. Enregistrez ici le retour anticipé d’un agent."
      />

      {message && <BandeauSucces message={message} />}
      {chargement && <Chargement />}
      {erreur && <BandeauErreur message={erreur} surReessayer={recharger} />}

      {donnees && donnees.length === 0 && (
        <EtatVide titre="Aucun congé en cours" texte="Aucun agent n’est en congé aujourd’hui." />
      )}
      {donnees && donnees.length > 0 && (
        <TableDemandes
          demandes={donnees}
          afficherAgent
          libelleAction="Retour anticipé"
          onSelect={(d) => {
            setMessage(null);
            setIdSelection(d.id);
          }}
        />
      )}

      {selection && (
        <DetailDemande demande={selection} onFermer={() => setIdSelection(null)}>
          <FormulaireInterruption
            demande={selection}
            surInterruption={() => {
              setIdSelection(null);
              setMessage("Le congé a été interrompu : seuls les jours réellement pris sont décomptés.");
              recharger();
            }}
          />
        </DetailDemande>
      )}
    </>
  );
}