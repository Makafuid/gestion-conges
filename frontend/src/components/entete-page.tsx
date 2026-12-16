import type { ReactNode } from "react";

/** Titre commun à toutes les pages : un seul <h1> par page. */
export function EntetePage({
  titre,
  description,
  actions,
}: {
  titre: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-encre">{titre}</h1>
        {description && <p className="mt-1 text-sm text-encre-douce">{description}</p>}
      </div>
      {actions}
    </div>
  );
}