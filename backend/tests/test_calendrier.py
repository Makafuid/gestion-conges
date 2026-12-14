"""Tests du calcul des jours ouvrés et des demi-journées."""
from datetime import date

import pytest

from app.models import Periode
from app.services.calendrier import (
    ajouter_jours_ouvres,
    compter_demi_journees,
    preavis_respecte,
)

MATIN = Periode.MATIN
APRES_MIDI = Periode.APRES_MIDI

# Semaine de référence : lundi 14, mardi 15, mercredi 16, jeudi 17, vendredi 18,
# samedi 19, dimanche 20, lundi 21 décembre 2026.
LUNDI = date(2026, 12, 14)
MERCREDI = date(2026, 12, 16)
VENDREDI = date(2026, 12, 18)
SAMEDI = date(2026, 12, 19)
DIMANCHE = date(2026, 12, 20)
LUNDI_SUIVANT = date(2026, 12, 21)


def test_semaine_complete_vaut_dix_demi_journees():
    assert compter_demi_journees(LUNDI, MATIN, VENDREDI, APRES_MIDI) == 10


def test_le_week_end_n_est_pas_decompte():
    # Lundi 14 au lundi 21 : 5 jours + 1 jour = 6 jours ouvrés = 12 demi-journées.
    assert compter_demi_journees(LUNDI, MATIN, LUNDI_SUIVANT, APRES_MIDI) == 12


def test_un_week_end_seul_vaut_zero():
    assert compter_demi_journees(SAMEDI, MATIN, DIMANCHE, APRES_MIDI) == 0


def test_journee_unique():
    assert compter_demi_journees(LUNDI, MATIN, LUNDI, APRES_MIDI) == 2


def test_debut_a_l_apres_midi():
    # Mercredi après-midi (1) + jeudi (2) + vendredi (2) = 5.
    assert compter_demi_journees(MERCREDI, APRES_MIDI, VENDREDI, APRES_MIDI) == 5


def test_fin_le_matin():
    # Lundi (2) + mardi (2) + mercredi matin (1) = 5.
    assert compter_demi_journees(LUNDI, MATIN, MERCREDI, MATIN) == 5


def test_une_seule_demi_journee():
    assert compter_demi_journees(LUNDI, MATIN, LUNDI, MATIN) == 1
    assert compter_demi_journees(LUNDI, APRES_MIDI, LUNDI, APRES_MIDI) == 1


def test_fin_avant_debut_est_refusee():
    with pytest.raises(ValueError):
        compter_demi_journees(VENDREDI, MATIN, LUNDI, APRES_MIDI)


def test_apres_midi_vers_matin_le_meme_jour_est_refuse():
    with pytest.raises(ValueError):
        compter_demi_journees(LUNDI, APRES_MIDI, LUNDI, MATIN)


def test_ajouter_jours_ouvres_saute_le_week_end():
    assert ajouter_jours_ouvres(LUNDI, 5) == LUNDI_SUIVANT
    assert ajouter_jours_ouvres(VENDREDI, 1) == LUNDI_SUIVANT
    assert ajouter_jours_ouvres(SAMEDI, 1) == LUNDI_SUIVANT


def test_ajouter_zero_jour_ne_change_rien():
    assert ajouter_jours_ouvres(LUNDI, 0) == LUNDI


def test_preavis_respecte():
    # Demandé le lundi 14 : le congé peut commencer le lundi 21.
    assert preavis_respecte(LUNDI, LUNDI_SUIVANT) is True


def test_preavis_trop_court():
    assert preavis_respecte(LUNDI, VENDREDI) is False