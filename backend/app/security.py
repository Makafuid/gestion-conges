"""Sécurité : hachage des mots de passe et jetons JWT."""
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import settings

_hasher = PasswordHasher()

# Hash d'un mot de passe bidon. Quand l'email n'existe pas, on vérifie quand même
# contre ce hash : la réponse prend le même temps, ce qui empêche de deviner
# quels emails existent en mesurant la durée de la requête.
HASH_FACTICE = _hasher.hash("mot-de-passe-factice")


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    """Retourne le hash Argon2 (sel aléatoire inclus) du mot de passe."""
    return _hasher.hash(mot_de_passe)


def verifier_mot_de_passe(mot_de_passe: str, hash_stocke: str) -> bool:
    """True si le mot de passe correspond au hash, False dans tous les autres cas."""
    try:
        return _hasher.verify(hash_stocke, mot_de_passe)
    except (VerificationError, InvalidHashError):
        # VerifyMismatchError hérite de VerificationError.
        return False


def creer_jeton(utilisateur_id: int) -> str:
    """Crée un JWT signé contenant l'identifiant de l'utilisateur et sa date d'expiration."""
    maintenant = datetime.now(timezone.utc)
    charge = {
        "sub": str(utilisateur_id),  # la norme impose une chaîne de caractères
        "iat": maintenant,
        "exp": maintenant + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(charge, settings.secret_key, algorithm=settings.algorithm)


def lire_jeton(jeton: str) -> int | None:
    """Retourne l'identifiant de l'utilisateur si le jeton est valide, sinon None.

    Un jeton expiré, mal signé ou malformé est traité de la même façon : refusé.
    On fixe la liste des algorithmes acceptés pour éviter les attaques par
    changement d'algorithme.
    """
    try:
        charge = jwt.decode(jeton, settings.secret_key, algorithms=[settings.algorithm])
        return int(charge["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None