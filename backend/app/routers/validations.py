"""Routes de travail des responsables : demandes à traiter, planning, congés en cours."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependances import date_du_jour, utilisateur_courant
from app.models import Utilisateur
from app.schemas.demandes import DemandeSortie
from app.services import consultation

router = APIRouter(tags=["Validations et planning"])


@router.get("/validations", response_model=list[DemandeSortie])
def demandes_a_traiter(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """File de l'utilisateur : chef/intérimaire (son service) ou RH (déjà validées par le chef)."""
    return consultation.demandes_a_traiter(db, utilisateur, aujourdhui)


@router.get("/planning", response_model=list[DemandeSortie])
def planning_du_service(
    debut: date,
    fin: date,
    service_id: int | None = None,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Absences du service sur une période (la RH peut filtrer par service)."""
    return consultation.planning(db, utilisateur, debut, fin, service_id, aujourdhui)


@router.get("/rh/conges-en-cours", response_model=list[DemandeSortie])
def conges_en_cours(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Congés validés actuellement en cours (réservé à la RH)."""
    return consultation.conges_en_cours(db, utilisateur, aujourdhui)