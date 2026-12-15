"""Erreurs métier.

Les services lèvent ces exceptions quand une règle de gestion est violée.
Les routes les transformeront en réponses HTTP avec un message lisible.
"""


class RegleMetierError(Exception):
    """Violation d'une règle de gestion (le message est destiné à l'utilisateur)."""


class SoldeInsuffisant(RegleMetierError):
    """Le solde disponible ne couvre pas la demande."""


class AccesRefuse(RegleMetierError):
    """L'utilisateur n'a pas le droit d'effectuer cette action (la route répondra 403)."""