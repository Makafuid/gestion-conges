"""Données de démonstration : services et comptes de test (au moins un par rôle).

Les comptes sont créés au démarrage si la base est vide. Ils sont documentés dans
le README. Ils partagent un mot de passe commun, réservé aux essais en local.

Lancement manuel : python -m app.seed
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import Role, Service, Utilisateur
from app.security import hacher_mot_de_passe

MOT_DE_PASSE_TEST = "Conges2026!"

# (email, nom complet, rôle, service)
COMPTES = [
    ("rh1@conges.tg", "Efua Kpodar", Role.GESTIONNAIRE_RH, "Ressources humaines"),
    ("rh2@conges.tg", "Mawuli Johnson", Role.GESTIONNAIRE_RH, "Ressources humaines"),
    ("chef.etatcivil@conges.tg", "Kossi Mensah", Role.CHEF_SERVICE, "État civil"),
    ("agent1.etatcivil@conges.tg", "Ama Agbodjan", Role.AGENT, "État civil"),
    ("agent2.etatcivil@conges.tg", "Yawo Amegah", Role.AGENT, "État civil"),
    ("agent3.etatcivil@conges.tg", "Akossiwa Dogbé", Role.AGENT, "État civil"),
    ("chef.compta@conges.tg", "Komlan Tchalla", Role.CHEF_SERVICE, "Comptabilité"),
    ("agent1.compta@conges.tg", "Afi Lawson", Role.AGENT, "Comptabilité"),
    ("agent2.compta@conges.tg", "Edem Ayivi", Role.AGENT, "Comptabilité"),
]


def peupler(db: Session) -> bool:
    """Crée les services et les comptes de test si la base est vide.

    Retourne True si des données ont été créées, False si la base en contenait déjà.
    """
    if db.scalar(select(func.count(Utilisateur.id))) > 0:
        return False

    # Un seul hachage pour tous les comptes de test : inutile de répéter un calcul coûteux.
    hash_commun = hacher_mot_de_passe(MOT_DE_PASSE_TEST)
    services: dict[str, Service] = {}

    for email, nom_complet, role, nom_service in COMPTES:
        if nom_service not in services:
            services[nom_service] = Service(nom=nom_service)
            db.add(services[nom_service])
            db.flush()  # attribue l'identifiant du service
        db.add(
            Utilisateur(
                email=email,
                nom_complet=nom_complet,
                mot_de_passe_hash=hash_commun,
                role=role,
                service_id=services[nom_service].id,
            )
        )
    db.commit()
    return True


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if peupler(db):
            print(f"{len(COMPTES)} comptes de test créés (mot de passe : {MOT_DE_PASSE_TEST}).")
        else:
            print("La base contient déjà des utilisateurs : rien à faire.")


if __name__ == "__main__":
    main()