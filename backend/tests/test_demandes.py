"""Tests du dépôt d'une demande de congé (règles vérifiées à la soumission).

Repère : le 1er juin 2026 est un lundi. Avec un préavis de 5 jours ouvrés,
le premier congé annuel possible commence donc le lundi 8 juin.
"""
from datetime import date

import pytest
from sqlalchemy import select

from app.models import Action, HistoriqueDemande, Periode, Role, Statut, TypeConge
from app.services.demandes import soumettre_demande
from app.services.erreurs import RegleMetierError, SoldeInsuffisant

MATIN, APRES_MIDI = Periode.MATIN, Periode.APRES_MIDI
AUJOURDHUI = date(2026, 6, 1)


def deposer(db, agent, debut, fin, *, type_=TypeConge.ANNUEL,
            periode_debut=MATIN, periode_fin=APRES_MIDI):
    """Raccourci : dépose une demande en fixant la date du jour des tests."""
    return soumettre_demande(
        db, agent, type_, debut, periode_debut, fin, periode_fin, aujourdhui=AUJOURDHUI
    )


# --- Routage selon le rôle du demandeur -------------------------------------

def test_demande_d_un_agent_part_chez_le_chef_de_service(db, fabrique):
    agent = fabrique(Role.AGENT)
    demande = deposer(db, agent, date(2026, 6, 8), date(2026, 6, 12))
    assert demande.statut == Statut.EN_ATTENTE_CHEF
    assert demande.nb_demi_journees == 10


def test_historique_cree_a_la_soumission(db, fabrique):
    agent = fabrique(Role.AGENT)
    deposer(db, agent, date(2026, 6, 8), date(2026, 6, 12))
    lignes = db.scalars(select(HistoriqueDemande)).all()
    assert len(lignes) == 1
    assert lignes[0].action == Action.SOUMISE
    assert lignes[0].acteur_id == agent.id
    assert lignes[0].nouveau_statut == Statut.EN_ATTENTE_CHEF


def test_demande_d_un_chef_de_service_va_directement_a_la_rh(db, fabrique):
    chef = fabrique(Role.CHEF_SERVICE)
    demande = deposer(db, chef, date(2026, 6, 8), date(2026, 6, 12))
    assert demande.statut == Statut.EN_ATTENTE_RH


def test_demande_d_un_gestionnaire_rh_attend_la_rh(db, fabrique):
    rh = fabrique(Role.GESTIONNAIRE_RH)
    demande = deposer(db, rh, date(2026, 6, 8), date(2026, 6, 12))
    assert demande.statut == Statut.EN_ATTENTE_RH


# --- Délais ------------------------------------------------------------------

def test_preavis_trop_court_pour_un_conge_annuel(db, fabrique):
    agent = fabrique()
    # Vendredi 5 juin : seulement 4 jours ouvrés après le lundi 1er juin.
    with pytest.raises(RegleMetierError, match="5 jours ouvrés"):
        deposer(db, agent, date(2026, 6, 5), date(2026, 6, 5))


def test_permission_exceptionnelle_possible_le_jour_meme(db, fabrique):
    agent = fabrique()
    demande = deposer(db, agent, AUJOURDHUI, AUJOURDHUI, type_=TypeConge.EXCEPTIONNEL)
    assert demande.nb_demi_journees == 2


def test_permission_exceptionnelle_refusee_dans_le_passe(db, fabrique):
    agent = fabrique()
    with pytest.raises(RegleMetierError, match="passé"):
        deposer(db, agent, date(2026, 5, 29), date(2026, 5, 29), type_=TypeConge.EXCEPTIONNEL)


# --- Chevauchements ----------------------------------------------------------

def test_chevauchement_refuse(db, fabrique):
    agent = fabrique()
    deposer(db, agent, date(2026, 6, 8), date(2026, 6, 12))
    with pytest.raises(RegleMetierError, match="déjà une demande"):
        deposer(db, agent, date(2026, 6, 10), date(2026, 6, 15))


def test_demi_journees_voisines_ne_se_chevauchent_pas(db, fabrique):
    agent = fabrique()
    # Du lundi 8 au mardi 9 matin inclus...
    deposer(db, agent, date(2026, 6, 8), date(2026, 6, 9), periode_fin=MATIN)
    # ...puis du mardi 9 après-midi au mercredi 10 : aucune demi-journée en commun.
    deposer(db, agent, date(2026, 6, 9), date(2026, 6, 10), periode_debut=APRES_MIDI)


def test_une_demi_journee_en_commun_est_un_chevauchement(db, fabrique):
    agent = fabrique()
    deposer(db, agent, date(2026, 6, 8), date(2026, 6, 9), periode_fin=MATIN)
    with pytest.raises(RegleMetierError):
        deposer(db, agent, date(2026, 6, 9), date(2026, 6, 10))  # mardi matin en commun


@pytest.mark.parametrize("statut", [Statut.REFUSEE, Statut.ANNULEE])
def test_demande_refusee_ou_annulee_ne_bloque_pas_la_periode(db, fabrique, statut):
    agent = fabrique()
    ancienne = deposer(db, agent, date(2026, 6, 8), date(2026, 6, 12))
    ancienne.statut = statut
    deposer(db, agent, date(2026, 6, 8), date(2026, 6, 12))  # ne doit rien lever


def test_deux_agents_peuvent_demander_la_meme_periode(db, fabrique):
    # Le chevauchement n'est interdit que pour un même agent. Les absences
    # simultanées sont limitées par la règle des 50 %, vérifiée à la validation.
    deposer(db, fabrique(), date(2026, 6, 8), date(2026, 6, 12))
    deposer(db, fabrique(), date(2026, 6, 8), date(2026, 6, 12))


def test_conge_interrompu_libere_la_periode_apres_le_retour(db, fabrique):
    agent = fabrique()
    ancienne = deposer(db, agent, date(2026, 6, 8), date(2026, 6, 19))
    ancienne.statut = Statut.INTERROMPUE
    ancienne.date_retour_anticipe = date(2026, 6, 11)  # reprise le jeudi 11 au matin
    deposer(db, agent, date(2026, 6, 11), date(2026, 6, 12))  # libre : accepté
    with pytest.raises(RegleMetierError):
        deposer(db, agent, date(2026, 6, 10), date(2026, 6, 10))  # encore pris


# --- Soldes et périodes invalides --------------------------------------------

def test_solde_insuffisant(db, fabrique):
    agent = fabrique()
    # 6 semaines = 30 jours ouvrés, pour un solde de 25 jours.
    with pytest.raises(SoldeInsuffisant):
        deposer(db, agent, date(2026, 6, 8), date(2026, 7, 17))


def test_plafond_de_la_permission_exceptionnelle(db, fabrique):
    agent = fabrique()
    # Du lundi 8 au lundi 22 juin : 11 jours ouvrés pour un plafond de 10.
    with pytest.raises(SoldeInsuffisant):
        deposer(db, agent, date(2026, 6, 8), date(2026, 6, 22), type_=TypeConge.EXCEPTIONNEL)


def test_date_de_fin_avant_la_date_de_debut(db, fabrique):
    with pytest.raises(RegleMetierError):
        deposer(db, fabrique(), date(2026, 6, 12), date(2026, 6, 8))


def test_periode_sans_jour_ouvre(db, fabrique):
    # Samedi 13 et dimanche 14 juin.
    with pytest.raises(RegleMetierError, match="aucun jour ouvré"):
        deposer(db, fabrique(), date(2026, 6, 13), date(2026, 6, 14))