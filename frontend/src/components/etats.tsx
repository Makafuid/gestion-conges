import Link from "next/link";
import { ShieldAlert } from "lucide-react";

/** Plein écran de chargement (vérification de la session). */
export function EcranChargement({ message = "Chargement…" }: { message?: string }) {
  return (
    <div
      role="status"
      className="flex min-h-screen flex-col items-center justify-center gap-3 text-encre-douce"
    >
      <span
        className="size-8 animate-spin rounded-full border-[3px] border-vert border-t-transparent"
        aria-hidden="true"
      />
      <p className="text-sm">{message}</p>
    </div>
  );
}

/** Affiché à la place d'une page dont le rôle de l'utilisateur ne donne pas l'accès. */
export function AccesInterdit() {
  return (
    <div className="carte mx-auto mt-10 max-w-lg p-8 text-center">
      <ShieldAlert className="mx-auto size-10 text-rouge" aria-hidden="true" />
      <h1 className="mt-4 text-xl font-bold">Accès réservé</h1>
      <p className="mt-2 text-sm text-encre-douce">
        Cette page n’est pas disponible avec votre rôle. Si vous pensez qu’il s’agit d’une
        erreur, contactez votre gestionnaire RH.
      </p>
      <Link href="/tableau-de-bord" className="btn-primaire mt-6">
        Retour au tableau de bord
      </Link>
    </div>
  );
}