"""Tests de l'API de bout en bout (via le client HTTP) : solde, demandes, décisions,
validations, planning, congés en cours, interruption et intérim.

La date du jour est fixée au lundi 1er juin 2026 (fixture `client`) ; certains tests la
déplacent avec `fixer_date`. Les congés de test vont du lundi 8 au vendredi 12 juin.
"""
from datetime import date

import pytest

from app.models import Role, Service
from app.security import creer_jeton

DEBUT, FIN = "2026-06-08", "2026-06-12"


# --- Personnages et raccourcis -----------------------------------------------

@pytest.fixture
def service_rh(db):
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
def collegue(fabrique):
    return fabrique(Role.AGENT)


@pytest.fixture
def agents(fabrique):
    """Trois agents : avec le chef, le service compte 4 personnes."""
    return [fabrique(Role.AGENT) for _ in range(3)]


@pytest.fixture
def rh(fabrique, service_rh):
    return fabrique(Role.GESTIONNAIRE_RH, service_rh)


@pytest.fixture
def fixer_date():
    """fixer_date(date(2026, 6, 10)) déplace la date du jour pour la suite du test."""
    from app.dependances import date_du_jour
    from app.main import app

    def _fixer(jour):
        app.dependency_overrides[date_du_jour] = lambda: jour

    return _fixer


def auth(utilisateur):
    """En-tête d'authentification d'un utilisateur (jeton créé directement)."""
    return {"Authorization": f"Bearer {creer_jeton(utilisateur.id)}"}


def corps(**changements):
    base = {"type": "annuel", "date_debut": DEBUT, "date_fin": FIN}
    return {**base, **changements}


def deposer(client, utilisateur, **changements):
    reponse = client.post("/demandes", json=corps(**changements), headers=auth(utilisateur))
    assert reponse.status_code == 201, reponse.text
    return reponse.json()


def decider(client, acteur, demande_id, approuver=True, commentaire=None):
    return client.post(
        f"/demandes/{demande_id}/decision",
        json={"approuver": approuver, "commentaire": commentaire},
        headers=auth(acteur),
    )


def valider_tout(client, demande_id, chef, rh):
    assert decider(client, chef, demande_id).status_code == 200
    assert decider(client, rh, demande_id).status_code == 200


# --- Solde -------------------------------------------------------------------

def test_solde_initial(client, agent):
    reponse = client.get("/solde", headers=auth(agent))
    assert reponse.status_code == 200
    solde = reponse.json()
    assert solde["annee"] == 2026
    assert solde["report"] == 0.0
    assert solde["dotation_restante"] == 25.0
    assert solde["disponible"] == 25.0
    assert solde["permission_restante"] == 10.0


def test_solde_apres_une_demande(client, agent):
    deposer(client, agent)
    solde = client.get("/solde", headers=auth(agent)).json()
    assert solde["dotation_restante"] == 20.0
    assert solde["en_attente"] == 5.0
    assert solde["disponible"] == 20.0


def test_solde_sans_jeton(client):
    assert client.get("/solde").status_code == 401


# --- Dépôt et consultation ---------------------------------------------------

def test_creer_une_demande(client, agent):
    reponse = client.post("/demandes", json=corps(motif="Congé annuel"), headers=auth(agent))
    assert reponse.status_code == 201
    demande = reponse.json()
    assert demande["statut"] == "en_attente_chef"
    assert demande["nb_jours"] == 5.0
    assert demande["demandeur"]["id"] == agent.id
    assert [h["action"] for h in demande["historique"]] == ["soumise"]


def test_creer_une_demande_sans_jeton(client):
    assert client.post("/demandes", json=corps()).status_code == 401


def test_preavis_trop_court(client, agent):
    reponse = client.post(
        "/demandes",
        json=corps(date_debut="2026-06-03", date_fin="2026-06-03"),
        headers=auth(agent),
    )
    assert reponse.status_code == 422
    assert "5 jours ouvrés" in reponse.json()["detail"]


