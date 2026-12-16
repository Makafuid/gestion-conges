"""Formats d'entrée et de sortie de l'authentification."""
from pydantic import BaseModel, ConfigDict, Field

from app.models import Role


class ConnexionEntree(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    mot_de_passe: str = Field(min_length=1, max_length=128)


class ServiceSortie(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nom: str


class UtilisateurSortie(BaseModel):
    """Ce que l'API révèle d'un utilisateur : jamais le hash du mot de passe."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    nom_complet: str
    role: Role
    service: ServiceSortie
    # Vrai si l'utilisateur est l'intérimaire de son service aujourd'hui : il peut
    # alors valider les demandes et consulter le planning (calculé par la route).
    interim_actif: bool = False


class ConnexionSortie(BaseModel):
    access_token: str
    token_type: str = "bearer"
    utilisateur: UtilisateurSortie