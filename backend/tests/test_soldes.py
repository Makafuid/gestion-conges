"""Tests du calcul des soldes de congés.

Repères de calendrier (vérifiés) :
- 2026 : les 1er juin, 6 juillet et 3 août sont des lundis.
- 2027 : les 4 janvier, 1er février, 29 mars et 7 juin sont des lundis
  (le 31 mars 2027 est donc un mercredi).
"""
from datetime import date

import pytest

from app.models import DemandeConge, Periode, Statut, TypeConge
from app.services.erreurs import SoldeInsuffisant
from app.services.soldes import calculer_solde, verifier_solde_suffisant

DEMARRAGE = 2026


def conge(
    debut,
    fin,
    *,
    type_=TypeConge.ANNUEL,
    statut=Statut.VALIDEE,
    periode_debut=Periode.MATIN,
    periode_fin=Periode.APRES_MIDI,
    retour=None,
):
    """Fabrique une demande en mémoire (sans base de données).

    nb_demi_journees est ignoré par les calculs de solde, qui recomptent
    toujours à partir des dates : on le laisse à 0.
    """
    return DemandeConge(
        demandeur_id=1,
        type=type_,
        date_debut=debut,
        periode_debut=periode_debut,
        date_fin=fin,
        periode_fin=periode_fin,
        nb_demi_journees=0,
        statut=statut,
        date_retour_anticipe=retour,
    )


def solde(demandes, annee, aujourdhui):
    return calculer_solde(demandes, annee, DEMARRAGE, aujourdhui)


def test_sans_historique_le_solde_est_complet():
    s = solde([], 2026, date(2026, 6, 1))
    assert s.report == 0
    assert s.dotation_restante == 50
    assert s.disponible == 50
    assert s.permission_restante == 20


def test_conge_valide_est_decompte():
    s = solde([conge(date(2026, 6, 1), date(2026, 6, 5))], 2026, date(2026, 5, 1))
    assert s.dotation_consommee == 10
    assert s.dotation_restante == 40


@pytest.mark.parametrize("statut", [Statut.EN_ATTENTE_CHEF, Statut.EN_ATTENTE_RH])
def test_demande_en_attente_reserve_des_jours(statut):
    s = solde([conge(date(2026, 6, 1), date(2026, 6, 5), statut=statut)], 2026, date(2026, 5, 1))
    assert s.en_attente == 10
    assert s.dotation_restante == 40


@pytest.mark.parametrize("statut", [Statut.REFUSEE, Statut.ANNULEE])
def test_demande_refusee_ou_annulee_ne_decompte_rien(statut):
    s = solde([conge(date(2026, 6, 1), date(2026, 6, 5), statut=statut)], 2026, date(2026, 5, 1))
    assert s.en_attente == 0
    assert s.dotation_restante == 50


def test_report_plafonne_a_dix_jours():
    # Aucun jour pris en 2026 : 25 jours non pris, mais le report est limité à 10 jours.
    s = solde([], 2027, date(2027, 1, 15))
    assert s.report == 20
    assert s.report_restant == 20
    assert s.disponible == 70


def test_report_egal_aux_jours_non_pris_sous_le_plafond():
    # 4 semaines prises en 2026 (20 jours) : il reste 5 jours, reportés tels quels.
    quatre_semaines = conge(date(2026, 6, 1), date(2026, 6, 26))
    s = solde([quatre_semaines], 2027, date(2027, 1, 15))
    assert s.report == 10


def test_report_consomme_en_premier_avant_le_31_mars():
    conge_fevrier = conge(date(2027, 2, 1), date(2027, 2, 5))
    s = solde([conge_fevrier], 2027, date(2027, 1, 15))
    assert s.report_consomme == 10
    assert s.dotation_consommee == 0
    assert s.report_restant == 10
    assert s.dotation_restante == 50


def test_report_perdu_apres_le_31_mars():
    conge_juin = conge(date(2027, 6, 7), date(2027, 6, 11))
    s = solde([conge_juin], 2027, date(2027, 5, 1))
    assert s.report == 20          # le report existait au 1er janvier...
    assert s.report_consomme == 0  # ...mais ce congé de juin ne peut pas l'utiliser
    assert s.dotation_consommee == 10
    assert s.report_restant == 0   # et il est perdu depuis le 31 mars
    assert s.dotation_restante == 40


def test_conge_a_cheval_sur_le_31_mars():
    # Lundi 29 mars au vendredi 2 avril 2027 : 3 jours jusqu'au 31 mars, puis 2 jours.
    s = solde([conge(date(2027, 3, 29), date(2027, 4, 2))], 2027, date(2027, 1, 15))
    assert s.report_consomme == 6
    assert s.dotation_consommee == 4


