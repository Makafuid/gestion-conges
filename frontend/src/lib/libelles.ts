import type { Role } from "@/lib/types";

const LIBELLES_ROLES: Record<Role, string> = {
  agent: "Agent",
  chef_service: "Chef de service",
  gestionnaire_rh: "Gestionnaire RH",
};

export function libelleRole(role: Role): string {
  return LIBELLES_ROLES[role];
}

/** Premier mot du nom complet, pour les formules de politesse ("Bonjour, Kossi"). */
export function prenom(nomComplet: string): string {
  return nomComplet.trim().split(/\s+/)[0] ?? nomComplet;
}