"""Décisions sur les demandes de congé : validation, refus, intérim, annulation, interruption.

Règles du sujet appliquées ici :
- une demande est validée par le chef de service, puis par le gestionnaire RH,
  et tout refus doit être motivé ;
- personne ne valide sa propre demande : celle d'un chef de service va directement
  à la RH, et celle d'un gestionnaire RH doit être approuvée par un autre gestionnaire ;
- pendant son absence, un chef de service peut désigner un intérimaire qui valide à sa place ;
- plus de la moitié des agents d'un service ne peuvent pas être absents le même jour,
  même si plusieurs demandes sont validées en même temps ;
- un agent peut annuler sa demande tant que le congé n'a pas commencé ;
- la RH peut interrompre un congé en cours : seuls les jours pris sont décomptés ;
- chaque décision (qui, quand, quoi, pourquoi) est conservée dans l'historique.

Comme pour les dépôts, ces fonctions ne font pas de commit : elles écrivent avec flush()
et la route valide la transaction. Celle-ci a démarré par BEGIN IMMEDIATE : deux
approbations simultanées passent donc l'une après l'autre, et la seconde voit déjà
l'effet de la première dans le contrôle des 50 %.
"""
from collections import Counter
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Action,
    DemandeConge,
    HistoriqueDemande,
    Interim,
    Role,
    Statut,
    Utilisateur,
)
from app.services.calendrier import est_jour_ouvre
from app.services.erreurs import AccesRefuse, RegleMetierError
from app.services.soldes import STATUTS_COMPTES, demi_journees_decomptees

# Statuts qui comptent comme une absence réelle pour la règle des 50 %.
# Les demandes en attente ne comptent pas : elles ne sont pas encore acceptées.
STATUTS_ABSENCE = (Statut.VALIDEE, Statut.INTERROMPUE)


# --- Outils internes ---------------------------------------------------------

def _ajouter_historique(
    db: Session,
    demande: DemandeConge,
    acteur: Utilisateur,
    action: Action,
    commentaire: str | None = None,
) -> None:
    """Ajoute une ligne au journal de la demande (à appeler après le changement de statut)."""
    db.add(
        HistoriqueDemande(
            demande_id=demande.id,
            acteur_id=acteur.id,
            action=action,
            nouveau_statut=demande.statut,
            commentaire=commentaire,
        )
    )
    db.flush()


def _motif_obligatoire(commentaire: str | None) -> str:
    """Un refus doit être motivé : on rejette un motif absent ou fait d'espaces."""
    motif = (commentaire or "").strip()
    if not motif:
        raise RegleMetierError("Un refus doit être motivé.")
    return motif


def _fin_effective(demande: DemandeConge) -> date:
    """Dernier jour d'absence : la veille du retour anticipé si le congé a été interrompu."""
    if demande.statut == Statut.INTERROMPUE and demande.date_retour_anticipe:
        return demande.date_retour_anticipe - timedelta(days=1)
    return demande.date_fin


def _jours_absence(demande: DemandeConge) -> set[date]:
    """Jours ouvrés pendant lesquels l'agent est absent (même une demi-journée compte)."""
    jours = set()
    jour = demande.date_debut
    fin = _fin_effective(demande)
    while jour <= fin:
        if est_jour_ouvre(jour):
            jours.add(jour)
        jour += timedelta(days=1)
    return jours


# --- Règle des 50 % ----------------------------------------------------------

def verifier_regle_des_50_pourcent(db: Session, demande: DemandeConge) -> None:
    """Lève RegleMetierError si accepter `demande` ferait dépasser la moitié d'absents.

    Pour chaque jour ouvré de la demande, on compte les agents du service déjà absents
    (demandes validées ou interrompues), plus le demandeur. Plus de la moitié de
    l'effectif est interdit : exactement la moitié reste permis.
    Hypothèse : un service d'une seule personne est exempté, sinon aucune absence
    n'y serait jamais possible.
    """
    service_id = demande.demandeur.service_id
    effectif = db.scalar(
        select(func.count(Utilisateur.id)).where(Utilisateur.service_id == service_id)
    )
    if effectif < 2:
        return

    # On ne charge que les demandes du service qui touchent la période concernée.
    autres = db.scalars(
        select(DemandeConge)
        .join(Utilisateur, DemandeConge.demandeur_id == Utilisateur.id)
        .where(
            Utilisateur.service_id == service_id,
            DemandeConge.id != demande.id,
            DemandeConge.statut.in_(STATUTS_ABSENCE),
            DemandeConge.date_debut <= demande.date_fin,
            DemandeConge.date_fin >= demande.date_debut,
        )
    ).all()

    absents_par_jour: Counter[date] = Counter()
    for autre in autres:
        for jour in _jours_absence(autre):
            absents_par_jour[jour] += 1

    for jour in sorted(_jours_absence(demande)):
        # Le demandeur compte pour un : (absents + 1) / effectif ne doit pas dépasser 1/2.
        if (absents_par_jour[jour] + 1) * 2 > effectif:
            raise RegleMetierError(
                f"Plus de la moitié des agents du service seraient absents le "
                f"{jour:%d/%m/%Y} : la demande ne peut pas être acceptée."
            )


