"""Fixtures partagées par les tests : base jetable et fabrique d'utilisateurs."""
import itertools

import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, creer_moteur
from app.models import Role, Service, Utilisateur


@pytest.fixture
def db(tmp_path):
    """Session sur une base SQLite vierge, créée dans un dossier temporaire."""
    moteur = creer_moteur(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(moteur)
    session = sessionmaker(bind=moteur, autoflush=False, expire_on_commit=False)()
    yield session
    session.close()
    moteur.dispose()  # libère le fichier (important sous Windows)


@pytest.fixture
def service(db):
    """Service par défaut des utilisateurs de test."""
    s = Service(nom="Etat civil")
    db.add(s)
    db.flush()
    return s


@pytest.fixture
def fabrique(db, service):
    """fabrique(Role.AGENT) crée un utilisateur dans le service par défaut."""
    compteur = itertools.count(1)

    def _fabriquer(role=Role.AGENT, svc=None):
        n = next(compteur)
        utilisateur = Utilisateur(
            email=f"user{n}@test.tg",
            nom_complet=f"Utilisateur {n}",
            mot_de_passe_hash="inutile-dans-ces-tests",
            role=role,
            service_id=(svc or service).id,
        )
        db.add(utilisateur)
        db.flush()
        return utilisateur

    return _fabriquer