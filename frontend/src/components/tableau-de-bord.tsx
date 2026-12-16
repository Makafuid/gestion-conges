"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { RoleBadge } from "@/components/badges";
import { EntetePage } from "@/components/entete-page";
import { useAuth } from "@/lib/auth";
import { prenom } from "@/lib/libelles";
import { GROUPES_NAVIGATION } from "@/lib/navigation";

export function TableauDeBord() {
  const { utilisateur } = useAuth();
  if (!utilisateur) return null;

  // Les fonctions accessibles avec ce rôle (hors tableau de bord lui-même).
  const fonctions = GROUPES_NAVIGATION.flatMap((groupe) => groupe.elements).filter(
    (element) => element.href !== "/tableau-de-bord" && element.visible(utilisateur),
  );

  return (
    <>
      <EntetePage
        titre={`Bonjour, ${prenom(utilisateur.nom_complet)}`}
        description="Bienvenue dans votre espace de gestion des congés."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <section aria-labelledby="titre-profil" className="carte p-6">
          <h2 id="titre-profil" className="text-base font-semibold">
            Votre profil
          </h2>
          <dl className="mt-4 space-y-4 text-sm">
            <div>
              <dt className="text-encre-douce">Nom</dt>
              <dd className="mt-0.5 font-medium">{utilisateur.nom_complet}</dd>
            </div>
            <div>
              <dt className="text-encre-douce">Adresse e-mail</dt>
              <dd className="mt-0.5 break-all font-medium">{utilisateur.email}</dd>
            </div>
            <div>
              <dt className="text-encre-douce">Service</dt>
              <dd className="mt-0.5 font-medium">{utilisateur.service.nom}</dd>
            </div>
            <div>
              <dt className="text-encre-douce">Rôle</dt>
              <dd className="mt-1 flex flex-wrap items-center gap-2">
                <RoleBadge role={utilisateur.role} />
                {utilisateur.interim_actif && (
                  <span className="text-xs font-medium text-jaune-texte">
                    Intérimaire du service en ce moment
                  </span>
                )}
              </dd>
            </div>
          </dl>
        </section>

        <section aria-labelledby="titre-fonctions" className="carte p-6 lg:col-span-2">
          <h2 id="titre-fonctions" className="text-base font-semibold">
            Vos fonctions
          </h2>
          <ul className="mt-4 divide-y divide-ligne">
            {fonctions.map((fonction) => {
              const Icone = fonction.icone;
              return (
                <li key={fonction.href}>
                  <Link
                    href={fonction.href}
                    className="group flex items-center gap-4 py-3 transition-colors"
                  >
                    <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-vert-clair text-vert">
                      <Icone className="size-5" aria-hidden="true" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-semibold group-hover:text-vert">
                        {fonction.libelle}
                      </span>
                      <span className="block text-sm text-encre-douce">{fonction.description}</span>
                    </span>
                    <ArrowRight
                      className="size-4 shrink-0 text-encre-douce transition-transform group-hover:translate-x-0.5"
                      aria-hidden="true"
                    />
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </>
  );
}