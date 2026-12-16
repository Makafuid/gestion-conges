"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Check, CircleAlert, Eye, EyeOff } from "lucide-react";
import { Logo } from "@/components/logo";
import { ErreurApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";

/** Comptes créés par le jeu de données de test (voir backend/app/seed.py).
 *  Le panneau se masque avec NEXT_PUBLIC_COMPTES_DEMO=false. */
const AFFICHER_COMPTES_DEMO = process.env.NEXT_PUBLIC_COMPTES_DEMO !== "false";
const MOT_DE_PASSE_DEMO = "Conges2026!";
const COMPTES_DEMO = [
  { libelle: "Gestionnaire RH", email: "rh1@conges.tg" },
  { libelle: "Chef de service (État civil)", email: "chef.etatcivil@conges.tg" },
  { libelle: "Agent (État civil)", email: "agent1.etatcivil@conges.tg" },
  { libelle: "Chef de service (Comptabilité)", email: "chef.compta@conges.tg" },
  { libelle: "Agent (Comptabilité)", email: "agent1.compta@conges.tg" },
];

const ATOUTS = [
  "Soldes calculés automatiquement, report compris",
  "Circuit de validation : chef de service, puis RH",
  "Historique complet de chaque décision",
];

export function FormulaireConnexion() {
  const { utilisateur, chargement, connecter } = useAuth();
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [motDePasseVisible, setMotDePasseVisible] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoiEnCours, setEnvoiEnCours] = useState(false);

  // Déjà connecté (ou connexion qui vient d'aboutir) : direction le tableau de bord.
  useEffect(() => {
    if (!chargement && utilisateur) {
      router.replace("/tableau-de-bord");
    }
  }, [chargement, utilisateur, router]);

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault();
    setErreur(null);
    setEnvoiEnCours(true);
    try {
      await connecter(email, motDePasse);
    } catch (e) {
      setErreur(e instanceof ErreurApi ? e.message : "Une erreur inattendue est survenue.");
      setEnvoiEnCours(false);
    }
  }

  function utiliserCompte(emailCompte: string) {
    setEmail(emailCompte);
    setMotDePasse(MOT_DE_PASSE_DEMO);
    setErreur(null);
  }

  return (
    <div className="flex min-h-screen flex-col">
      {/* Liseré aux trois couleurs */}
      <div className="flex h-1.5" aria-hidden="true">
        <span className="flex-1 bg-vert" />
        <span className="flex-1 bg-jaune" />
        <span className="flex-1 bg-rouge" />
      </div>

      <div className="flex flex-1">
        {/* Panneau de présentation (grands écrans) */}
        <div className="hidden flex-col justify-between bg-vert-profond p-12 text-white lg:flex lg:w-[44%]">
          <div className="flex items-center gap-3">
            <Logo taille={44} />
            <span className="text-lg font-semibold">Gestion des congés</span>
          </div>
          <div>
            <p className="max-w-sm text-3xl font-bold leading-tight">
              Demandes, validations et soldes de congés, au même endroit.
            </p>
            <ul className="mt-8 space-y-3">
              {ATOUTS.map((atout) => (
                <li key={atout} className="flex items-center gap-3 text-sm text-white/85">
                  <Check className="size-5 shrink-0 text-jaune" aria-hidden="true" />
                  {atout}
                </li>
              ))}
            </ul>
          </div>
          <p className="text-xs text-white/50">Application à usage des administrations publiques.</p>
        </div>

        <main className="flex flex-1 items-center justify-center px-4 py-10 sm:px-8">
          <div className="w-full max-w-md">
            <div className="mb-8 flex items-center gap-3 lg:hidden">
              <Logo taille={40} />
              <span className="text-lg font-semibold">Gestion des congés</span>
            </div>

            <h1 className="text-2xl font-bold tracking-tight">Connexion</h1>
            <p className="mt-1 text-sm text-encre-douce">
              Identifiez-vous pour accéder à votre espace.
            </p>

            <form onSubmit={soumettre} className="mt-8 space-y-5">
              <div>
                <label htmlFor="email" className="etiquette">
                  Adresse e-mail
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="champ"
                  placeholder="prenom.nom@exemple.tg"
                />
              </div>

              <div>
                <label htmlFor="mot-de-passe" className="etiquette">
                  Mot de passe
                </label>
                <div className="relative">
                  <input
                    id="mot-de-passe"
                    type={motDePasseVisible ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    value={motDePasse}
                    onChange={(e) => setMotDePasse(e.target.value)}
                    className="champ pr-11"
                  />
                  <button
                    type="button"
                    onClick={() => setMotDePasseVisible((visible) => !visible)}
                    aria-label={motDePasseVisible ? "Masquer le mot de passe" : "Afficher le mot de passe"}
                    aria-pressed={motDePasseVisible}
                    className="absolute inset-y-0 right-0 flex w-11 items-center justify-center text-encre-douce transition-colors hover:text-encre"
                  >
                    {motDePasseVisible ? (
                      <EyeOff className="size-5" aria-hidden="true" />
                    ) : (
                      <Eye className="size-5" aria-hidden="true" />
                    )}
                  </button>
                </div>
              </div>

              {erreur && (
                <div
                  role="alert"
                  className="flex items-start gap-2.5 rounded-lg border border-rouge/30 bg-rouge-clair px-3.5 py-3 text-sm text-rouge-fonce"
                >
                  <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                  <p>{erreur}</p>
                </div>
              )}

              <button type="submit" disabled={envoiEnCours} className="btn-primaire w-full">
                {envoiEnCours && (
                  <span
                    className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent"
                    aria-hidden="true"
                  />
                )}
                {envoiEnCours ? "Connexion…" : "Se connecter"}
              </button>
            </form>

            {AFFICHER_COMPTES_DEMO && (
              <section aria-labelledby="titre-comptes-demo" className="mt-10 rounded-xl border border-ligne bg-white p-4">
                <h2 id="titre-comptes-demo" className="text-sm font-semibold">
                  Comptes de démonstration
                </h2>
                <p className="mt-1 text-xs text-encre-douce">
                  Mot de passe commun : <span className="font-mono">{MOT_DE_PASSE_DEMO}</span>
                </p>
                <ul className="mt-3 divide-y divide-ligne">
                  {COMPTES_DEMO.map((compte) => (
                    <li key={compte.email} className="flex items-center justify-between gap-3 py-2">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium">{compte.libelle}</p>
                        <p className="truncate font-mono text-xs text-encre-douce">{compte.email}</p>
                      </div>
                      <button
                        type="button"
                        onClick={() => utiliserCompte(compte.email)}
                        className="shrink-0 rounded-md border border-ligne px-3 py-1.5 text-xs font-semibold transition-colors hover:bg-fond"
                      >
                        Utiliser
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}