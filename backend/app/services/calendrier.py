"""Calcul des durées de congé : jours ouvrés et demi-journées.

Règles du sujet appliquées ici :
- seuls les jours ouvrés (lundi au vendredi) sont décomptés ;
- un congé peut commencer ou se terminer par une demi-journée.

Toutes les durées sont des entiers en demi-journées (1 jour = 2). On évite
ainsi les nombres décimaux et leurs erreurs d'arrondi dans les soldes.
"""
from datetime import date, timedelta

from app.models import Periode


def est_jour_ouvre(jour: date) -> bool:
    """Lundi (0) à vendredi (4) : les jours fériés ne sont pas gérés (hypothèse README)."""
    return jour.weekday() < 5


def compter_demi_journees(
    date_debut: date, periode_debut: Periode, date_fin: date, periode_fin: Periode
) -> int:
    """Nombre de demi-journées ouvrées entre deux dates incluses.

    periode_debut = APRES_MIDI : le premier jour n'est pris qu'à partir de l'après-midi.
    periode_fin   = MATIN      : le dernier jour n'est pris que jusqu'au matin.
    """
    if date_fin < date_debut:
        raise ValueError("La date de fin précède la date de début.")
    if (
        date_debut == date_fin
        and periode_debut == Periode.APRES_MIDI
        and periode_fin == Periode.MATIN
    ):
        raise ValueError("Une même journée ne peut pas aller de l'après-midi au matin.")

    total = 0
    jour = date_debut
    while jour <= date_fin:
        if est_jour_ouvre(jour):
            # Index de la première et de la dernière demi-journée prise ce jour-là
            # (0 = matin, 1 = après-midi). Une journée entière va de 0 à 1.
            premiere = 1 if (jour == date_debut and periode_debut == Periode.APRES_MIDI) else 0
            derniere = 0 if (jour == date_fin and periode_fin == Periode.MATIN) else 1
            total += derniere - premiere + 1
        jour += timedelta(days=1)
    return total


def ajouter_jours_ouvres(jour: date, nombre: int) -> date:
    """Avance de `nombre` jours ouvrés (les week-ends sont sautés)."""
    resultat = jour
    restants = nombre
    while restants > 0:
        resultat += timedelta(days=1)
        if est_jour_ouvre(resultat):
            restants -= 1
    return resultat


def preavis_respecte(aujourdhui: date, date_debut: date, jours_minimum: int = 5) -> bool:
    """Un congé annuel doit être demandé au moins 5 jours ouvrés à l'avance.

    Hypothèse : demandé un lundi, le congé peut commencer au plus tôt le lundi suivant.
    """
    return date_debut >= ajouter_jours_ouvres(aujourdhui, jours_minimum)