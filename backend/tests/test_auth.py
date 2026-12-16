"""Tests de la sécurité : hachage, jetons JWT, connexion et accès protégé."""
#from datetime import datetime, timedelta, timezone
from datetime import date, datetime, timedelta, timezone

import jwt
import pytest

from app.config import settings
#from app.models import Role
from app.models import Interim, Role
from app.security import hacher_mot_de_passe, verifier_mot_de_passe

MOT_DE_PASSE = "Secret-de-test-1"
EMAIL = "agent@test.tg"


@pytest.fixture
def utilisateur(db, fabrique):
    """Un agent dont le mot de passe est réellement haché."""
    u = fabrique(Role.AGENT)
    u.email = EMAIL
    u.mot_de_passe_hash = hacher_mot_de_passe(MOT_DE_PASSE)
    db.flush()
    return u


def jeton_pour(utilisateur_id, cle=settings.secret_key, duree=timedelta(minutes=5)):
    """Fabrique un jeton à la main pour tester les cas limites."""
    maintenant = datetime.now(timezone.utc)
    charge = {"sub": str(utilisateur_id), "iat": maintenant, "exp": maintenant + duree}
    return jwt.encode(charge, cle, algorithm=settings.algorithm)


def entete(jeton):
    return {"Authorization": f"Bearer {jeton}"}


def se_connecter(client, email=EMAIL, mot_de_passe=MOT_DE_PASSE):
    return client.post("/auth/connexion", json={"email": email, "mot_de_passe": mot_de_passe})


# --- Mots de passe -----------------------------------------------------------

def test_le_mot_de_passe_est_hache_et_verifiable():
    hash_stocke = hacher_mot_de_passe(MOT_DE_PASSE)
    assert MOT_DE_PASSE not in hash_stocke
    assert verifier_mot_de_passe(MOT_DE_PASSE, hash_stocke) is True
    assert verifier_mot_de_passe("autre-mot-de-passe", hash_stocke) is False


def test_un_hash_invalide_est_refuse_sans_erreur():
    assert verifier_mot_de_passe(MOT_DE_PASSE, "ceci-n-est-pas-un-hash") is False


# --- Connexion ---------------------------------------------------------------

def test_connexion_reussie(client, utilisateur):
    reponse = se_connecter(client)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["token_type"] == "bearer"
    assert corps["access_token"]
    assert corps["utilisateur"]["email"] == EMAIL
    assert corps["utilisateur"]["role"] == "agent"
    assert corps["utilisateur"]["service"]["nom"] == "Etat civil"
    assert "mot_de_passe_hash" not in corps["utilisateur"]


def test_l_email_est_insensible_a_la_casse_et_aux_espaces(client, utilisateur):
    assert se_connecter(client, email="  AGENT@Test.TG ").status_code == 200


def test_mauvais_mot_de_passe(client, utilisateur):
    reponse = se_connecter(client, mot_de_passe="mauvais")
    assert reponse.status_code == 401


def test_email_inconnu_meme_message_que_mauvais_mot_de_passe(client, utilisateur):
    inconnu = se_connecter(client, email="inconnu@test.tg")
    mauvais = se_connecter(client, mot_de_passe="mauvais")
    assert inconnu.status_code == 401
    assert inconnu.json() == mauvais.json()


def test_connexion_sans_mot_de_passe(client):
    reponse = client.post("/auth/connexion", json={"email": EMAIL})
    assert reponse.status_code == 422


# --- Accès protégé -----------------------------------------------------------

def test_moi_avec_un_jeton_valide(client, utilisateur):
    jeton = se_connecter(client).json()["access_token"]
    reponse = client.get("/auth/moi", headers=entete(jeton))
    assert reponse.status_code == 200
    assert reponse.json()["email"] == EMAIL


def test_moi_sans_jeton(client):
    assert client.get("/auth/moi").status_code == 401


def test_moi_avec_un_jeton_invalide(client):
    assert client.get("/auth/moi", headers=entete("n-importe-quoi")).status_code == 401


def test_moi_avec_un_jeton_expire(client, utilisateur):
    expire = jeton_pour(utilisateur.id, duree=timedelta(minutes=-1))
    assert client.get("/auth/moi", headers=entete(expire)).status_code == 401


def test_moi_avec_un_jeton_signe_avec_une_autre_cle(client, utilisateur):
    faux = jeton_pour(utilisateur.id, cle="une-autre-cle-secrete-d-au-moins-32-octets")
    assert client.get("/auth/moi", headers=entete(faux)).status_code == 401


# --- Technique ---------------------------------------------------------------

def test_route_de_sante(client):
    reponse = client.get("/sante")
    assert reponse.status_code == 200
    assert reponse.json() == {"statut": "ok"}



# --- Indicateur d'intérim ----------------------------------------------------

def test_le_profil_signale_un_interim_en_cours(client, db, utilisateur, fabrique):
    """Le frontend s'appuie sur ce champ pour afficher les menus de validation."""
    chef = fabrique(Role.CHEF_SERVICE)
    jeton = se_connecter(client).json()["access_token"]
    assert client.get("/auth/moi", headers=entete(jeton)).json()["interim_actif"] is False

    # Intérim du 1er au 5 juin : la date du jour des tests (1er juin) est incluse.
    db.add(
        Interim(
            service_id=chef.service_id,
            interimaire_id=utilisateur.id,
            designe_par_id=chef.id,
            date_debut=date(2026, 6, 1),
            date_fin=date(2026, 6, 5),
        )
    )
    db.flush()
    assert client.get("/auth/moi", headers=entete(jeton)).json()["interim_actif"] is True
    # La réponse de connexion porte la même information.
    assert se_connecter(client).json()["utilisateur"]["interim_actif"] is True


def test_un_interim_termine_n_est_plus_actif(client, db, utilisateur, fabrique):
    chef = fabrique(Role.CHEF_SERVICE)
    db.add(
        Interim(
            service_id=chef.service_id,
            interimaire_id=utilisateur.id,
            designe_par_id=chef.id,
            date_debut=date(2026, 5, 4),
            date_fin=date(2026, 5, 8),
        )
    )
    db.flush()
    jeton = se_connecter(client).json()["access_token"]
    assert client.get("/auth/moi", headers=entete(jeton)).json()["interim_actif"] is False