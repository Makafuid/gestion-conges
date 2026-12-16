import { redirect } from "next/navigation";

/** La racine n'a pas de contenu : on envoie vers le tableau de bord.
 *  Si l'utilisateur n'est pas connecté, la coque de l'application le redirige vers la connexion. */
export default function PageAccueil() {
  redirect("/tableau-de-bord");
}