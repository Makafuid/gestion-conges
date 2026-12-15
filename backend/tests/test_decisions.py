"""Tests des décisions : validation chef puis RH, refus, intérim, règle des 50 %,
annulation et interruption.

Repère de calendrier : le 1er juin 2026 est un lundi (date du jour des dépôts).
Sauf mention contraire, les congés vont du lundi 8 au vendredi 12 juin (10 demi-journées).
"""
from datetime import date

import pytest
from sqlalchemy import select

from app.models import Action, HistoriqueDemande, Periode, Role, Service, Statut, TypeConge
from app.services.decisions import annuler, decider, designer_interim, interrompre
from app.services.demandes import soumettre_demande
from app.services.erreurs import AccesRefuse, RegleMetierError
from app.services.soldes import calculer_solde

MATIN, APRES_MIDI = Periode.MATIN, Periode.APRES_MIDI
AUJOURDHUI = date(2026, 6, 1)
DEBUT = date(2026, 6, 8)
FIN = date(2026, 6, 12)


# --- Personnages et raccourcis -----------------------------------------------

@pytest.fixture
def service_rh(db):
    """Second service, où travaillent les gestionnaires RH."""
    s = Service(nom="Ressources humaines")
    db.add(s)
    db.flush()
    return s


@pytest.fixture
def chef(fabrique):
    return fabrique(Role.CHEF_SERVICE)


@pytest.fixture
def agent(fabrique):
    return fabrique(Role.AGENT)


@pytest.fixture
def agents(fabrique):
    """Trois agents : avec le chef, le service compte 4 personnes (2 absentes au plus)."""
    return [fabrique(Role.AGENT) for _ in range(3)]


@pytest.fixture
def rh(fabrique, service_rh):
    return fabrique(Role.GESTIONNAIRE_RH, service_rh)


@pytest.fixture
def rh2(fabrique, service_rh):
    return fabrique(Role.GESTIONNAIRE_RH, service_rh)


def deposer(db, utilisateur, debut=DEBUT, fin=FIN, type_=TypeConge.ANNUEL,
            periode_debut=MATIN, periode_fin=APRES_MIDI):
    """Dépose une demande en fixant la date du jour des tests."""
    return soumettre_demande(
        db, utilisateur, type_, debut, periode_debut, fin, periode_fin, aujourdhui=AUJOURDHUI
    )


def decision(db, acteur, demande, approuver=True, commentaire=None, aujourdhui=AUJOURDHUI):
    return decider(db, acteur, demande, approuver, commentaire, aujourdhui)


def circuit_complet(db, demande, chef, rh):
    """Fait valider la demande d'un agent par le chef, puis par la RH."""
    decision(db, chef, demande)
    decision(db, rh, demande)
    return demande


def historique(db, demande):
    return db.scalars(
        select(HistoriqueDemande)
        .where(HistoriqueDemande.demande_id == demande.id)
        .order_by(HistoriqueDemande.id)
    ).all()


# --- Validation et refus par le chef de service ------------------------------

def test_le_chef_valide_et_la_demande_passe_a_la_rh(db, chef, agent):
    demande = deposer(db, agent)
    decision(db, chef, demande)
    assert demande.statut == Statut.EN_ATTENTE_RH
    lignes = historique(db, demande)
    assert [h.action for h in lignes] == [Action.SOUMISE, Action.VALIDEE_CHEF]
    assert lignes[-1].acteur_id == chef.id


def test_le_chef_refuse_avec_un_motif(db, chef, agent):
    demande = deposer(db, agent)
    decision(db, chef, demande, approuver=False, commentaire="Période de forte activité")
    assert demande.statut == Statut.REFUSEE
    derniere = historique(db, demande)[-1]
    assert derniere.action == Action.REFUSEE_CHEF
    assert derniere.commentaire == "Période de forte activité"


