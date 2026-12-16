"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { CircleAlert, CircleCheck } from "lucide-react";
import { StatutBadge } from "@/components/badges";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur } from "@/components/retours";
import { api, messageErreur } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  aujourdhuiIso,
  formaterJours,
  formaterPeriode,
  libelleType,
  statutAffiche,
} from "@/lib/format";
import type { Demande, Duree, Periode, TypeConge } from "@/lib/types";
import { useRequete } from "@/lib/use-requete";

export default function PageNouvelleDemande() {
  const { utilisateur } = useAuth();
  const solde = useRequete(api.solde);

  const [type, setType] = useState<TypeConge>("annuel");
  const [dateDebut, setDateDebut] = useState("");
  const [periodeDebut, setPeriodeDebut] = useState<Periode>("matin");
  const [dateFin, setDateFin] = useState("");
  const [periodeFin, setPeriodeFin] = useState<Periode>("apres_midi");
  const [motif, setMotif] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [deposee, setDeposee] = useState<Demande | null>(null);

  // Aperçu de la durée : c'est le backend qui calcule (jours ouvrés, demi-journées),
  // pour qu'il n'y ait qu'une seule implémentation de la règle.
  const [duree, setDuree] = useState<Duree | null>(null);
  const [erreurDuree, setErreurDuree] = useState<string | null>(null);

  useEffect(() => {
    if (!dateDebut || !dateFin) return;
    let actif = true;
    api
      .duree({
        date_debut: dateDebut,
        date_fin: dateFin,
        periode_debut: periodeDebut,
        periode_fin: periodeFin,
      })
      .then(
        (resultat) => {
          if (!actif) return;
          setDuree(resultat);
          setErreurDuree(null);
        },
        (e) => {
          if (!actif) return;
          setDuree(null);
          setErreurDuree(messageErreur(e));
        },
      );
    return () => {
      actif = false;
    };
  }, [dateDebut, dateFin, periodeDebut, periodeFin]);

  const datesSaisies = Boolean(dateDebut && dateFin);
  const dureeAffichee = datesSaisies ? duree : null;
  const erreurDureeAffichee = datesSaisies ? erreurDuree : null;
  const peutEnvoyer = !envoi && dureeAffichee !== null && dureeAffichee.nb_demi_journees > 0;
  const depasseLeSolde =
    type === "annuel" &&
    solde.donnees !== null &&
    dureeAffichee !== null &&
    dureeAffichee.nb_jours > solde.donnees.disponible;

  function changerDebut(valeur: string) {
    setDateDebut(valeur);
    // Par défaut, un congé d'un jour : la fin suit le début tant qu'elle n'est pas cohérente.
    if (!dateFin || dateFin < valeur) setDateFin(valeur);
  }

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault();
    setErreur(null);
    setEnvoi(true);
    try {
      const demande = await api.creerDemande({
        type,
        date_debut: dateDebut,
        periode_debut: periodeDebut,
        date_fin: dateFin,
        periode_fin: periodeFin,
        motif: motif.trim() || null,
      });
      setDeposee(demande);
    } catch (e) {
      setErreur(messageErreur(e));
    } finally {
      setEnvoi(false);
    }
  }

  function recommencer() {
    setDeposee(null);
    setDateDebut("");
    setDateFin("");
    setPeriodeDebut("matin");
    setPeriodeFin("apres_midi");
    setMotif("");
    setDuree(null);
    solde.recharger();
  }

  if (deposee) {
    const destinataire =
      deposee.statut === "en_attente_chef" ? "à votre chef de service" : "directement à la RH";
    return (
      <>
        <EntetePage titre="Nouvelle demande" />
        <div className="carte mx-auto max-w-xl p-8 text-center">
          <CircleCheck className="mx-auto size-12 text-vert" aria-hidden="true" />
          <h2 className="mt-4 text-xl font-bold">Demande déposée</h2>
          <p className="mt-2 text-sm text-encre-douce">
            Votre demande a été transmise {destinataire}. Vous pouvez suivre son avancement à tout moment.
          </p>
          <dl className="mx-auto mt-6 max-w-sm space-y-2 rounded-lg bg-fond p-4 text-left text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-encre-douce">Type</dt>
              <dd className="font-medium">{libelleType(deposee.type)}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-encre-douce">Période</dt>
              <dd className="text-right font-medium">{formaterPeriode(deposee)}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-encre-douce">Durée</dt>
              <dd className="font-medium">{formaterJours(deposee.nb_jours)}</dd>
            </div>
            <div className="flex items-center justify-between gap-4">
              <dt className="text-encre-douce">Statut</dt>
              <dd>
                <StatutBadge statut={statutAffiche(deposee, aujourdhuiIso())} />
              </dd>
            </div>
          </dl>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link href="/mes-demandes" className="btn-primaire">
              Voir mes demandes
            </Link>
            <button type="button" onClick={recommencer} className="btn-secondaire">
              Déposer une autre demande
            </button>
          </div>
        </div>
      </>
    );
  }

  return (
    <>
      <EntetePage
        titre="Nouvelle demande"
        description="Déposez une demande de congé annuel ou de permission exceptionnelle."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={soumettre} className="carte space-y-6 p-6 lg:col-span-2">
          <div>
            <label htmlFor="type" className="etiquette">
              Type de congé
            </label>
            <select
              id="type"
              value={type}
              onChange={(e) => setType(e.target.value as TypeConge)}
              className="champ"
            >
              <option value="annuel">Congé annuel</option>
              <option value="exceptionnel">Permission exceptionnelle (événement familial)</option>
            </select>
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="date-debut" className="etiquette">
                Premier jour
              </label>
              <input
                id="date-debut"
                type="date"
                required
                value={dateDebut}
                min={type === "exceptionnel" ? aujourdhuiIso() : undefined}
                onChange={(e) => changerDebut(e.target.value)}
                className="champ"
              />
              <label htmlFor="periode-debut" className="sr-only">
                Moment du premier jour
              </label>
              <select
                id="periode-debut"
                value={periodeDebut}
                onChange={(e) => setPeriodeDebut(e.target.value as Periode)}
                className="champ mt-2"
              >
                <option value="matin">Journée entière</option>
                <option value="apres_midi">À partir de l’après-midi</option>
              </select>
            </div>

            <div>
              <label htmlFor="date-fin" className="etiquette">
                Dernier jour
              </label>
              <input
                id="date-fin"
                type="date"
                required
                value={dateFin}
                min={dateDebut || undefined}
                onChange={(e) => setDateFin(e.target.value)}
                className="champ"
              />
              <label htmlFor="periode-fin" className="sr-only">
                Moment du dernier jour
              </label>
              <select
                id="periode-fin"
                value={periodeFin}
                onChange={(e) => setPeriodeFin(e.target.value as Periode)}
                className="champ mt-2"
              >
                <option value="apres_midi">Journée entière</option>
                <option value="matin">Jusqu’au matin</option>
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="motif" className="etiquette">
              Motif <span className="font-normal text-encre-douce">(facultatif)</span>
            </label>
            <textarea
              id="motif"
              rows={3}
              maxLength={500}
              value={motif}
              onChange={(e) => setMotif(e.target.value)}
              className="champ"
              placeholder="Précisez le contexte si nécessaire"
            />
          </div>

          {erreur && <BandeauErreur message={erreur} />}

          <div className="flex flex-wrap items-center gap-3">
            <button type="submit" disabled={!peutEnvoyer} className="btn-primaire">
              {envoi && (
                <span
                  className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent"
                  aria-hidden="true"
                />
              )}
              {envoi ? "Envoi…" : "Déposer la demande"}
            </button>
            <Link href="/mes-demandes" className="btn-secondaire">
              Annuler
            </Link>
          </div>
        </form>

        <aside className="space-y-6">
          <section aria-labelledby="titre-apercu" className="carte p-5">
            <h2 id="titre-apercu" className="text-base font-semibold">
              Aperçu
            </h2>
            <div aria-live="polite" className="mt-3 text-sm">
              {!datesSaisies && <p className="text-encre-douce">Choisissez les dates pour voir la durée.</p>}
              {erreurDureeAffichee && (
                <p className="flex items-start gap-2 text-rouge-fonce">
                  <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                  {erreurDureeAffichee}
                </p>
              )}
              {dureeAffichee && dureeAffichee.nb_demi_journees > 0 && (
                <p>
                  Durée décomptée :{" "}
                  <span className="text-lg font-bold text-vert">{formaterJours(dureeAffichee.nb_jours)}</span>
                  <span className="mt-1 block text-xs text-encre-douce">
                    Seuls les jours ouvrés (du lundi au vendredi) sont comptés.
                  </span>
                </p>
              )}
              {dureeAffichee && dureeAffichee.nb_demi_journees === 0 && (
                <p className="flex items-start gap-2 text-orange-texte">
                  <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                  Cette période ne contient aucun jour ouvré.
                </p>
              )}
              {depasseLeSolde && (
                <p className="mt-3 flex items-start gap-2 text-orange-texte">
                  <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                  Cette durée dépasse votre solde disponible actuel : la demande sera refusée.
                </p>
              )}
            </div>
            {solde.donnees && (
              <dl className="mt-4 space-y-2 border-t border-ligne pt-4 text-sm">
                <div className="flex justify-between">
                  <dt className="text-encre-douce">Jours disponibles</dt>
                  <dd className="font-semibold">{formaterJours(solde.donnees.disponible)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-encre-douce">Permission restante</dt>
                  <dd className="font-semibold">{formaterJours(solde.donnees.permission_restante)}</dd>
                </div>
              </dl>
            )}
          </section>

          <section aria-labelledby="titre-regles" className="carte p-5 text-sm">
            <h2 id="titre-regles" className="text-base font-semibold">
              À savoir
            </h2>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-encre-douce">
              <li>Un congé annuel se demande au moins 5 jours ouvrés à l’avance.</li>
              <li>Une permission exceptionnelle peut être demandée le jour même.</li>
              <li>
                {utilisateur?.role === "agent"
                  ? "Votre demande est validée par votre chef de service, puis par la RH."
                  : "Votre demande est transmise directement à la RH."}
              </li>
              <li>Vous pouvez annuler une demande tant que le congé n’a pas commencé.</li>
            </ul>
          </section>
        </aside>
      </div>
    </>
  );
}