def test_corps_invalide(client, agent):
    reponse = client.post(
        "/demandes", json=corps(date_debut="pas-une-date"), headers=auth(agent)
    )
    assert reponse.status_code == 422


def test_solde_insuffisant(client, agent):
    # Du 8 juin au 17 juillet : 30 jours ouvrés pour un solde de 25.
    reponse = client.post(
        "/demandes", json=corps(date_fin="2026-07-17"), headers=auth(agent)
    )
    assert reponse.status_code == 422
    assert "insuffisant" in reponse.json()["detail"]


def test_mes_demandes_ne_contient_que_les_miennes(client, agent, collegue):
    premiere = deposer(client, agent)
    seconde = deposer(client, agent, date_debut="2026-06-15", date_fin="2026-06-19")
    deposer(client, collegue)
    reponse = client.get("/demandes/mes", headers=auth(agent))
    assert reponse.status_code == 200
    assert [d["id"] for d in reponse.json()] == [seconde["id"], premiere["id"]]


def test_calcul_de_la_duree(client, agent):
    complete = client.get(
        "/demandes/duree", params={"date_debut": DEBUT, "date_fin": FIN}, headers=auth(agent)
    )
    assert complete.json()["nb_demi_journees"] == 10
    assert complete.json()["nb_jours"] == 5.0
    demi = client.get(
        "/demandes/duree",
        params={"date_debut": DEBUT, "date_fin": FIN, "periode_debut": "apres_midi"},
        headers=auth(agent),
    )
    assert demi.json()["nb_demi_journees"] == 9
    assert demi.json()["nb_jours"] == 4.5


def test_calcul_de_la_duree_incoherente(client, agent):
    reponse = client.get(
        "/demandes/duree", params={"date_debut": FIN, "date_fin": DEBUT}, headers=auth(agent)
    )
    assert reponse.status_code == 422


# --- Détail d'une demande ----------------------------------------------------

def test_detail_visible_par_le_demandeur(client, agent):
    demande = deposer(client, agent)
    reponse = client.get(f"/demandes/{demande['id']}", headers=auth(agent))
    assert reponse.status_code == 200
    assert reponse.json()["id"] == demande["id"]


def test_detail_visible_par_le_chef_du_service(client, agent, chef):
    demande = deposer(client, agent)
    assert client.get(f"/demandes/{demande['id']}", headers=auth(chef)).status_code == 200


def test_detail_visible_par_la_rh(client, agent, rh):
    demande = deposer(client, agent)
    assert client.get(f"/demandes/{demande['id']}", headers=auth(rh)).status_code == 200


def test_detail_interdit_a_un_collegue(client, agent, collegue):
    demande = deposer(client, agent)
    assert client.get(f"/demandes/{demande['id']}", headers=auth(collegue)).status_code == 403


def test_detail_d_une_demande_inexistante(client, agent):
    assert client.get("/demandes/9999", headers=auth(agent)).status_code == 404


# --- Annulation --------------------------------------------------------------

def test_annuler_sa_demande(client, agent):
    demande = deposer(client, agent)
    reponse = client.post(f"/demandes/{demande['id']}/annuler", headers=auth(agent))
    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "annulee"


def test_annuler_la_demande_d_un_autre(client, agent, collegue):
    demande = deposer(client, agent)
    reponse = client.post(f"/demandes/{demande['id']}/annuler", headers=auth(collegue))
    assert reponse.status_code == 403


# --- Décisions ---------------------------------------------------------------

def test_circuit_de_validation_complet(client, agent, chef, rh):
    demande = deposer(client, agent)
    valider_tout(client, demande["id"], chef, rh)
    detail = client.get(f"/demandes/{demande['id']}", headers=auth(agent)).json()
    assert detail["statut"] == "validee"
    assert [h["action"] for h in detail["historique"]] == [
        "soumise", "validee_chef", "approuvee_rh",
    ]


def test_refus_sans_motif(client, agent, chef):
    demande = deposer(client, agent)
    reponse = decider(client, chef, demande["id"], approuver=False)
    assert reponse.status_code == 422
    assert "motivé" in reponse.json()["detail"]