@pytest.mark.parametrize("motif", [None, "", "   "])
def test_un_refus_sans_motif_est_rejete(db, chef, agent, motif):
    demande = deposer(db, agent)
    with pytest.raises(RegleMetierError, match="motivé"):
        decision(db, chef, demande, approuver=False, commentaire=motif)
    assert demande.statut == Statut.EN_ATTENTE_CHEF


def test_un_agent_ne_peut_pas_valider(db, agent, fabrique):
    collegue = fabrique(Role.AGENT)
    demande = deposer(db, agent)
    with pytest.raises(AccesRefuse):
        decision(db, collegue, demande)


def test_un_chef_d_un_autre_service_ne_peut_pas_valider(db, agent, fabrique, service_rh):
    chef_etranger = fabrique(Role.CHEF_SERVICE, service_rh)
    demande = deposer(db, agent)
    with pytest.raises(AccesRefuse):
        decision(db, chef_etranger, demande)


def test_la_rh_ne_peut_pas_court_circuiter_le_chef(db, agent, rh):
    demande = deposer(db, agent)
    with pytest.raises(AccesRefuse):
        decision(db, rh, demande)


# --- Accord final de la RH ---------------------------------------------------

def test_la_rh_approuve_apres_le_chef(db, chef, agent, rh):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    assert demande.statut == Statut.VALIDEE
    actions = [h.action for h in historique(db, demande)]
    assert actions == [Action.SOUMISE, Action.VALIDEE_CHEF, Action.APPROUVEE_RH]


def test_la_rh_refuse_avec_un_motif(db, chef, agent, rh):
    demande = deposer(db, agent)
    decision(db, chef, demande)
    decision(db, rh, demande, approuver=False, commentaire="Effectif insuffisant")
    assert demande.statut == Statut.REFUSEE
    derniere = historique(db, demande)[-1]
    assert derniere.action == Action.REFUSEE_RH
    assert derniere.commentaire == "Effectif insuffisant"


def test_un_refus_de_la_rh_sans_motif_est_rejete(db, chef, agent, rh):
    demande = deposer(db, agent)
    decision(db, chef, demande)
    with pytest.raises(RegleMetierError, match="motivé"):
        decision(db, rh, demande, approuver=False)
    assert demande.statut == Statut.EN_ATTENTE_RH


def test_un_chef_de_service_ne_peut_pas_donner_l_accord_final(db, chef, agent):
    demande = deposer(db, agent)
    decision(db, chef, demande)
    with pytest.raises(AccesRefuse):
        decision(db, chef, demande)


def test_la_demande_d_un_chef_est_approuvee_par_la_rh(db, chef, rh):
    demande = deposer(db, chef)
    assert demande.statut == Statut.EN_ATTENTE_RH
    decision(db, rh, demande)
    assert demande.statut == Statut.VALIDEE


def test_un_gestionnaire_rh_ne_peut_pas_approuver_sa_propre_demande(db, rh):
    demande = deposer(db, rh)
    with pytest.raises(AccesRefuse):
        decision(db, rh, demande)
    assert demande.statut == Statut.EN_ATTENTE_RH


def test_un_autre_gestionnaire_rh_approuve_la_demande_d_un_gestionnaire(db, rh, rh2):
    demande = deposer(db, rh)
    decision(db, rh2, demande)
    assert demande.statut == Statut.VALIDEE


def test_une_demande_deja_traitee_ne_peut_plus_etre_decidee(db, chef, agent, rh):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    with pytest.raises(RegleMetierError, match="plus en attente"):
        decision(db, rh, demande)


# --- Intérim -----------------------------------------------------------------

def test_l_interimaire_valide_pendant_la_periode(db, chef, agent, fabrique):
    interimaire = fabrique(Role.AGENT)
    deposer(db, chef)  # le chef est absent du 8 au 12 juin
    designer_interim(db, chef, interimaire, DEBUT, FIN, aujourdhui=AUJOURDHUI)
    demande = deposer(db, agent, date(2026, 6, 15), date(2026, 6, 19))
    decision(db, interimaire, demande, aujourdhui=date(2026, 6, 9))
    assert demande.statut == Statut.EN_ATTENTE_RH


