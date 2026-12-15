"""Dépendances FastAPI partagées par les routes."""
from datetime import date

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DemandeConge, Utilisateur
from app.security import lire_jeton

# auto_error=False : on renvoie nous-mêmes un 401 (et non un 403) quand l'en-tête manque.
schema_bearer = HTTPBearer(auto_error=False)


def utilisateur_courant(
    identifiants: HTTPAuthorizationCredentials | None = Depends(schema_bearer),
    db: Session = Depends(get_db),
) -> Utilisateur:
    """Identifie l'utilisateur à partir du jeton Bearer, ou répond 401."""
    non_authentifie = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise ou session expirée.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if identifiants is None:
        raise non_authentifie
    utilisateur_id = lire_jeton(identifiants.credentials)
    if utilisateur_id is None:
        raise non_authentifie
    utilisateur = db.get(Utilisateur, utilisateur_id)
    if utilisateur is None:  # compte supprimé depuis l'émission du jeton
        raise non_authentifie
    return utilisateur


def date_du_jour() -> date:
    """Date du jour. C'est une dépendance pour pouvoir la fixer dans les tests."""
    return date.today()


def demande_ou_404(demande_id: int, db: Session = Depends(get_db)) -> DemandeConge:
    """Charge la demande désignée dans l'URL, ou répond 404."""
    demande = db.get(DemandeConge, demande_id)
    if demande is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable.")
    return demande