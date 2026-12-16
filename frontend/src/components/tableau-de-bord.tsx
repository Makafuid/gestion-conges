"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { DetailDemande } from "@/components/detail-demande";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur, Chargement, EtatVide } from "@/components/retours";
import { TableDemandes } from "@/components/table-demandes";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formaterJours } from "@/lib/format";
import { prenom } from "@/lib/libelles";
import { GROUPES_NAVIGATION } from "@/lib/navigation";
import type { Solde, Utilisateur } from "@/lib/types";
import { useRequete } from "@/lib/use-requete";

function CarteChiffre({
  titre,
  valeur,
  detail,
  accent = "text-encre",
}: {
  titre: string;
  valeur: string;
  detail: string;
  accent?: string;
}) {
  return (
    <div className="carte p-5">
      <p className="text-sm text-encre-douce">{titre}</p>
      <p className={`mt-2 text-3xl font-bold tracking-tight ${accent}`}>{valeur}</p>
      <p className="mt-1 text-xs text-encre-douce">{detail}</p>
    </div>
  );
}

/** Explication du report selon la situation (règle : utilisable jusqu'au 31 mars). */
function detailReport(solde: Solde): string {
  if (solde.report === 0) return "Aucun jour reporté de l’an dernier";
  if (solde.report_restant === 0 && solde.report_consomme < solde.report) {
    return "Report expiré le 31 mars";
  }
  return `Utilisable jusqu’au 31 mars (${formaterJours(solde.report_consomme)} déjà utilisés)`;
}

/** Nombre de demandes à traiter, pour les chefs de service, intérimaires et gestionnaires RH. */
function CarteATraiter() {
  const { donnees } = useRequete(api.validations);
  const nombre = donnees?.length ?? 0;
  return (
    <Link
      href="/validations"
      className="carte group flex items-center justify-between gap-4 p-5 transition-colors hover:bg-fond"
    >
      <div>
        <p className="text-sm text-encre-douce">Demandes à traiter</p>
        <p className={`mt-1 text-3xl font-bold ${nombre > 0 ? "text-orange-texte" : "text-encre"}`}>
          {nombre}
        </p>
      </div>
      <ArrowRight className="size-5 text-encre-douce transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
    </Link>
  );
}

function ContenuTableauDeBord({ utilisateur }: { utilisateur: Utilisateur }) {
  const solde = useRequete(api.solde);
  const demandes = useRequete(api.mesDemandes);
  const [idSelection, setIdSelection] = useState<number | null>(null);

  const selection = demandes.donnees?.find((d) => d.id === idSelection) ?? null;
  const estResponsable = utilisateur.role !== "agent" || utilisateur.interim_actif;
  const fonctions = GROUPES_NAVIGATION.flatMap((groupe) => groupe.elements).filter(
    (element) => element.href !== "/tableau-de-bord" && element.visible(utilisateur),
  );

  return (
    <>
      <EntetePage
        titre={`Bonjour, ${prenom(utilisateur.nom_complet)}`}
        description={`${utilisateur.service.nom} · Voici la situation de vos congés.`}
      />

      <section aria-label="Solde de congés" className="mb-8">
        {solde.chargement && <Chargement />}
        {solde.erreur && <BandeauErreur message={solde.erreur} surReessayer={solde.recharger} />}
        {solde.donnees && (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <CarteChiffre
              titre="Jours disponibles"
              valeur={formaterJours(solde.donnees.disponible)}
              detail={`Congé annuel, année ${solde.donnees.annee}`}
              accent="text-vert"
            />
            <CarteChiffre
              titre="Congé annuel restant"
              valeur={formaterJours(solde.donnees.dotation_restante)}
              detail={`Sur ${formaterJours(solde.donnees.dotation_annuelle)} par an`}
            />
            <CarteChiffre
              titre="Report"
              valeur={formaterJours(solde.donnees.report_restant)}
              detail={detailReport(solde.donnees)}
            />
            <CarteChiffre
              titre="Permission exceptionnelle"
              valeur={formaterJours(solde.donnees.permission_restante)}
              detail={`Sur ${formaterJours(solde.donnees.plafond_permission)} par an`}
            />
            <CarteChiffre
              titre="En attente de décision"
              valeur={formaterJours(solde.donnees.en_attente)}
              detail="Déjà déduits du solde"
              accent="text-orange-texte"
            />
          </div>
        )}
      </section>

      <div className="grid gap-6 lg:grid-cols-3">
        <section aria-labelledby="titre-dernieres" className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 id="titre-dernieres" className="text-base font-semibold">
              Dernières demandes
            </h2>
            <Link href="/mes-demandes" className="text-sm font-semibold text-vert hover:underline">
              Tout voir
            </Link>
          </div>
          {demandes.chargement && <Chargement />}
          {demandes.erreur && (
            <BandeauErreur message={demandes.erreur} surReessayer={demandes.recharger} />
          )}
          {demandes.donnees && demandes.donnees.length === 0 && (
            <EtatVide
              titre="Aucune demande"
              texte="Vous n’avez encore déposé aucune demande de congé."
              action={
                <Link href="/nouvelle-demande" className="btn-primaire">
                  Déposer une demande
                </Link>
              }
            />
          )}
          {demandes.donnees && demandes.donnees.length > 0 && (
            <TableDemandes
              demandes={demandes.donnees.slice(0, 5)}
              onSelect={(demande) => setIdSelection(demande.id)}
            />
          )}
        </section>

        <div className="space-y-6">
          {estResponsable && <CarteATraiter />}
          <section aria-labelledby="titre-fonctions" className="carte p-5">
            <h2 id="titre-fonctions" className="text-base font-semibold">
              Vos fonctions
            </h2>
            <ul className="mt-3 divide-y divide-ligne">
              {fonctions.map((fonction) => {
                const Icone = fonction.icone;
                return (
                  <li key={fonction.href}>
                    <Link
                      href={fonction.href}
                      className="group flex items-center gap-3 py-2.5 text-sm font-medium transition-colors hover:text-vert"
                    >
                      <Icone className="size-4 shrink-0 text-vert" aria-hidden="true" />
                      <span className="flex-1">{fonction.libelle}</span>
                      <ArrowRight className="size-4 text-encre-douce transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
                    </Link>
                  </li>
                );
              })}
            </ul>
          </section>
        </div>
      </div>

      {selection && (
        <DetailDemande
          demande={selection}
          onFermer={() => setIdSelection(null)}
          surChangement={() => {
            solde.recharger();
            demandes.recharger();
          }}
        />
      )}
    </>
  );
}

export function TableauDeBord() {
  const { utilisateur } = useAuth();
  if (!utilisateur) return null;
  return <ContenuTableauDeBord utilisateur={utilisateur} />;
}