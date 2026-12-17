"use client";

import { useState, type ReactNode } from "react";
import { StatutBadge } from "@/components/badges";
import { Dialogue } from "@/components/dialogue";
import { BandeauErreur } from "@/components/retours";
import { api, messageErreur } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  aujourdhuiIso,
  formaterDate,
  formaterDateHeure,
  formaterJours,
  formaterPeriode,
  libelleAction,
  libelleType,
  statutAffiche,
} from "@/lib/format";
import type { Demande, Statut } from "@/lib/types";

const STATUTS_ANNULABLES: Statut[] = ["en_attente_chef", "en_attente_rh", "validee"];

function Champ({ titre, children, large = false }: { titre: string; children: ReactNode; large?: boolean }) {
  return (
    <div className={large ? "sm:col-span-2" : undefined}>
      <dt className="text-encre-douce">{titre}</dt>
      <dd className="mt-0.5 font-medium">{children}</dd>
    </div>
  );
}

/** Détail complet d'une demande, avec son historique (qui, quand, quoi, pourquoi).
 *  `children` reçoit les actions propres à l'écran (décision, retour anticipé...). */
export function DetailDemande({
  demande,
  onFermer,
  surChangement,
  children,
}: {
  demande: Demande;
  onFermer: () => void;
  surChangement?: () => void;
  children?: ReactNode;
}) {
  const { utilisateur } = useAuth();
  const aujourdhui = aujourdhuiIso();
  const [confirmation, setConfirmation] = useState(false);
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);

  // Annulation : seulement par le demandeur, et tant que le congé n'a pas commencé.
  // Le backend contrôle la même règle ; ceci évite d'afficher un bouton inutile.
  const peutAnnuler =
    utilisateur?.id === demande.demandeur.id &&
    STATUTS_ANNULABLES.includes(demande.statut) &&
    demande.date_debut > aujourdhui;
  const refus = [...demande.historique].reverse().find((ligne) =>
    ligne.action === "refusee_chef" || ligne.action === "refusee_rh",
  );

  async function annuler() {
    setErreur(null);
    setEnvoi(true);
    try {
      await api.annuler(demande.id);
      surChangement?.();
      onFermer();
    } catch (e) {
      setErreur(messageErreur(e));
      setEnvoi(false);
    }
  }

  return (
    <Dialogue titre="Détail de la demande" onFermer={onFermer} large>
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <StatutBadge statut={statutAffiche(demande, aujourdhui)} />
        <span className="text-sm text-encre-douce">
          Déposée le {formaterDateHeure(demande.cree_le)}
        </span>
      </div>

      <dl className="grid gap-4 text-sm sm:grid-cols-2">
        <Champ titre="Agent">{demande.demandeur.nom_complet}</Champ>
        <Champ titre="Type">{libelleType(demande.type)}</Champ>
        <Champ titre="Période" large>
          {formaterPeriode(demande)}
        </Champ>
        <Champ titre="Durée demandée">{formaterJours(demande.nb_jours)}</Champ>
        {demande.statut === "interrompue" && demande.jours_pris !== null && (
          <Champ titre="Jours réellement pris">{formaterJours(demande.jours_pris)}</Champ>
        )}
        {demande.date_retour_anticipe && (
          <Champ titre="Retour anticipé le">{formaterDate(demande.date_retour_anticipe)}</Champ>
        )}
        {demande.motif && (
          <Champ titre="Motif" large>
            {demande.motif}
          </Champ>
        )}
      </dl>

      {refus && (
        <section aria-labelledby="motif-refus" className="mt-6 rounded-lg border border-rouge/30 bg-rouge-clair p-4">
          <h3 id="motif-refus" className="font-semibold text-rouge-fonce">
            Motif du refus
          </h3>
          <p className="mt-1 text-sm text-encre">{refus.commentaire}</p>
          <p className="mt-2 text-xs text-encre-douce">
            {libelleAction(refus.action)} par {refus.acteur.nom_complet} · {formaterDateHeure(refus.date_action)}
          </p>
        </section>
      )}

      <h3 className="mb-3 mt-7 text-sm font-semibold">Historique</h3>
      <ol className="space-y-4 border-l-2 border-ligne pl-5">
        {demande.historique.map((ligne) => (
          <li key={ligne.id} className="relative text-sm">
            <span
              className="absolute -left-[1.65rem] top-1.5 size-2.5 rounded-full bg-vert"
              aria-hidden="true"
            />
            <p className="font-medium">{libelleAction(ligne.action)}</p>
            <p className="text-xs text-encre-douce">
              {ligne.acteur.nom_complet} · {formaterDateHeure(ligne.date_action)}
            </p>
            {ligne.commentaire && (
              <p className="mt-1 rounded-md bg-fond px-3 py-2 text-encre">{ligne.commentaire}</p>
            )}
          </li>
        ))}
      </ol>

      {children && <div className="mt-7 border-t border-ligne pt-5">{children}</div>}

      {peutAnnuler && (
        <div className="mt-7 border-t border-ligne pt-5">
          {erreur && (
            <div className="mb-4">
              <BandeauErreur message={erreur} />
            </div>
          )}
          {!confirmation ? (
            <button type="button" onClick={() => setConfirmation(true)} className="btn-secondaire">
              Annuler cette demande
            </button>
          ) : (
            <div>
              <p className="text-sm text-encre-douce">
                Les jours réservés par cette demande vous seront restitués. Cette action est définitive.
              </p>
              <div className="mt-3 flex flex-wrap gap-3">
                <button type="button" onClick={annuler} disabled={envoi} className="btn-danger">
                  {envoi ? "Annulation…" : "Confirmer l’annulation"}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmation(false)}
                  disabled={envoi}
                  className="btn-secondaire"
                >
                  Conserver la demande
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </Dialogue>
  );
}
