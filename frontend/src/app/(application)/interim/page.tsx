"use client";

import { useState, type FormEvent } from "react";
import { EtatInterimBadge } from "@/components/badges";
import { EntetePage } from "@/components/entete-page";
import { BandeauErreur, BandeauSucces, Chargement, EtatVide } from "@/components/retours";
import { api, messageErreur } from "@/lib/api";
import { aujourdhuiIso, formaterDate } from "@/lib/format";
import { useRequete } from "@/lib/use-requete";

export default function PageInterim() {
  const agents = useRequete(api.agentsDuService);
  const interims = useRequete(api.interims);

  const [interimaireId, setInterimaireId] = useState("");
  const [dateDebut, setDateDebut] = useState("");
  const [dateFin, setDateFin] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [succes, setSucces] = useState<string | null>(null);

  const aujourdhui = aujourdhuiIso();

  async function designer(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault();
    setErreur(null);
    setSucces(null);
    setEnvoi(true);
    try {
      const interim = await api.designerInterim(Number(interimaireId), dateDebut, dateFin);
      setSucces(`${interim.interimaire.nom_complet} est désigné intérimaire.`);
      setInterimaireId("");
      setDateDebut("");
      setDateFin("");
      interims.recharger();
    } catch (e) {
      setErreur(messageErreur(e));
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <>
      <EntetePage
        titre="Intérim"
        description="Désignez un agent de votre service pour valider les demandes à votre place pendant votre absence."
      />

      <div className="grid gap-6 lg:grid-cols-5">
        <form onSubmit={designer} className="carte space-y-5 p-6 lg:col-span-2">
          <h2 className="text-base font-semibold">Désigner un intérimaire</h2>
          <p className="text-sm text-encre-douce">
            Possible uniquement pendant une absence de votre part : un congé demandé ou validé doit couvrir toute
            la période. Un seul intérimaire à la fois.
          </p>

          {succes && <BandeauSucces message={succes} />}

          <div>
            <label htmlFor="agent" className="etiquette">
              Agent
            </label>
            <select
              id="agent"
              required
              value={interimaireId}
              onChange={(e) => setInterimaireId(e.target.value)}
              className="champ"
            >
              <option value="">Choisir un agent</option>
              {agents.donnees?.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.nom_complet}
                </option>
              ))}
            </select>
            {agents.erreur && <p className="mt-2 text-sm text-rouge-fonce">{agents.erreur}</p>}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="interim-debut" className="etiquette">
                Du
              </label>
              <input
                id="interim-debut"
                type="date"
                required
                min={aujourdhui}
                value={dateDebut}
                onChange={(e) => {
                  setDateDebut(e.target.value);
                  if (!dateFin || dateFin < e.target.value) setDateFin(e.target.value);
                }}
                className="champ"
              />
            </div>
            <div>
              <label htmlFor="interim-fin" className="etiquette">
                Au
              </label>
              <input
                id="interim-fin"
                type="date"
                required
                min={dateDebut || aujourdhui}
                value={dateFin}
                onChange={(e) => setDateFin(e.target.value)}
                className="champ"
              />
            </div>
          </div>

          {erreur && <BandeauErreur message={erreur} />}

          <button type="submit" disabled={envoi} className="btn-primaire">
            {envoi ? "Enregistrement…" : "Désigner l’intérimaire"}
          </button>
        </form>

        <section aria-labelledby="titre-interims" className="lg:col-span-3">
          <h2 id="titre-interims" className="mb-3 text-base font-semibold">
            Intérims en cours et à venir
          </h2>
          {interims.chargement && <Chargement />}
          {interims.erreur && <BandeauErreur message={interims.erreur} surReessayer={interims.recharger} />}
          {interims.donnees && interims.donnees.length === 0 && (
            <EtatVide titre="Aucun intérim" texte="Aucun intérimaire n’est désigné pour le moment." />
          )}
          {interims.donnees && interims.donnees.length > 0 && (
            <div className="carte overflow-x-auto">
              <table className="w-full min-w-[30rem] text-left text-sm">
                <thead className="border-b border-ligne bg-fond text-xs uppercase tracking-wide text-encre-douce">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-semibold">
                      Intérimaire
                    </th>
                    <th scope="col" className="px-4 py-3 font-semibold">
                      Période
                    </th>
                    <th scope="col" className="px-4 py-3 font-semibold">
                      État
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ligne">
                  {interims.donnees.map((interim) => (
                    <tr key={interim.id}>
                      <td className="px-4 py-3 font-medium">{interim.interimaire.nom_complet}</td>
                      <td className="px-4 py-3">
                        du {formaterDate(interim.date_debut)} au {formaterDate(interim.date_fin)}
                      </td>
                      <td className="px-4 py-3">
                        <EtatInterimBadge enCours={interim.date_debut <= aujourdhui} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </>
  );
}