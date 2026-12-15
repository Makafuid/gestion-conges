"""Calcul des soldes de congés.

Règles du sujet appliquées ici :
- 25 jours de congé annuel par an ;
- jours non pris reportés sur l'année suivante, dans la limite de 10 jours ;
- jours reportés consommés en premier, mais seulement pour des congés pris avant
  le 31 mars (au-delà, ils sont perdus) ;
- permission exceptionnelle : hors solde annuel, limitée à 10 jours par an ;
- une demande n'est acceptée que si le solde suffit, demandes en attente comprises.

Le solde n'est jamais stocké : il est recalculé à partir des demandes. Toutes les
durées sont en demi-journées (1 jour = 2), comme dans calendrier.py.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable

from app.models import DemandeConge, Periode, Statut, TypeConge
from app.services.calendrier import compter_demi_journees
from app.services.erreurs import SoldeInsuffisant

DOTATION_ANNUELLE = 50   # 25 jours
PLAFOND_REPORT = 20      # 10 jours
PLAFOND_PERMISSION = 20  # 10 jours

STATUTS_EN_ATTENTE = frozenset({Statut.EN_ATTENTE_CHEF, Statut.EN_ATTENTE_RH})
# Statuts qui consomment ou réservent des jours. Une demande refusée ou annulée
# ne compte pas ; une demande interrompue ne compte que pour les jours réellement pris.
STATUTS_COMPTES = STATUTS_EN_ATTENTE | {Statut.VALIDEE, Statut.INTERROMPUE}


@dataclass(frozen=True)
class Solde:
    """Situation d'un agent pour une année donnée (tout en demi-journées)."""

    annee: int
    report: int               # report entrant au 1er janvier (déjà plafonné)
    report_consomme: int      # jours pris jusqu'au 31 mars, imputés sur le report
    dotation_consommee: int   # jours imputés sur les 25 jours de l'année
    en_attente: int           # information : jours de congé annuel pas encore décidés
    permission_consommee: int
    report_restant: int       # 0 une fois le 31 mars passé : le report est perdu
    dotation_restante: int
    permission_restante: int

    @property
    def disponible(self) -> int:
        """Jours encore demandables en congé annuel."""
        return self.report_restant + self.dotation_restante


def formater_jours(demi_journees: int) -> str:
    """12 -> '6', 5 -> '2,5' (pour les messages destinés à l'utilisateur)."""
    return f"{demi_journees / 2:g}".replace(".", ",")


def _demi_journees_dans(demande: DemandeConge, debut_fenetre: date, fin_fenetre: date) -> int:
    """Demi-journées ouvrées de la demande qui tombent dans la fenêtre [début, fin].

    Sert à découper un congé par année ou autour du 31 mars. Pour une demande
    interrompue, on s'arrête la veille de la date de retour anticipé (hypothèse :
    l'agent reprend le matin de cette date).
    """
    debut, periode_debut = demande.date_debut, demande.periode_debut
    if demande.statut == Statut.INTERROMPUE:
        if demande.date_retour_anticipe is None:
            raise ValueError("Une demande interrompue doit avoir une date de retour anticipé.")
        fin, periode_fin = demande.date_retour_anticipe - timedelta(days=1), Periode.APRES_MIDI
    else:
        fin, periode_fin = demande.date_fin, demande.periode_fin

    debut_utile = max(debut, debut_fenetre)
    fin_utile = min(fin, fin_fenetre)
    if fin_utile < debut_utile:
        return 0

    # Si on a coupé le congé, la partie conservée commence/finit sur une journée entière.
    if debut_utile != debut:
        periode_debut = Periode.MATIN
    if fin_utile != fin:
        periode_fin = Periode.APRES_MIDI
    return compter_demi_journees(debut_utile, periode_debut, fin_utile, periode_fin)


def _consommation_annuelle(
    demandes: list[DemandeConge], annee: int, report: int
) -> tuple[int, int]:
    """Retourne (jours imputés sur le report, jours imputés sur la dotation) pour l'année.

    Les congés annuels pris jusqu'au 31 mars consomment le report en premier.
    Tout le reste est imputé sur la dotation de 25 jours.
    """
    annuelles = [d for d in demandes if d.type == TypeConge.ANNUEL]
    avant = sum(_demi_journees_dans(d, date(annee, 1, 1), date(annee, 3, 31)) for d in annuelles)
    apres = sum(_demi_journees_dans(d, date(annee, 4, 1), date(annee, 12, 31)) for d in annuelles)

    report_consomme = min(report, avant)
    return report_consomme, (avant - report_consomme) + apres


