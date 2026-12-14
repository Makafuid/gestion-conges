"""Dépôt des demandes de congé.

Règles du sujet appliquées ici :
- un congé annuel est demandé au moins 5 jours ouvrés à l'avance ;
  une permission exceptionnelle peut l'être le jour même ;
- un agent ne peut pas avoir deux demandes dont les périodes se chevauchent ;
- une demande n'est acceptée que si le solde est suffisant ;
- une demande est validée par le chef de service puis par la RH. Personne ne
  validant sa propre demande, celle d'un chef de service va directement à la RH.

Le service ne fait pas de commit : il écrit avec flush() et la route valide la
transaction. Comme celle-ci a démarré par BEGIN IMMEDIATE, les vérifications
et l'écriture sont atomiques, même si deux demandes arrivent en même temps.
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Action,
    DemandeConge,
    HistoriqueDemande,
    Periode,
    Role,
    Statut,
    TypeConge,
    Utilisateur,
)
from app.services.calendrier import compter_demi_journees, preavis_respecte
from app.services.erreurs import RegleMetierError
from app.services.soldes import STATUTS_COMPTES, verifier_solde_suffisant


def _indice(jour: date, periode: Periode) -> int:
    """Position d'une demi-journée sur une échelle continue (matin pair, après-midi impair)."""
    return jour.toordinal() * 2 + (1 if periode == Periode.APRES_MIDI else 0)


def _bornes(demande: DemandeConge) -> tuple[int, int]:
    """Première et dernière demi-journée occupées par la demande (bornes incluses).

    Pour un congé interrompu, la période s'arrête avant le matin du retour anticipé :
    les jours non pris redeviennent libres.
    """
    debut = _indice(demande.date_debut, demande.periode_debut)
    if demande.statut == Statut.INTERROMPUE and demande.date_retour_anticipe:
        fin = demande.date_retour_anticipe.toordinal() * 2 - 1
    else:
        fin = _indice(demande.date_fin, demande.periode_fin)
    return debut, fin


def _se_chevauchent(a: DemandeConge, b: DemandeConge) -> bool:
    debut_a, fin_a = _bornes(a)
    debut_b, fin_b = _bornes(b)
    return debut_a <= fin_b and debut_b <= fin_a


def statut_initial(role: Role) -> Statut:
    """Premier statut selon le rôle du demandeur.

    Un agent passe d'abord par son chef de service. Un chef de service ne peut pas
    valider sa propre demande : elle part directement à la RH. Celle d'un
    gestionnaire RH attend aussi la RH ; l'interdiction de l'approuver soi-même
    est contrôlée au moment de la décision.
    """
    if role == Role.AGENT:
        return Statut.EN_ATTENTE_CHEF
    return Statut.EN_ATTENTE_RH


def soumettre_demande(
    db: Session,
    demandeur: Utilisateur,
    type_: TypeConge,
    date_debut: date,
    periode_debut: Periode,
    date_fin: date,
    periode_fin: Periode,
    motif: str | None = None,
    aujourdhui: date | None = None,
) -> DemandeConge:
    """Vérifie les règles de dépôt puis enregistre la demande avec son historique."""
    aujourdhui = aujourdhui or date.today()

    # 1. Durée : période cohérente et au moins une demi-journée ouvrée.
    try:
        nb_demi_journees = compter_demi_journees(
            date_debut, periode_debut, date_fin, periode_fin
        )
    except ValueError as erreur:
        raise RegleMetierError(str(erreur)) from erreur
    if nb_demi_journees == 0:
        raise RegleMetierError("La période demandée ne contient aucun jour ouvré.")

    # 2. Délai. Hypothèse : une permission exceptionnelle ne peut pas commencer dans le passé.
    if type_ == TypeConge.ANNUEL:
        if not preavis_respecte(aujourdhui, date_debut):
            raise RegleMetierError(
                "Un congé annuel doit être demandé au moins 5 jours ouvrés à l'avance."
            )
    elif date_debut < aujourdhui:
        raise RegleMetierError("Une permission exceptionnelle ne peut pas commencer dans le passé.")

    # On construit la demande sans l'ajouter à la session : si une règle échoue,
    # rien n'est écrit.
    nouvelle = DemandeConge(
        demandeur_id=demandeur.id,
        type=type_,
        date_debut=date_debut,
        periode_debut=periode_debut,
        date_fin=date_fin,
        periode_fin=periode_fin,
        nb_demi_journees=nb_demi_journees,
        motif=motif,
        statut=statut_initial(demandeur.role),
    )

    existantes = list(
        db.scalars(select(DemandeConge).where(DemandeConge.demandeur_id == demandeur.id))
    )

    # 3. Pas de chevauchement (les demandes refusées ou annulées ne comptent pas).
    for autre in existantes:
        if autre.statut in STATUTS_COMPTES and _se_chevauchent(nouvelle, autre):
            raise RegleMetierError("Vous avez déjà une demande sur cette période.")

    # 4. Solde suffisant, demandes en attente comprises (lève SoldeInsuffisant).
    verifier_solde_suffisant(existantes, nouvelle, settings.annee_demarrage)

    # 5. Tout est bon : on enregistre la demande et la première ligne d'historique.
    db.add(nouvelle)
    db.flush()  # attribue l'identifiant de la demande
    db.add(
        HistoriqueDemande(
            demande_id=nouvelle.id,
            acteur_id=demandeur.id,
            action=Action.SOUMISE,
            nouveau_statut=nouvelle.statut,
            commentaire=motif,
        )
    )
    db.flush()
    return nouvelle