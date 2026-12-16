import type { ReactNode } from "react";
import { CircleAlert, CircleCheck, Inbox } from "lucide-react";

export function Chargement() {
  return (
    <div role="status" className="flex items-center justify-center gap-3 py-10 text-sm text-encre-douce">
      <span
        className="size-5 animate-spin rounded-full border-2 border-vert border-t-transparent"
        aria-hidden="true"
      />
      Chargement…
    </div>
  );
}

export function BandeauErreur({
  message,
  surReessayer,
}: {
  message: string;
  surReessayer?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex items-start gap-2.5 rounded-lg border border-rouge/30 bg-rouge-clair px-4 py-3 text-sm text-rouge-fonce"
    >
      <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <p className="flex-1">{message}</p>
      {surReessayer && (
        <button type="button" onClick={surReessayer} className="font-semibold underline">
          Réessayer
        </button>
      )}
    </div>
  );
}

export function BandeauSucces({ message }: { message: string }) {
  return (
    <div
      role="status"
      className="mb-5 flex items-start gap-2.5 rounded-lg border border-vert/30 bg-vert-clair px-4 py-3 text-sm text-vert-fonce"
    >
      <CircleCheck className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <p>{message}</p>
    </div>
  );
}

export function EtatVide({
  titre,
  texte,
  action,
}: {
  titre: string;
  texte: string;
  action?: ReactNode;
}) {
  return (
    <div className="carte flex flex-col items-center px-6 py-12 text-center">
      <Inbox className="size-9 text-encre-douce" aria-hidden="true" />
      <h3 className="mt-3 text-base font-semibold">{titre}</h3>
      <p className="mt-1 max-w-sm text-sm text-encre-douce">{texte}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}