def _report_entrant(demandes: list[DemandeConge], annee: int, annee_demarrage: int) -> int:
    """Report au 1er janvier de `annee`, calculé année après année depuis le démarrage."""
    report = 0
    for a in range(annee_demarrage, annee):
        _, dotation_consommee = _consommation_annuelle(demandes, a, report)
        # Seuls les jours de la dotation non pris sont reportables : le report
        # de l'année précédente, lui, est perdu s'il n'a pas été utilisé.
        non_pris = max(0, DOTATION_ANNUELLE - dotation_consommee)
        report = min(PLAFOND_REPORT, non_pris)
    return report


def calculer_solde(
    demandes: Iterable[DemandeConge],
    annee: int,
    annee_demarrage: int,
    aujourdhui: date | None = None,
) -> Solde:
    """Calcule le solde d'un agent pour `annee` à partir de toutes ses demandes."""
    aujourdhui = aujourdhui or date.today()
    comptees = [d for d in demandes if d.statut in STATUTS_COMPTES]

    report = _report_entrant(comptees, annee, annee_demarrage)
    report_consomme, dotation_consommee = _consommation_annuelle(comptees, annee, report)

    debut_annee, fin_annee = date(annee, 1, 1), date(annee, 12, 31)
    en_attente = sum(
        _demi_journees_dans(d, debut_annee, fin_annee)
        for d in comptees
        if d.type == TypeConge.ANNUEL and d.statut in STATUTS_EN_ATTENTE
    )
    permission_consommee = sum(
        _demi_journees_dans(d, debut_annee, fin_annee)
        for d in comptees
        if d.type == TypeConge.EXCEPTIONNEL
    )

    # Passé le 31 mars, le report qui reste est perdu.
    report_restant = report - report_consomme if aujourdhui <= date(annee, 3, 31) else 0

    return Solde(
        annee=annee,
        report=report,
        report_consomme=report_consomme,
        dotation_consommee=dotation_consommee,
        en_attente=en_attente,
        permission_consommee=permission_consommee,
        report_restant=report_restant,
        dotation_restante=DOTATION_ANNUELLE - dotation_consommee,
        permission_restante=PLAFOND_PERMISSION - permission_consommee,
    )


def verifier_solde_suffisant(
    existantes: Iterable[DemandeConge], nouvelle: DemandeConge, annee_demarrage: int
) -> None:
    """Lève SoldeInsuffisant si `nouvelle` ne tient pas dans le solde de l'agent.

    `existantes` : les autres demandes de l'agent (sans `nouvelle`).
    `nouvelle` doit déjà porter un statut « compté » (en attente, en général).

    On vérifie toutes les années de la première année de la nouvelle demande
    jusqu'à la dernière année connue : une demande en 2026 réduit le report de 2027
    et peut rendre invalide un congé déjà accepté en 2027.
    """
    if nouvelle.statut not in STATUTS_COMPTES:
        raise ValueError("La nouvelle demande doit avoir un statut en attente ou validé.")

    toutes = [*existantes, nouvelle]
    derniere_annee = max(d.date_fin.year for d in toutes)

    for annee in range(nouvelle.date_debut.year, derniere_annee + 1):
        # La date du jour n'intervient pas ici : on teste la consommation, pas l'expiration.
        solde = calculer_solde(toutes, annee, annee_demarrage, aujourdhui=date(annee, 1, 1))
        if solde.dotation_restante < 0:
            raise SoldeInsuffisant(
                f"Solde de congé annuel insuffisant pour {annee} : il manque "
                f"{formater_jours(-solde.dotation_restante)} jour(s), "
                "demandes en attente comprises."
            )
        if solde.permission_restante < 0:
            raise SoldeInsuffisant(
                f"Plafond de permission exceptionnelle dépassé pour {annee} : "
                f"{formater_jours(PLAFOND_PERMISSION)} jours maximum par an."
            )


def demi_journees_decomptees(demande: DemandeConge) -> int:
    """Demi-journées effectivement décomptées pour la demande, sur toute sa durée.

    Tient compte d'une interruption : seuls les jours avant le retour anticipé comptent.
    """
    return _demi_journees_dans(demande, date.min, date.max)