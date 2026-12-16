"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { X } from "lucide-react";

/** Fenêtre modale accessible : focus à l'ouverture, Échap pour fermer, focus rendu à la fermeture. */
export function Dialogue({
  titre,
  onFermer,
  large = false,
  children,
}: {
  titre: string;
  onFermer: () => void;
  large?: boolean;
  children: ReactNode;
}) {
  const conteneur = useRef<HTMLDivElement>(null);
  // On garde la dernière fonction de fermeture dans une référence : ainsi l'effet
  // ci-dessous ne se relance pas (et ne vole pas le focus) à chaque rendu du parent.
  const fermeture = useRef(onFermer);

  useEffect(() => {
    fermeture.current = onFermer;
  });

  useEffect(() => {
    const precedent = document.activeElement as HTMLElement | null;
    conteneur.current?.focus();
    const surTouche = (evenement: KeyboardEvent) => {
      if (evenement.key === "Escape") fermeture.current();
    };
    window.addEventListener("keydown", surTouche);
    return () => {
      window.removeEventListener("keydown", surTouche);
      precedent?.focus();
    };
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center sm:p-4">
      <button
        type="button"
        aria-label="Fermer la fenêtre"
        tabIndex={-1}
        className="absolute inset-0 bg-black/50"
        onClick={onFermer}
      />
      <div
        ref={conteneur}
        role="dialog"
        aria-modal="true"
        aria-labelledby="titre-dialogue"
        tabIndex={-1}
        className={`relative flex max-h-[92vh] w-full flex-col rounded-t-2xl bg-white shadow-xl focus:outline-none sm:rounded-2xl ${
          large ? "sm:max-w-2xl" : "sm:max-w-lg"
        }`}
      >
        <div className="flex items-start justify-between gap-4 border-b border-ligne px-6 py-4">
          <h2 id="titre-dialogue" className="text-lg font-bold">
            {titre}
          </h2>
          <button
            type="button"
            onClick={onFermer}
            aria-label="Fermer la fenêtre"
            className="rounded-lg p-1.5 text-encre-douce transition-colors hover:bg-fond"
          >
            <X className="size-5" aria-hidden="true" />
          </button>
        </div>
        <div className="overflow-y-auto px-6 py-5">{children}</div>
      </div>
    </div>
  );
}