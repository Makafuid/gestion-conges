"""Fixtures partagées par les tests : base jetable, fabrique d'utilisateurs et client HTTP."""
import itertools
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, creer_moteur
from app.models import Role, Service, Utilisateur


@pytest.fixture
def db():
    """Session sur une base SQLite vierge, créée dans un dossier temporaire.

    On utilise tempfile plutôt que la fixture tmp_path de pytest : celle-ci passe par
    un dossier "pytest-of-<utilisateur>" qui peut devenir inaccessible sous Windows.
    ignore_cleanup_errors : le fichier SQLite peut rester verrouillé un instant.
    """
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier:
        moteur = creer_moteur(f"sqlite:///{(Path(dossier) / 'test.db').as_posix()}")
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


@pytest.fixture
def client(db):
    """Client HTTP de test branché sur la base jetable des tests.

    - On n'utilise pas `with TestClient(...)` : le démarrage de l'application
      (qui crée la vraie base conges.db) ne doit pas s'exécuter pendant les tests.
    - Les tests partagent une seule session. À chaque requête on la "rafraîchit"
      (expire_all) pour imiter la vraie application, où chaque requête ouvre une
      session neuve qui relit tout depuis la base.
    - La date du jour est fixée au lundi 1er juin 2026.
    """
    from datetime import date

    from fastapi.testclient import TestClient

    from app.database import get_db
    from app.dependances import date_du_jour
    from app.main import app

    def get_db_de_test():
        db.expire_all()
        yield db

    app.dependency_overrides[get_db] = get_db_de_test
    app.dependency_overrides[date_du_jour] = lambda: date(2026, 6, 1)
    yield TestClient(app)
    app.dependency_overrides.clear()