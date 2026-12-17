import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, CalendarDays, Check, ClipboardCheck, ShieldCheck, Star } from "lucide-react";
import { Logo } from "@/components/logo";

export const metadata: Metadata = {
  title: "Bienvenue",
  description: "Gérez simplement les demandes et les absences de votre administration.",
};

const ETAPES = [
  { numero: "01", titre: "Déposez", texte: "L’agent soumet ses dates en quelques instants.", icone: CalendarDays },
  { numero: "02", titre: "Examinez", texte: "Le responsable étudie la demande de son service.", icone: ClipboardCheck },
  { numero: "03", titre: "Suivez", texte: "Chaque décision reste consultable dans l’historique.", icone: ShieldCheck },
];

export default function PageAccueil() {
  return (
    <main className="relative isolate min-h-screen overflow-hidden bg-fond">
      <div className="absolute inset-x-0 top-0 z-10 flex h-1.5" aria-hidden="true">
        <span className="flex-1 bg-vert" />
        <span className="flex-1 bg-jaune" />
        <span className="flex-1 bg-rouge" />
      </div>

      <div className="pointer-events-none absolute -right-44 -top-52 -z-10 size-[34rem] rounded-full bg-jaune-clair/70 blur-3xl" aria-hidden="true" />
      <div className="pointer-events-none absolute -bottom-64 -left-48 -z-10 size-[34rem] rounded-full bg-vert-clair blur-3xl" aria-hidden="true" />

      <div className="mx-auto flex min-h-screen max-w-7xl flex-col px-5 sm:px-8">
        <header className="flex items-center justify-between py-7 sm:py-9">
          <Link href="/" className="flex items-center gap-3 rounded-lg" aria-label="Accueil — Gestion des congés">
            <Logo taille={42} />
            <span className="text-base font-bold tracking-tight text-encre sm:text-lg">Gestion des congés</span>
          </Link>
          <span className="hidden rounded-full border border-ligne bg-white/80 px-4 py-2 text-xs font-medium text-encre-douce sm:inline-flex sm:items-center sm:gap-2">
            <span className="size-2 rounded-full bg-vert" aria-hidden="true" />
            Espace de gestion administrative
          </span>
        </header>

        <div className="grid flex-1 items-center gap-12 pb-12 pt-5 lg:grid-cols-[1.08fr_0.92fr] lg:gap-16 lg:pb-16 lg:pt-0">
          <section className="max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-vert/15 bg-white/75 px-3.5 py-2 text-xs font-semibold text-vert-fonce shadow-sm">
              <Star className="size-3.5 fill-jaune text-jaune-texte" aria-hidden="true" />
              Un suivi clair, à chaque étape
            </div>

            <h1 className="mt-7 text-4xl font-bold leading-[1.08] tracking-tight text-encre sm:text-5xl lg:text-6xl">
              Les congés,
              <span className="block text-vert">en toute</span>
              <span className="inline-block decoration-jaune decoration-4 underline underline-offset-8">
                simplicité.
              </span>
            </h1>

            <p className="mt-6 max-w-xl text-base leading-7 text-encre-douce sm:text-lg sm:leading-8">
              Déposez une demande, consultez votre solde et suivez les validations dans un espace unique, pensé pour les agents et leurs responsables.
            </p>

            <div className="mt-9 flex flex-col gap-3 sm:flex-row sm:items-center">
              <Link href="/connexion" className="btn-primaire group min-h-12 px-6 text-sm shadow-lg shadow-vert/15">
                Accéder à la connexion
                <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" aria-hidden="true" />
              </Link>
              <span className="text-xs text-encre-douce sm:ml-2">Un accès sécurisé selon votre rôle</span>
            </div>

            <div className="mt-10 flex flex-wrap gap-x-6 gap-y-3 border-t border-ligne pt-6 text-sm text-encre-douce">
              <span className="inline-flex items-center gap-2"><Check className="size-4 text-vert" aria-hidden="true" /> Soldes mis à jour</span>
              <span className="inline-flex items-center gap-2"><Check className="size-4 text-vert" aria-hidden="true" /> Décisions historisées</span>
            </div>
          </section>

          <section aria-label="Les étapes de gestion d’une demande" className="relative mx-auto w-full max-w-xl lg:ml-auto">
            <div className="absolute -right-3 -top-5 z-10 hidden rounded-xl bg-jaune px-4 py-3 text-xs font-bold text-vert-profond shadow-lg shadow-encre/10 sm:block">
              25 jours annuels suivis
            </div>

            <div className="relative overflow-hidden rounded-[1.75rem] bg-vert-profond p-6 text-white shadow-2xl shadow-vert-profond/20 sm:p-8">
              <div className="absolute -right-12 -top-16 size-56 rounded-full border-[30px] border-white/5" aria-hidden="true" />
              <div className="absolute -bottom-20 -left-12 size-48 rounded-full border-[24px] border-jaune/10" aria-hidden="true" />

              <div className="relative flex items-start justify-between gap-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.2em] text-white/60">Votre espace</p>
                  <h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">Un parcours simple</h2>
                </div>
                <div className="rounded-2xl bg-white/10 p-3 ring-1 ring-white/15">
                  <Logo taille={38} />
                </div>
              </div>

              <div className="relative mt-8 space-y-3">
                {ETAPES.map(({ numero, titre, texte, icone: Icone }) => (
                  <div key={numero} className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur-sm sm:p-5">
                    <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-jaune text-sm font-extrabold text-vert-profond">
                      <Icone className="size-5" aria-hidden="true" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-bold tracking-widest text-jaune">{numero}</span>
                        <h3 className="text-sm font-bold">{titre}</h3>
                      </div>
                      <p className="mt-1 text-xs leading-5 text-white/65 sm:text-sm">{texte}</p>
                    </div>
                    <Check className="size-4 shrink-0 text-white/50" aria-hidden="true" />
                  </div>
                ))}
              </div>

              <div className="relative mt-6 flex items-center gap-3 rounded-xl bg-white p-4 text-encre">
                <span className="flex size-9 items-center justify-center rounded-full bg-vert-clair">
                  <ShieldCheck className="size-5 text-vert" aria-hidden="true" />
                </span>
                <p className="text-xs leading-5 text-encre-douce">
                  <span className="block font-bold text-encre">Chaque étape est tracée</span>
                  Retrouvez le statut et l’historique de vos demandes.
                </p>
              </div>
            </div>

            <div className="mx-auto mt-3 flex w-[84%] overflow-hidden rounded-b-xl" aria-hidden="true">
              <span className="h-1.5 flex-1 bg-vert" />
              <span className="h-1.5 flex-1 bg-jaune" />
              <span className="h-1.5 flex-1 bg-rouge" />
            </div>
          </section>
        </div>

        <footer className="flex flex-col gap-2 border-t border-ligne/80 py-5 text-xs text-encre-douce sm:flex-row sm:items-center sm:justify-between">
          <span>Gestion des congés · Espace de suivi des demandes</span>
          <span className="inline-flex items-center gap-1.5">
            <span className="size-2 rounded-full bg-vert" aria-hidden="true" />
            Simple · Clair · Sécurisé
          </span>
        </footer>
      </div>
    </main>
  );
}
