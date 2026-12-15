"""Consultation : visibilité des demandes, files de validation, planning, congés en cours.

Ces fonctions ne modifient rien. Elles décident qui voit quoi :
- une demande est visible par son auteur, par la RH, par le chef du service du demandeur
  et par l'intérimaire de ce service pendant son intérim ;
- la file « à traiter » du chef (ou de l'intérimaire) contient les demandes de son service
  en attente de validation, et celle de la RH les demandes déjà validées par le chef ;
  personne ne voit sa propre demande dans sa file.
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DemandeConge, Interim, Role, Statut, Utilisateur
from app.services.erreurs import AccesRefuse, RegleMetierError
from app.services.soldes import STATUTS_COMPTES

PERIODE_MAX_PLANNING = 400  # jours


def est_interimaire_actif(db: Session, acteur: Utilisateur, aujourdhui: date) -> bool:
    """True si l'acteur est l'intérimaire de son service à la date donnée."""
    trouve = db.scalar(
        select(Interim.id).where(
            Interim.service_id == acteur.service_id,
            Interim.interimaire_id == acteur.id,
            Interim.date_debut <= aujourdhui,
            Interim.date_fin >= aujourdhui,
        )
    )
    return trouve is not None


def peut_consulter(
    db: Session, acteur: Utilisateur, demande: DemandeConge, aujourdhui: date
) -> bool:
    if acteur.id == demande.demandeur_id or acteur.role == Role.GESTIONNAIRE_RH:
        return True
    if acteur.service_id != demande.demandeur.service_id:
        return False
    return acteur.role == Role.CHEF_SERVICE or est_interimaire_actif(db, acteur, aujourdhui)


def demandes_a_traiter(
    db: Session, acteur: Utilisateur, aujourdhui: date
) -> list[DemandeConge]:
    """Demandes que l'acteur peut décider maintenant (liste vide pour un simple agent)."""
    base = (
        select(DemandeConge)
        .join(Utilisateur, DemandeConge.demandeur_id == Utilisateur.id)
        .where(DemandeConge.demandeur_id != acteur.id)
    )
    if acteur.role == Role.GESTIONNAIRE_RH:
        requete = base.where(DemandeConge.statut == Statut.EN_ATTENTE_RH)
    elif acteur.role == Role.CHEF_SERVICE or est_interimaire_actif(db, acteur, aujourdhui):
        requete = base.where(
            DemandeConge.statut == Statut.EN_ATTENTE_CHEF,
            Utilisateur.service_id == acteur.service_id,
        )
    else:
        return []
    return list(db.scalars(requete.order_by(DemandeConge.date_debut, DemandeConge.id)))


def planning(
    db: Session,
    acteur: Utilisateur,
    debut: date,
    fin: date,
    service_id: int | None,
    aujourdhui: date,
) -> list[DemandeConge]:
    """Absences (demandées ou acceptées) qui touchent la période [debut, fin].

    Chef de service et intérimaire : leur service. RH : tous les services, ou celui
    demandé. Un simple agent n'y a pas accès.
    """
    if fin < debut:
        raise RegleMetierError("La date de fin précède la date de début.")
    if (fin - debut).days > PERIODE_MAX_PLANNING:
        raise RegleMetierError(
            f"La période demandée est trop longue ({PERIODE_MAX_PLANNING} jours maximum)."
        )

    if acteur.role == Role.GESTIONNAIRE_RH:
        cible = service_id
    elif acteur.role == Role.CHEF_SERVICE or est_interimaire_actif(db, acteur, aujourdhui):
        if service_id is not None and service_id != acteur.service_id:
            raise AccesRefuse("Vous ne pouvez consulter que le planning de votre service.")
        cible = acteur.service_id
    else:
        raise AccesRefuse(
            "Le planning est réservé aux chefs de service, à leur intérimaire et à la RH."
        )

    requete = (
        select(DemandeConge)
        .join(Utilisateur, DemandeConge.demandeur_id == Utilisateur.id)
        .where(
            DemandeConge.statut.in_(STATUTS_COMPTES),
            DemandeConge.date_debut <= fin,
            DemandeConge.date_fin >= debut,
        )
    )
    if cible is not None:
        requete = requete.where(Utilisateur.service_id == cible)
    return list(db.scalars(requete.order_by(DemandeConge.date_debut, DemandeConge.id)))


def conges_en_cours(
    db: Session, acteur: Utilisateur, aujourdhui: date
) -> list[DemandeConge]:
    """Congés validés dont la période inclut aujourd'hui (candidats à une interruption)."""
    if acteur.role != Role.GESTIONNAIRE_RH:
        raise AccesRefuse("Seul un gestionnaire RH peut consulter les congés en cours.")
    return list(
        db.scalars(
            select(DemandeConge)
            .where(
                DemandeConge.statut == Statut.VALIDEE,
                DemandeConge.date_debut <= aujourdhui,
                DemandeConge.date_fin >= aujourdhui,
            )
            .order_by(DemandeConge.date_fin, DemandeConge.id)
        )
    )