"""Route du solde de congés de l'utilisateur connecté."""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependances import date_du_jour, utilisateur_courant
from app.models import DemandeConge, Utilisateur
from app.schemas.demandes import SoldeSortie
from app.services.soldes import (
    DOTATION_ANNUELLE,
    PLAFOND_PERMISSION,
    Solde,
    calculer_solde,
)

router = APIRouter(tags=["Soldes"])


def _jours(demi_journees: int) -> float:
    return demi_journees / 2


def _en_jours(solde: Solde) -> SoldeSortie:
    """Convertit le solde (en demi-journées) en jours pour l'interface."""
    return SoldeSortie(
        annee=solde.annee,
        report=_jours(solde.report),
        report_consomme=_jours(solde.report_consomme),
        report_restant=_jours(solde.report_restant),
        dotation_annuelle=_jours(DOTATION_ANNUELLE),
        dotation_consommee=_jours(solde.dotation_consommee),
        dotation_restante=_jours(solde.dotation_restante),
        en_attente=_jours(solde.en_attente),
        permission_consommee=_jours(solde.permission_consommee),
        permission_restante=_jours(solde.permission_restante),
        plafond_permission=_jours(PLAFOND_PERMISSION),
        disponible=_jours(solde.disponible),
    )


@router.get("/solde", response_model=SoldeSortie)
def mon_solde(
    annee: int | None = Query(default=None, ge=2020, le=2100),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Solde de l'agent connecté pour l'année demandée (l'année en cours par défaut)."""
    demandes = db.scalars(
        select(DemandeConge).where(DemandeConge.demandeur_id == utilisateur.id)
    ).all()
    solde = calculer_solde(
        demandes, annee or aujourdhui.year, settings.annee_demarrage, aujourdhui
    )
    return _en_jours(solde)