# --- Validation et refus -----------------------------------------------------

def _interimaire_actif(db: Session, service_id: int, jour: date) -> int | None:
    """Identifiant de l'intérimaire du service à la date donnée, s'il y en a un."""
    return db.scalar(
        select(Interim.interimaire_id).where(
            Interim.service_id == service_id,
            Interim.date_debut <= jour,
            Interim.date_fin >= jour,
        )
    )


def _peut_decider_comme_chef(
    db: Session, acteur: Utilisateur, demande: DemandeConge, aujourdhui: date
) -> bool:
    """Chef du service du demandeur, ou son intérimaire en cours, jamais pour soi-même."""
    if acteur.id == demande.demandeur_id:
        return False
    if acteur.service_id != demande.demandeur.service_id:
        return False
    if acteur.role == Role.CHEF_SERVICE:
        return True
    return _interimaire_actif(db, acteur.service_id, aujourdhui) == acteur.id


def _decision_chef(
    db: Session, acteur: Utilisateur, demande: DemandeConge,
    approuver: bool, commentaire: str | None, aujourdhui: date,
) -> None:
    if not _peut_decider_comme_chef(db, acteur, demande, aujourdhui):
        raise AccesRefuse(
            "Seul le chef de service du demandeur, ou son intérimaire, "
            "peut traiter cette demande."
        )
    if approuver:
        # Contrôle anticipé : inutile de transmettre à la RH une demande déjà impossible.
        verifier_regle_des_50_pourcent(db, demande)
        demande.statut = Statut.EN_ATTENTE_RH
        _ajouter_historique(db, demande, acteur, Action.VALIDEE_CHEF, commentaire)
    else:
        motif = _motif_obligatoire(commentaire)
        demande.statut = Statut.REFUSEE
        _ajouter_historique(db, demande, acteur, Action.REFUSEE_CHEF, motif)


def _decision_rh(
    db: Session, acteur: Utilisateur, demande: DemandeConge,
    approuver: bool, commentaire: str | None,
) -> None:
    if acteur.role != Role.GESTIONNAIRE_RH:
        raise AccesRefuse("Seul un gestionnaire RH peut donner l'accord final.")
    if acteur.id == demande.demandeur_id:
        raise AccesRefuse(
            "Un gestionnaire RH ne peut pas approuver sa propre demande : "
            "un autre gestionnaire RH doit s'en charger."
        )
    if approuver:
        # Contrôle décisif : il est refait ici, juste avant d'accepter, car d'autres
        # demandes ont pu être acceptées depuis la validation du chef.
        verifier_regle_des_50_pourcent(db, demande)
        demande.statut = Statut.VALIDEE
        _ajouter_historique(db, demande, acteur, Action.APPROUVEE_RH, commentaire)
    else:
        motif = _motif_obligatoire(commentaire)
        demande.statut = Statut.REFUSEE
        _ajouter_historique(db, demande, acteur, Action.REFUSEE_RH, motif)


def decider(
    db: Session,
    acteur: Utilisateur,
    demande: DemandeConge,
    approuver: bool,
    commentaire: str | None = None,
    aujourdhui: date | None = None,
) -> DemandeConge:
    """Valide ou refuse une demande à l'étape où elle se trouve (chef de service, puis RH)."""
    aujourdhui = aujourdhui or date.today()

    if demande.statut == Statut.EN_ATTENTE_CHEF:
        _decision_chef(db, acteur, demande, approuver, commentaire, aujourdhui)
    elif demande.statut == Statut.EN_ATTENTE_RH:
        _decision_rh(db, acteur, demande, approuver, commentaire)
    else:
        raise RegleMetierError("Cette demande n'est plus en attente de décision.")
    return demande


# --- Annulation et interruption ----------------------------------------------

def annuler(
    db: Session, acteur: Utilisateur, demande: DemandeConge, aujourdhui: date | None = None
) -> DemandeConge:
    """Annulation par l'agent, tant que le congé n'a pas commencé.

    Les jours sont restitués automatiquement : une demande annulée ne compte plus
    dans le calcul du solde. Hypothèse : le congé commence à sa date de début.
    """
    aujourdhui = aujourdhui or date.today()

    if acteur.id != demande.demandeur_id:
        raise AccesRefuse("Seul le demandeur peut annuler sa demande.")
    if demande.statut not in (Statut.EN_ATTENTE_CHEF, Statut.EN_ATTENTE_RH, Statut.VALIDEE):
        raise RegleMetierError("Cette demande ne peut plus être annulée.")
    if demande.date_debut <= aujourdhui:
        raise RegleMetierError(
            "Le congé a déjà commencé : seul un gestionnaire RH peut l'interrompre."
        )

    demande.statut = Statut.ANNULEE
    _ajouter_historique(db, demande, acteur, Action.ANNULEE)
    return demande


