"""Formats d'entrée et de sortie des demandes, des soldes et de la durée."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.models import Action, Periode, Role, Statut, TypeConge


class UtilisateurResume(BaseModel):
    """Identité minimale d'une personne, pour les listes et l'historique."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    nom_complet: str
    role: Role


class DemandeEntree(BaseModel):
    type: TypeConge
    date_debut: date
    periode_debut: Periode = Periode.MATIN
    date_fin: date
    periode_fin: Periode = Periode.APRES_MIDI
    motif: str | None = Field(default=None, max_length=500)


class DecisionEntree(BaseModel):
    approuver: bool
    commentaire: str | None = Field(default=None, max_length=500)


class InterruptionEntree(BaseModel):
    date_retour: date
    commentaire: str | None = Field(default=None, max_length=500)


class HistoriqueSortie(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: Action
    nouveau_statut: Statut
    commentaire: str | None
    date_action: datetime
    acteur: UtilisateurResume


class DemandeSortie(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: TypeConge
    date_debut: date
    periode_debut: Periode
    date_fin: date
    periode_fin: Periode
    nb_demi_journees: int
    motif: str | None
    statut: Statut
    date_retour_anticipe: date | None
    demi_journees_prises: int | None
    cree_le: datetime
    demandeur: UtilisateurResume
    historique: list[HistoriqueSortie]

    @computed_field
    @property
    def nb_jours(self) -> float:
        """Durée demandée en jours (les demi-journées donnent des .5)."""
        return self.nb_demi_journees / 2

    @computed_field
    @property
    def jours_pris(self) -> float | None:
        """Jours réellement pris, renseigné seulement pour un congé interrompu."""
        if self.demi_journees_prises is None:
            return None
        return self.demi_journees_prises / 2


class DureeSortie(BaseModel):
    nb_demi_journees: int

    @computed_field
    @property
    def nb_jours(self) -> float:
        return self.nb_demi_journees / 2


class SoldeSortie(BaseModel):
    """Solde d'un agent pour une année, exprimé en jours."""
    annee: int
    report: float              # report entrant au 1er janvier
    report_consomme: float
    report_restant: float      # 0 une fois le 31 mars passé
    dotation_annuelle: float   # 25 jours
    dotation_consommee: float
    dotation_restante: float
    en_attente: float          # jours réservés par des demandes pas encore décidées
    permission_consommee: float
    permission_restante: float
    plafond_permission: float  # 10 jours
    disponible: float          # report restant + dotation restante