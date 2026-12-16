"""Routes d'authentification : connexion et profil de l'utilisateur connecté."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependances import date_du_jour, utilisateur_courant
from app.models import Utilisateur
from app.schemas.auth import ConnexionEntree, ConnexionSortie, UtilisateurSortie
from app.security import HASH_FACTICE, creer_jeton, verifier_mot_de_passe
from app.services.consultation import est_interimaire_actif

router = APIRouter(prefix="/auth", tags=["Authentification"])


def _profil(db: Session, utilisateur: Utilisateur, aujourdhui: date) -> UtilisateurSortie:
    """Profil public de l'utilisateur, avec l'indicateur d'intérim du jour."""
    profil = UtilisateurSortie.model_validate(utilisateur)
    profil.interim_actif = est_interimaire_actif(db, utilisateur, aujourdhui)
    return profil


@router.post("/connexion", response_model=ConnexionSortie)
def connexion(
    donnees: ConnexionEntree,
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Vérifie les identifiants et renvoie un jeton d'accès."""
    email = donnees.email.strip().lower()
    utilisateur = db.scalar(select(Utilisateur).where(Utilisateur.email == email))

    # On vérifie toujours un hash, même si l'email est inconnu (voir security.py).
    hash_a_verifier = utilisateur.mot_de_passe_hash if utilisateur else HASH_FACTICE
    mot_de_passe_valide = verifier_mot_de_passe(donnees.mot_de_passe, hash_a_verifier)

    if utilisateur is None or not mot_de_passe_valide:
        # Même message dans les deux cas : on ne révèle pas si l'email existe.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect.",
        )
    return {
        "access_token": creer_jeton(utilisateur.id),
        "utilisateur": _profil(db, utilisateur, aujourdhui),
    }


@router.get("/moi", response_model=UtilisateurSortie)
def moi(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Profil de l'utilisateur connecté (le frontend s'en sert pour adapter le menu)."""
    return _profil(db, utilisateur, aujourdhui)