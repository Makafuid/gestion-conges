import {
  CalendarClock,
  CalendarRange,
  CheckCheck,
  ClipboardList,
  FilePlus2,
  LayoutDashboard,
  Users,
  type LucideIcon,
} from "lucide-react";
import type { Utilisateur } from "@/lib/types";

export interface ElementNavigation {
  href: string;
  libelle: string;
  description: string;
  icone: LucideIcon;
  /** Qui voit cet écran. C'est une commodité d'interface : le backend refuse de toute
   *  façon les accès non autorisés (réponse 403). */
  visible: (utilisateur: Utilisateur) => boolean;
}

export interface GroupeNavigation {
  titre: string;
  elements: ElementNavigation[];
}

const tous = () => true;
const estChef = (u: Utilisateur) => u.role === "chef_service";
const estRh = (u: Utilisateur) => u.role === "gestionnaire_rh";
/** Chef de service, gestionnaire RH, ou agent intérimaire de son service. */
const estResponsable = (u: Utilisateur) => estChef(u) || estRh(u) || u.interim_actif;

export const GROUPES_NAVIGATION: GroupeNavigation[] = [
  {
    titre: "Mon espace",
    elements: [
      {
        href: "/tableau-de-bord",
        libelle: "Tableau de bord",
        description: "Votre solde de congés et vos dernières demandes.",
        icone: LayoutDashboard,
        visible: tous,
      },
      {
        href: "/nouvelle-demande",
        libelle: "Nouvelle demande",
        description: "Déposer une demande de congé annuel ou de permission exceptionnelle.",
        icone: FilePlus2,
        visible: tous,
      },
      {
        href: "/mes-demandes",
        libelle: "Mes demandes",
        description: "Suivre vos demandes, consulter leur historique ou les annuler.",
        icone: ClipboardList,
        visible: tous,
      },
    ],
  },
  {
    titre: "Gestion",
    elements: [
      {
        href: "/validations",
        libelle: "Validations",
        description: "Examiner et décider des demandes qui vous sont soumises.",
        icone: CheckCheck,
        visible: estResponsable,
      },
      {
        href: "/planning",
        libelle: "Planning",
        description: "Consulter les absences du service sur une période.",
        icone: CalendarRange,
        visible: estResponsable,
      },
      {
        href: "/interim",
        libelle: "Intérim",
        description: "Désigner un intérimaire pendant votre absence.",
        icone: Users,
        visible: estChef,
      },
      {
        href: "/conges-en-cours",
        libelle: "Congés en cours",
        description: "Voir les congés en cours et enregistrer un retour anticipé.",
        icone: CalendarClock,
        visible: estRh,
      },
    ],
  },
];

/** Élément de menu correspondant à une adresse (ou null pour une page hors menu). */
export function elementPourChemin(chemin: string): ElementNavigation | null {
  for (const groupe of GROUPES_NAVIGATION) {
    for (const element of groupe.elements) {
      if (chemin === element.href || chemin.startsWith(`${element.href}/`)) return element;
    }
  }
  return null;
}