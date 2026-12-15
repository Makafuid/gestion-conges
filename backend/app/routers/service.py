"""Routes du chef de service : agents du service et gestion de l'intérim."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependances import date_du_jour, utilisateur_courant
from app.models import Interim, Role, Utilisateur
from app.schemas.demandes import UtilisateurResume
from app.schemas.interim import InterimEntree, InterimSortie
from app.services.decisions import designer_interim
from app.services.erreurs import AccesRefuse

router = APIRouter(prefix="/service", tags=["Service et intérim"])


def _exiger_chef(utilisateur: Utilisateur) -> None:
    if utilisateur.role != Role.CHEF_SERVICE:
        raise AccesRefuse("Cette fonction est réservée aux chefs de service.")


@router.get("/agents", response_model=list[UtilisateurResume])
def agents_du_service(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
):
    """Agents du service du chef : les intérimaires possibles."""
    _exiger_chef(utilisateur)
    return db.scalars(
        select(Utilisateur)
        .where(Utilisateur.service_id == utilisateur.service_id, Utilisateur.role == Role.AGENT)
        .order_by(Utilisateur.nom_complet)
    ).all()


@router.get("/interims", response_model=list[InterimSortie])
def interims_du_service(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Intérims en cours ou à venir dans le service du chef."""
    _exiger_chef(utilisateur)
    return db.scalars(
        select(Interim)
        .where(Interim.service_id == utilisateur.service_id, Interim.date_fin >= aujourdhui)
        .order_by(Interim.date_debut)
    ).all()


@router.post("/interims", response_model=InterimSortie, status_code=201)
def designer(
    donnees: InterimEntree,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Désigne un intérimaire pendant l'absence du chef (règles dans le service décisions)."""
    interimaire = db.get(Utilisateur, donnees.interimaire_id)
    if interimaire is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Intérimaire introuvable.")
    interim = designer_interim(
        db, utilisateur, interimaire, donnees.date_debut, donnees.date_fin, aujourdhui
    )
    db.commit()
    return interim