def test_l_interimaire_ne_valide_plus_apres_la_periode(db, chef, agent, fabrique):
    interimaire = fabrique(Role.AGENT)
    deposer(db, chef)
    designer_interim(db, chef, interimaire, DEBUT, FIN, aujourdhui=AUJOURDHUI)
    demande = deposer(db, agent, date(2026, 6, 15), date(2026, 6, 19))
    with pytest.raises(AccesRefuse):
        decision(db, interimaire, demande, aujourdhui=date(2026, 6, 15))


def test_l_interimaire_ne_peut_pas_valider_sa_propre_demande(db, chef, fabrique):
    interimaire = fabrique(Role.AGENT)
    deposer(db, chef)
    designer_interim(db, chef, interimaire, DEBUT, FIN, aujourdhui=AUJOURDHUI)
    demande = deposer(db, interimaire, date(2026, 6, 15), date(2026, 6, 19))
    with pytest.raises(AccesRefuse):
        decision(db, interimaire, demande, aujourdhui=date(2026, 6, 9))


def test_designer_un_interimaire_pendant_l_absence_du_chef(db, chef, fabrique):
    interimaire = fabrique(Role.AGENT)
    deposer(db, chef)
    interim = designer_interim(db, chef, interimaire, DEBUT, FIN, aujourdhui=AUJOURDHUI)
    assert interim.interimaire_id == interimaire.id
    assert interim.designe_par_id == chef.id
    assert interim.service_id == chef.service_id


def test_pas_d_interim_sans_absence_du_chef(db, chef, fabrique):
    interimaire = fabrique(Role.AGENT)
    with pytest.raises(RegleMetierError, match="absence"):
        designer_interim(db, chef, interimaire, DEBUT, FIN, aujourdhui=AUJOURDHUI)


def test_l_interim_ne_peut_pas_depasser_l_absence_du_chef(db, chef, fabrique):
    interimaire = fabrique(Role.AGENT)
    deposer(db, chef)  # 8 au 12 juin
    with pytest.raises(RegleMetierError, match="absence"):
        designer_interim(db, chef, interimaire, DEBUT, date(2026, 6, 15), aujourdhui=AUJOURDHUI)


def test_un_seul_interim_a_la_fois_par_service(db, chef, fabrique):
    premier, second = fabrique(Role.AGENT), fabrique(Role.AGENT)
    deposer(db, chef)
    designer_interim(db, chef, premier, DEBUT, date(2026, 6, 9), aujourdhui=AUJOURDHUI)
    with pytest.raises(RegleMetierError, match="déjà désigné"):
        designer_interim(
            db, chef, second, date(2026, 6, 9), date(2026, 6, 10), aujourdhui=AUJOURDHUI
        )


def test_l_interimaire_doit_etre_du_meme_service(db, chef, fabrique, service_rh):
    etranger = fabrique(Role.AGENT, service_rh)
    deposer(db, chef)
    with pytest.raises(RegleMetierError, match="même service"):
        designer_interim(db, chef, etranger, DEBUT, FIN, aujourdhui=AUJOURDHUI)


def test_seul_un_chef_peut_designer_un_interimaire(db, agent, fabrique):
    collegue = fabrique(Role.AGENT)
    with pytest.raises(AccesRefuse):
        designer_interim(db, agent, collegue, DEBUT, FIN, aujourdhui=AUJOURDHUI)


def test_l_interimaire_doit_etre_un_agent(db, chef, fabrique):
    autre_chef = fabrique(Role.CHEF_SERVICE)
    with pytest.raises(RegleMetierError, match="doit être un agent"):
        designer_interim(db, chef, autre_chef, DEBUT, FIN, aujourdhui=AUJOURDHUI)


def test_le_chef_ne_peut_pas_se_designer_lui_meme(db, chef):
    with pytest.raises(RegleMetierError, match="se désigner"):
        designer_interim(db, chef, chef, DEBUT, FIN, aujourdhui=AUJOURDHUI)