def interrompre(
    db: Session,
    acteur: Utilisateur,
    demande: DemandeConge,
    date_retour: date,
    commentaire: str | None = None,
    aujourdhui: date | None = None,
) -> DemandeConge:
    """Interruption d'un congé en cours par la RH (retour anticipé de l'agent).

    `date_retour` est le premier jour de reprise (le matin) : les jours qui la
    précèdent sont décomptés, les suivants sont restitués.
    """
    aujourdhui = aujourdhui or date.today()

    if acteur.role != Role.GESTIONNAIRE_RH:
        raise AccesRefuse("Seul un gestionnaire RH peut interrompre un congé en cours.")
    if acteur.id == demande.demandeur_id:
        raise AccesRefuse(
            "Un gestionnaire RH ne peut pas interrompre son propre congé : "
            "un autre gestionnaire RH doit s'en charger."
        )
    if demande.statut != Statut.VALIDEE:
        raise RegleMetierError("Seul un congé validé peut être interrompu.")
    if demande.date_debut > aujourdhui:
        raise RegleMetierError(
            "Ce congé n'a pas encore commencé : l'agent doit l'annuler, pas l'interrompre."
        )
    if date_retour <= demande.date_debut or date_retour > demande.date_fin:
        raise RegleMetierError(
            "La date de retour doit se situer après le début du congé et au plus tard "
            "à sa date de fin."
        )
    if date_retour < aujourdhui:
        raise RegleMetierError("La date de retour ne peut pas être dans le passé.")

    demande.statut = Statut.INTERROMPUE
    demande.date_retour_anticipe = date_retour
    # Seuls les jours réellement pris sont décomptés.
    demande.demi_journees_prises = demi_journees_decomptees(demande)
    _ajouter_historique(db, demande, acteur, Action.INTERROMPUE, commentaire)
    return demande


# --- Intérim -----------------------------------------------------------------

def designer_interim(
    db: Session,
    chef: Utilisateur,
    interimaire: Utilisateur,
    date_debut: date,
    date_fin: date,
    aujourdhui: date | None = None,
) -> Interim:
    """Un chef de service désigne un intérimaire pendant son absence.

    Hypothèses (documentées dans le README) :
    - l'intérimaire est un simple agent du même service (jamais un gestionnaire RH,
      pour qu'une même personne ne valide pas les deux étapes) ;
    - un seul intérim à la fois par service ;
    - la période doit être couverte par un congé du chef, demandé ou validé.
    """
    aujourdhui = aujourdhui or date.today()

    if chef.role != Role.CHEF_SERVICE:
        raise AccesRefuse("Seul un chef de service peut désigner un intérimaire.")
    if date_fin < date_debut:
        raise RegleMetierError("La date de fin de l'intérim précède sa date de début.")
    if date_debut < aujourdhui:
        raise RegleMetierError("L'intérim ne peut pas commencer dans le passé.")
    if interimaire.id == chef.id:
        raise RegleMetierError("Un chef de service ne peut pas se désigner lui-même.")
    if interimaire.service_id != chef.service_id:
        raise RegleMetierError("L'intérimaire doit appartenir au même service que le chef.")
    if interimaire.role != Role.AGENT:
        raise RegleMetierError("L'intérimaire doit être un agent du service.")

    deja_designe = db.scalar(
        select(Interim.id).where(
            Interim.service_id == chef.service_id,
            Interim.date_debut <= date_fin,
            Interim.date_fin >= date_debut,
        )
    )
    if deja_designe is not None:
        raise RegleMetierError("Un intérim est déjà désigné sur cette période pour ce service.")

    # La période entière doit tomber dans une absence du chef.
    conges_du_chef = db.scalars(
        select(DemandeConge).where(
            DemandeConge.demandeur_id == chef.id,
            DemandeConge.statut.in_(STATUTS_COMPTES),
        )
    ).all()
    couvert = any(
        c.date_debut <= date_debut and _fin_effective(c) >= date_fin for c in conges_du_chef
    )
    if not couvert:
        raise RegleMetierError(
            "Un intérim ne peut être désigné que pendant une absence du chef de service "
            "(congé demandé ou validé couvrant toute la période)."
        )

    interim = Interim(
        service_id=chef.service_id,
        interimaire_id=interimaire.id,
        designe_par_id=chef.id,
        date_debut=date_debut,
        date_fin=date_fin,
    )
    db.add(interim)
    db.flush()
    return interim