def test_conge_a_cheval_sur_deux_annees():
    # Lundi 28 décembre 2026 au vendredi 8 janvier 2027 : 4 jours en 2026, 6 jours en 2027.
    c = conge(date(2026, 12, 28), date(2027, 1, 8))
    s_2026 = solde([c], 2026, date(2026, 12, 1))
    s_2027 = solde([c], 2027, date(2027, 1, 1))
    assert s_2026.dotation_consommee == 8
    assert s_2027.report == 20  # 50 - 8 = 42 non pris, plafonné à 20
    assert s_2027.report_consomme == 12
    assert s_2027.dotation_consommee == 0


def test_permission_exceptionnelle_hors_solde_annuel():
    permission = conge(date(2026, 6, 1), date(2026, 6, 3), type_=TypeConge.EXCEPTIONNEL)
    s = solde([permission], 2026, date(2026, 5, 1))
    assert s.permission_consommee == 6
    assert s.permission_restante == 14
    assert s.dotation_restante == 50  # le solde annuel n'est pas touché


def test_conge_interrompu_ne_decompte_que_les_jours_pris():
    # Prévu du 1er au 12 juin (10 jours). L'agent revient le jeudi 4 juin au matin :
    # il a pris lundi, mardi et mercredi, soit 3 jours (6 demi-journées).
    c = conge(date(2026, 6, 1), date(2026, 6, 12), statut=Statut.INTERROMPUE, retour=date(2026, 6, 4))
    s = solde([c], 2026, date(2026, 6, 10))
    assert s.dotation_consommee == 6


def _existantes_pour_48():
    """24 jours déjà pris ou réservés : 40 demi-journées validées + 8 en attente."""
    return [
        conge(date(2026, 6, 1), date(2026, 6, 26)),
        conge(date(2026, 7, 6), date(2026, 7, 9), statut=Statut.EN_ATTENTE_RH),
    ]


def test_demande_qui_depasse_le_solde_est_refusee():
    # 48 + 6 = 54 > 50 : les demandes en attente comptent dans le solde.
    nouvelle = conge(date(2026, 8, 3), date(2026, 8, 5), statut=Statut.EN_ATTENTE_CHEF)
    with pytest.raises(SoldeInsuffisant):
        verifier_solde_suffisant(_existantes_pour_48(), nouvelle, DEMARRAGE)


def test_demande_qui_atteint_exactement_le_solde_est_acceptee():
    # 48 + 2 = 50 : la limite est incluse.
    nouvelle = conge(date(2026, 8, 3), date(2026, 8, 3), statut=Statut.EN_ATTENTE_CHEF)
    verifier_solde_suffisant(_existantes_pour_48(), nouvelle, DEMARRAGE)  # ne lève rien


def test_plafond_de_la_permission_exceptionnelle():
    # 10 jours de permission déjà pris : un jour de plus dépasse le plafond annuel.
    existantes = [conge(date(2026, 6, 1), date(2026, 6, 12), type_=TypeConge.EXCEPTIONNEL)]
    un_jour_de_plus = conge(
        date(2026, 7, 6), date(2026, 7, 6),
        type_=TypeConge.EXCEPTIONNEL, statut=Statut.EN_ATTENTE_CHEF,
    )
    with pytest.raises(SoldeInsuffisant):
        verifier_solde_suffisant(existantes, un_jour_de_plus, DEMARRAGE)


def test_une_demande_2026_peut_invalider_un_conge_2027_deja_accepte():
    # En 2027, l'agent a déjà 35 jours acceptés : 30 jours avant le 31 mars et 5 jours
    # en juin. Avec un report de 10 jours (20 demi-journées), cela fait exactement
    # 50 demi-journées sur la dotation : c'est valide.
    deja_en_2027 = [
        conge(date(2027, 1, 4), date(2027, 2, 12)),   # 60 demi-journées avant le 31 mars
        conge(date(2027, 6, 7), date(2027, 6, 11)),   # 10 demi-journées en juin
    ]
    # Quatre semaines en 2026 : il ne reste que 10 demi-journées à reporter
    # au lieu de 20, donc la dotation 2027 serait dépassée de 10.
    nouvelle_2026 = conge(date(2026, 6, 1), date(2026, 6, 26), statut=Statut.EN_ATTENTE_CHEF)
    with pytest.raises(SoldeInsuffisant):
        verifier_solde_suffisant(deja_en_2027, nouvelle_2026, DEMARRAGE)