def test_dates_d_interim_incoherentes(db, chef, fabrique):
    interimaire = fabrique(Role.AGENT)
    with pytest.raises(RegleMetierError, match="précède"):
        designer_interim(db, chef, interimaire, FIN, DEBUT, aujourdhui=AUJOURDHUI)


# --- Règle des 50 % ----------------------------------------------------------

def test_la_moitie_du_service_peut_etre_absente(db, chef, rh, agents):
    # Service de 4 personnes : 2 absents le même jour, c'est exactement la moitié.
    demandes = [circuit_complet(db, deposer(db, a), chef, rh) for a in agents[:2]]
    assert all(d.statut == Statut.VALIDEE for d in demandes)


def test_plus_de_la_moitie_est_refuse_des_la_validation_du_chef(db, chef, rh, agents):
    for a in agents[:2]:
        circuit_complet(db, deposer(db, a), chef, rh)
    troisieme = deposer(db, agents[2])
    with pytest.raises(RegleMetierError, match="moitié"):
        decision(db, chef, troisieme)
    assert troisieme.statut == Statut.EN_ATTENTE_CHEF


def test_validations_simultanees_la_regle_tient_a_l_approbation_rh(db, chef, rh, agents):
    demandes = [deposer(db, a) for a in agents]
    # Aucune demande n'est encore acceptée : le chef peut toutes les transmettre.
    for d in demandes:
        decision(db, chef, d)
    decision(db, rh, demandes[0])
    decision(db, rh, demandes[1])
    # La troisième dépasserait la moitié : le contrôle refait par la RH la bloque.
    with pytest.raises(RegleMetierError, match="moitié"):
        decision(db, rh, demandes[2])
    assert demandes[2].statut == Statut.EN_ATTENTE_RH


def test_des_periodes_differentes_ne_s_additionnent_pas(db, chef, rh, agents):
    for a in agents[:2]:
        circuit_complet(db, deposer(db, a), chef, rh)
    semaine_suivante = deposer(db, agents[2], date(2026, 6, 15), date(2026, 6, 19))
    circuit_complet(db, semaine_suivante, chef, rh)
    assert semaine_suivante.statut == Statut.VALIDEE


def test_une_demi_journee_compte_comme_une_absence_du_jour(db, chef, agent, rh):
    # Service de deux personnes : une seule peut être absente un jour donné.
    absence_du_chef = deposer(db, chef, DEBUT, DEBUT, periode_fin=MATIN)  # lundi matin
    decision(db, rh, absence_du_chef)
    assert absence_du_chef.statut == Statut.VALIDEE
    demande = deposer(db, agent, DEBUT, DEBUT, periode_debut=APRES_MIDI)  # lundi après-midi
    with pytest.raises(RegleMetierError, match="moitié"):
        decision(db, chef, demande)


def test_un_service_d_une_seule_personne_est_exempte(db, chef, rh):
    demande = deposer(db, chef)
    decision(db, rh, demande)
    assert demande.statut == Statut.VALIDEE


def test_un_conge_interrompu_libere_les_jours_apres_le_retour(db, chef, agent, rh):
    conge_du_chef = deposer(db, chef)  # 8 au 12 juin
    decision(db, rh, conge_du_chef)
    demande = deposer(db, agent, date(2026, 6, 10), date(2026, 6, 11))
    jour_j = date(2026, 6, 9)
    with pytest.raises(RegleMetierError, match="moitié"):
        decision(db, chef, demande, aujourdhui=jour_j)
    # Le chef reprend le 10 juin : les jours du 10 au 12 redeviennent libres.
    interrompre(db, rh, conge_du_chef, date(2026, 6, 10), aujourdhui=jour_j)
    decision(db, chef, demande, aujourdhui=jour_j)
    assert demande.statut == Statut.EN_ATTENTE_RH


# --- Annulation --------------------------------------------------------------

