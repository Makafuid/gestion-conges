"""Formats d'entrée et de sortie de l'intérim."""
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.schemas.demandes import UtilisateurResume


class InterimEntree(BaseModel):
    interimaire_id: int
    date_debut: date
    date_fin: date


class InterimSortie(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date_debut: date
    date_fin: date
    interimaire: UtilisateurResume
    designe_par: UtilisateurResume