"""Routes des demandes de congé : dépôt, consultation, annulation, décision, interruption."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependances import date_du_jour, demande_ou_404, utilisateur_courant
from app.models import DemandeConge, Periode, Utilisateur
from app.schemas.demandes import (
    DecisionEntree,
    DemandeEntree,
    DemandeSortie,
    DureeSortie,
    InterruptionEntree,
)
from app.services.calendrier import compter_demi_journees
from app.services.consultation import peut_consulter
from app.services.decisions import annuler, decider, interrompre
from app.services.demandes import soumettre_demande
from app.services.erreurs import AccesRefuse, RegleMetierError

router = APIRouter(prefix="/demandes", tags=["Demandes de congé"])


@router.post("", response_model=DemandeSortie, status_code=201)
def creer_demande(
    donnees: DemandeEntree,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Dépose une demande. Toutes les règles de dépôt sont contrôlées ici, côté backend."""
    demande = soumettre_demande(
        db,
        utilisateur,
        donnees.type,
        donnees.date_debut,
        donnees.periode_debut,
        donnees.date_fin,
        donnees.periode_fin,
        donnees.motif,
        aujourdhui,
    )
    db.commit()  # une seule validation de transaction, une fois toutes les règles passées
    return demande


# Les routes fixes (/mes, /duree) doivent précéder /{demande_id}, sinon "mes" serait lu comme un id.
@router.get("/mes", response_model=list[DemandeSortie])
def mes_demandes(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
):
    """Demandes de l'utilisateur connecté, les plus récentes d'abord."""
    return db.scalars(
        select(DemandeConge)
        .where(DemandeConge.demandeur_id == utilisateur.id)
        .order_by(DemandeConge.date_debut.desc(), DemandeConge.id.desc())
    ).all()


@router.get("/duree", response_model=DureeSortie)
def calculer_duree(
    date_debut: date,
    date_fin: date,
    periode_debut: Periode = Periode.MATIN,
    periode_fin: Periode = Periode.APRES_MIDI,
    _utilisateur: Utilisateur = Depends(utilisateur_courant),
):
    """Durée ouvrée d'une période, pour l'aperçu du formulaire (calcul fait par le backend)."""
    try:
        nb = compter_demi_journees(date_debut, periode_debut, date_fin, periode_fin)
    except ValueError as erreur:
        raise RegleMetierError(str(erreur)) from erreur
    return DureeSortie(nb_demi_journees=nb)


@router.get("/{demande_id}", response_model=DemandeSortie)
def detail_demande(
    demande: DemandeConge = Depends(demande_ou_404),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Détail d'une demande avec son historique complet (qui, quand, quoi, pourquoi)."""
    if not peut_consulter(db, utilisateur, demande, aujourdhui):
        raise AccesRefuse("Vous n'avez pas accès à cette demande.")
    return demande


@router.post("/{demande_id}/annuler", response_model=DemandeSortie)
def annuler_demande(
    demande: DemandeConge = Depends(demande_ou_404),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    annuler(db, utilisateur, demande, aujourdhui)
    db.commit()
    return demande


@router.post("/{demande_id}/decision", response_model=DemandeSortie)
def decision_demande(
    donnees: DecisionEntree,
    demande: DemandeConge = Depends(demande_ou_404),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Valide ou refuse la demande à son étape actuelle (chef de service, puis RH)."""
    decider(db, utilisateur, demande, donnees.approuver, donnees.commentaire, aujourdhui)
    db.commit()
    return demande


@router.post("/{demande_id}/interruption", response_model=DemandeSortie)
def interrompre_demande(
    donnees: InterruptionEntree,
    demande: DemandeConge = Depends(demande_ou_404),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
    aujourdhui: date = Depends(date_du_jour),
):
    """Interrompt un congé en cours (retour anticipé de l'agent), réservé à la RH."""
    interrompre(db, utilisateur, demande, donnees.date_retour, donnees.commentaire, aujourdhui)
    db.commit()
    return demande