"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { LogOut, Menu, X } from "lucide-react";
import { AccesInterdit } from "@/components/etats";
import { Logo } from "@/components/logo";
import { useAuth } from "@/lib/auth";
import { libelleRole } from "@/lib/libelles";
import { GROUPES_NAVIGATION, elementPourChemin } from "@/lib/navigation";
import type { Utilisateur } from "@/lib/types";

interface ProprietesPanneau {
  utilisateur: Utilisateur;
  pathname: string;
  /** Appelé après un clic sur un lien (sert à refermer le menu mobile). */
  apresClic?: () => void;
}

function MenuNavigation({ utilisateur, pathname, apresClic }: ProprietesPanneau) {
  return (
    <nav aria-label="Navigation principale" className="flex-1 space-y-6 overflow-y-auto px-3 py-4">
      {GROUPES_NAVIGATION.map((groupe) => {
        const elements = groupe.elements.filter((element) => element.visible(utilisateur));
        if (elements.length === 0) return null;
        return (
          <div key={groupe.titre}>
            <p className="px-3 pb-2 text-xs font-semibold uppercase tracking-wider text-white/50">
              {groupe.titre}
            </p>
            <ul className="space-y-1">
              {elements.map((element) => {
                const actif = pathname === element.href || pathname.startsWith(`${element.href}/`);
                const Icone = element.icone;
                return (
                  <li key={element.href}>
                    <Link
                      href={element.href}
                      onClick={apresClic}
                      aria-current={actif ? "page" : undefined}
                      className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                        actif
                          ? "bg-white/12 text-white shadow-[inset_3px_0_0_0_var(--color-jaune)]"
                          : "text-white/75 hover:bg-white/8 hover:text-white"
                      }`}
                    >
                      <Icone className="size-5 shrink-0" aria-hidden="true" />
                      {element.libelle}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </nav>
  );
}

/** Contenu de la barre latérale, partagé entre la version bureau et le menu mobile. */
function PanneauLateral(proprietes: ProprietesPanneau) {
  const { utilisateur } = proprietes;
  const { deconnecter } = useAuth();

  return (
    <>
      <div className="flex items-center gap-3 px-5 py-5">
        <Logo taille={36} />
        <div className="leading-tight">
          <p className="text-sm font-semibold text-white">Gestion des congés</p>
          <p className="text-xs text-white/60">Administration publique</p>
        </div>
      </div>

      <MenuNavigation {...proprietes} />

      <div className="border-t border-white/10 p-4">
        <p className="truncate text-sm font-semibold text-white">{utilisateur.nom_complet}</p>
        <p className="truncate text-xs text-white/65">
          {libelleRole(utilisateur.role)} · {utilisateur.service.nom}
        </p>
        {utilisateur.interim_actif && (
          <p className="mt-1 text-xs font-medium text-jaune">Intérimaire du service</p>
        )}
        <button
          type="button"
          onClick={deconnecter}
          className="mt-3 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-white/75 transition-colors hover:bg-white/8 hover:text-white"
        >
          <LogOut className="size-4" aria-hidden="true" />
          Se déconnecter
        </button>
      </div>
    </>
  );
}

export function CoqueApplication({
  utilisateur,
  children,
}: {
  utilisateur: Utilisateur;
  children: ReactNode;
}) {
  const pathname = usePathname();
  const [menuOuvert, setMenuOuvert] = useState(false);

  // Échap referme le menu mobile.
  useEffect(() => {
    if (!menuOuvert) return;
    const surTouche = (evenement: KeyboardEvent) => {
      if (evenement.key === "Escape") setMenuOuvert(false);
    };
    window.addEventListener("keydown", surTouche);
    return () => window.removeEventListener("keydown", surTouche);
  }, [menuOuvert]);

  // Garde d'accès : une page réservée à un autre rôle affiche « Accès réservé ».
  const element = elementPourChemin(pathname);
  const autorise = element === null || element.visible(utilisateur);

  return (
    <div className="min-h-screen">
      <a
        href="#contenu"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:shadow-lg"
      >
        Aller au contenu
      </a>

      {/* Barre du haut (mobile et tablette) */}
      <header className="sticky top-0 z-30 flex items-center gap-3 bg-vert-profond px-4 py-3 text-white lg:hidden">
        <button
          type="button"
          onClick={() => setMenuOuvert(true)}
          aria-label="Ouvrir le menu"
          aria-expanded={menuOuvert}
          aria-controls="menu-mobile"
          className="rounded-lg p-2 transition-colors hover:bg-white/10"
        >
          <Menu className="size-6" aria-hidden="true" />
        </button>
        <Logo taille={28} />
        <span className="text-sm font-semibold">Gestion des congés</span>
      </header>

      {/* Menu mobile */}
      {menuOuvert && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            aria-label="Fermer le menu"
            className="absolute inset-0 bg-black/50"
            onClick={() => setMenuOuvert(false)}
          />
          <div
            id="menu-mobile"
            role="dialog"
            aria-modal="true"
            aria-label="Menu"
            className="absolute inset-y-0 left-0 flex w-72 max-w-[85vw] flex-col bg-vert-profond"
          >
            <button
              type="button"
              onClick={() => setMenuOuvert(false)}
              aria-label="Fermer le menu"
              className="absolute right-3 top-4 rounded-lg p-2 text-white/75 transition-colors hover:bg-white/10 hover:text-white"
            >
              <X className="size-5" aria-hidden="true" />
            </button>
            <PanneauLateral
              utilisateur={utilisateur}
              pathname={pathname}
              apresClic={() => setMenuOuvert(false)}
            />
          </div>
        </div>
      )}

      {/* Barre latérale (bureau) */}
      <aside className="hidden bg-vert-profond lg:fixed lg:inset-y-0 lg:left-0 lg:z-20 lg:flex lg:w-64 lg:flex-col">
        <PanneauLateral utilisateur={utilisateur} pathname={pathname} />
      </aside>

      <div className="lg:pl-64">
        <main id="contenu" className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          {autorise ? children : <AccesInterdit />}
        </main>
      </div>
    </div>
  );
}