def test_refus_avec_motif(client, agent, chef):
    demande = deposer(client, agent)
    reponse = decider(
        client, chef, demande["id"], approuver=False, commentaire="Période de forte activité"
    )
    assert reponse.status_code == 200
    corps_reponse = reponse.json()
    assert corps_reponse["statut"] == "refusee"
    assert corps_reponse["historique"][-1]["commentaire"] == "Période de forte activité"


def test_un_agent_ne_peut_pas_decider(client, agent, collegue):
    demande = deposer(client, agent)
    assert decider(client, collegue, demande["id"]).status_code == 403


def test_regle_des_50_pourcent_appliquee_par_l_api(client, chef, rh, agents):
    # Service de 4 personnes : au plus 2 absentes le même jour.
    ids = [deposer(client, a)["id"] for a in agents]
    for demande_id in ids:
        assert decider(client, chef, demande_id).status_code == 200
    assert decider(client, rh, ids[0]).status_code == 200
    assert decider(client, rh, ids[1]).status_code == 200
    reponse = decider(client, rh, ids[2])
    assert reponse.status_code == 422
    assert "moitié" in reponse.json()["detail"]


# --- Files de validation -----------------------------------------------------

def test_file_de_validation_du_chef(client, agent, chef):
    demande = deposer(client, agent)
    reponse = client.get("/validations", headers=auth(chef))
    assert reponse.status_code == 200
    assert [d["id"] for d in reponse.json()] == [demande["id"]]


def test_file_de_validation_vide_pour_un_agent(client, agent):
    deposer(client, agent)
    assert client.get("/validations", headers=auth(agent)).json() == []


def test_file_de_la_rh_sans_ses_propres_demandes(client, agent, chef, rh):
    demande_agent = deposer(client, agent)
    assert decider(client, chef, demande_agent["id"]).status_code == 200
    deposer(client, rh)  # la RH ne doit pas voir sa propre demande dans sa file
    reponse = client.get("/validations", headers=auth(rh))
    assert [d["id"] for d in reponse.json()] == [demande_agent["id"]]


# --- Planning ----------------------------------------------------------------

def test_planning_du_chef(client, agent, chef):
    demande = deposer(client, agent)
    reponse = client.get(
        "/planning", params={"debut": "2026-06-01", "fin": "2026-06-30"}, headers=auth(chef)
    )
    assert reponse.status_code == 200
    assert [d["id"] for d in reponse.json()] == [demande["id"]]
    assert reponse.json()[0]["demandeur"]["id"] == agent.id


def test_planning_interdit_a_un_agent(client, agent):
    reponse = client.get(
        "/planning", params={"debut": "2026-06-01", "fin": "2026-06-30"}, headers=auth(agent)
    )
    assert reponse.status_code == 403


def test_planning_d_un_autre_service_interdit_au_chef(client, chef, service_rh):
    reponse = client.get(
        "/planning",
        params={"debut": "2026-06-01", "fin": "2026-06-30", "service_id": service_rh.id},
        headers=auth(chef),
    )
    assert reponse.status_code == 403


def test_planning_avec_periode_incoherente(client, chef):
    reponse = client.get(
        "/planning", params={"debut": "2026-06-30", "fin": "2026-06-01"}, headers=auth(chef)
    )
    assert reponse.status_code == 422


def test_planning_de_la_rh_filtre_par_service(client, agent, rh):
    demande = deposer(client, agent)
    reponse = client.get(
        "/planning",
        params={"debut": "2026-06-01", "fin": "2026-06-30", "service_id": agent.service_id},
        headers=auth(rh),
    )
    assert [d["id"] for d in reponse.json()] == [demande["id"]]


# --- Congés en cours et interruption -----------------------------------------