def test_annuler_une_demande_en_attente_restitue_les_jours(db, agent):
    demande = deposer(db, agent)
    assert calculer_solde([demande], 2026, 2026, AUJOURDHUI).dotation_restante == 40
    annuler(db, agent, demande, aujourdhui=AUJOURDHUI)
    assert demande.statut == Statut.ANNULEE
    assert calculer_solde([demande], 2026, 2026, AUJOURDHUI).dotation_restante == 50
    assert historique(db, demande)[-1].action == Action.ANNULEE


def test_annuler_un_conge_valide_pas_encore_commence(db, chef, agent, rh):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    annuler(db, agent, demande, aujourdhui=AUJOURDHUI)
    assert demande.statut == Statut.ANNULEE


@pytest.mark.parametrize("jour", [DEBUT, date(2026, 6, 9)])
def test_annulation_impossible_une_fois_le_conge_commence(db, chef, agent, rh, jour):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    with pytest.raises(RegleMetierError, match="déjà commencé"):
        annuler(db, agent, demande, aujourdhui=jour)
    assert demande.statut == Statut.VALIDEE


def test_seul_le_demandeur_peut_annuler(db, chef, agent):
    demande = deposer(db, agent)
    with pytest.raises(AccesRefuse):
        annuler(db, chef, demande, aujourdhui=AUJOURDHUI)


def test_une_demande_refusee_ne_peut_pas_etre_annulee(db, chef, agent):
    demande = deposer(db, agent)
    decision(db, chef, demande, approuver=False, commentaire="Refus de test")
    with pytest.raises(RegleMetierError, match="plus être annulée"):
        annuler(db, agent, demande, aujourdhui=AUJOURDHUI)


# --- Interruption par la RH --------------------------------------------------

def test_interruption_ne_decompte_que_les_jours_pris(db, chef, agent, rh):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    jour_j = date(2026, 6, 10)
    interrompre(db, rh, demande, date(2026, 6, 11), "Retour anticipé", aujourdhui=jour_j)
    assert demande.statut == Statut.INTERROMPUE
    assert demande.date_retour_anticipe == date(2026, 6, 11)
    assert demande.demi_journees_prises == 6  # lundi, mardi et mercredi
    assert calculer_solde([demande], 2026, 2026, jour_j).dotation_restante == 44
    derniere = historique(db, demande)[-1]
    assert derniere.action == Action.INTERROMPUE
    assert derniere.commentaire == "Retour anticipé"


def test_seule_la_rh_peut_interrompre(db, chef, agent, rh):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    with pytest.raises(AccesRefuse):
        interrompre(db, chef, demande, date(2026, 6, 11), aujourdhui=date(2026, 6, 10))


def test_pas_d_interruption_avant_le_debut_du_conge(db, chef, agent, rh):
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    with pytest.raises(RegleMetierError, match="pas encore commencé"):
        interrompre(db, rh, demande, date(2026, 6, 11), aujourdhui=AUJOURDHUI)


@pytest.mark.parametrize("retour", [date(2026, 6, 8), date(2026, 6, 9), date(2026, 6, 15)])
def test_date_de_retour_invalide(db, chef, agent, rh, retour):
    # Le 10 juin : retour au début du congé, dans le passé, ou après la fin prévue.
    demande = circuit_complet(db, deposer(db, agent), chef, rh)
    with pytest.raises(RegleMetierError):
        interrompre(db, rh, demande, retour, aujourdhui=date(2026, 6, 10))
    assert demande.statut == Statut.VALIDEE


def test_seul_un_conge_valide_peut_etre_interrompu(db, agent, rh):
    demande = deposer(db, agent)  # encore en attente du chef
    with pytest.raises(RegleMetierError, match="validé"):
        interrompre(db, rh, demande, date(2026, 6, 11), aujourdhui=date(2026, 6, 10))


def test_la_rh_ne_peut_pas_interrompre_son_propre_conge(db, rh, rh2):
    demande = deposer(db, rh)
    decision(db, rh2, demande)
    with pytest.raises(AccesRefuse):
        interrompre(db, rh, demande, date(2026, 6, 11), aujourdhui=date(2026, 6, 10))