def test_conges_en_cours_reserves_a_la_rh(client, agent, chef, rh, fixer_date):
    demande = deposer(client, agent)
    valider_tout(client, demande["id"], chef, rh)
    fixer_date(date(2026, 6, 10))
    reponse = client.get("/rh/conges-en-cours", headers=auth(rh))
    assert [d["id"] for d in reponse.json()] == [demande["id"]]
    assert client.get("/rh/conges-en-cours", headers=auth(chef)).status_code == 403


def test_interruption_d_un_conge_en_cours(client, agent, chef, rh, fixer_date):
    demande = deposer(client, agent)
    valider_tout(client, demande["id"], chef, rh)
    fixer_date(date(2026, 6, 10))
    reponse = client.post(
        f"/demandes/{demande['id']}/interruption",
        json={"date_retour": "2026-06-11", "commentaire": "Retour anticipé"},
        headers=auth(rh),
    )
    assert reponse.status_code == 200
    interrompue = reponse.json()
    assert interrompue["statut"] == "interrompue"
    assert interrompue["jours_pris"] == 3.0  # lundi, mardi et mercredi


def test_interruption_interdite_a_un_agent(client, agent, chef, rh, fixer_date):
    demande = deposer(client, agent)
    valider_tout(client, demande["id"], chef, rh)
    fixer_date(date(2026, 6, 10))
    reponse = client.post(
        f"/demandes/{demande['id']}/interruption",
        json={"date_retour": "2026-06-11"},
        headers=auth(agent),
    )
    assert reponse.status_code == 403


# --- Service et intérim ------------------------------------------------------

def test_agents_du_service(client, agent, chef):
    reponse = client.get("/service/agents", headers=auth(chef))
    assert reponse.status_code == 200
    assert {a["id"] for a in reponse.json()} == {agent.id}


def test_agents_du_service_interdit_a_un_agent(client, agent):
    assert client.get("/service/agents", headers=auth(agent)).status_code == 403


def test_designer_un_interimaire(client, agent, chef):
    deposer(client, chef)  # le chef est absent du 8 au 12 juin
    reponse = client.post(
        "/service/interims",
        json={"interimaire_id": agent.id, "date_debut": DEBUT, "date_fin": FIN},
        headers=auth(chef),
    )
    assert reponse.status_code == 201
    assert reponse.json()["interimaire"]["id"] == agent.id
    liste = client.get("/service/interims", headers=auth(chef)).json()
    assert [i["id"] for i in liste] == [reponse.json()["id"]]


def test_l_interimaire_voit_et_traite_les_demandes(client, agent, collegue, chef, fixer_date):
    deposer(client, chef)  # absence du chef du 8 au 12 juin
    client.post(
        "/service/interims",
        json={"interimaire_id": agent.id, "date_debut": DEBUT, "date_fin": FIN},
        headers=auth(chef),
    )
    demande = deposer(client, collegue, date_debut="2026-06-15", date_fin="2026-06-19")
    fixer_date(date(2026, 6, 9))  # pendant l'intérim
    file_de_l_interimaire = client.get("/validations", headers=auth(agent)).json()
    assert [d["id"] for d in file_de_l_interimaire] == [demande["id"]]
    reponse = decider(client, agent, demande["id"])
    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "en_attente_rh"


def test_interim_refuse_sans_absence_du_chef(client, agent, chef):
    reponse = client.post(
        "/service/interims",
        json={"interimaire_id": agent.id, "date_debut": DEBUT, "date_fin": FIN},
        headers=auth(chef),
    )
    assert reponse.status_code == 422
    assert "absence" in reponse.json()["detail"]


def test_interim_interdit_a_un_agent(client, agent, collegue):
    reponse = client.post(
        "/service/interims",
        json={"interimaire_id": collegue.id, "date_debut": DEBUT, "date_fin": FIN},
        headers=auth(agent),
    )
    assert reponse.status_code == 403


def test_interimaire_inconnu(client, chef):
    reponse = client.post(
        "/service/interims",
        json={"interimaire_id": 9999, "date_debut": DEBUT, "date_fin": FIN},
        headers=auth(chef),
    )
    assert reponse.status_code == 404