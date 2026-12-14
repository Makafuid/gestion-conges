"""Connexion à la base de données SQLite et fabrique de sessions.

Point important pour les règles métier : on démarre chaque transaction avec
BEGIN IMMEDIATE. SQLite n'autorise alors qu'un seul écrivain à la fois, donc
deux validations simultanées passent l'une après l'autre et la seconde voit
déjà l'effet de la première. C'est ce qui garantit que la règle des 50 %
d'absents reste respectée même en cas de validations concurrentes.
"""
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


def creer_moteur(url: str) -> Engine:
    """Crée un moteur SQLite configuré pour l'application.

    Fonction séparée pour que les tests créent leur propre base jetable avec
    le même comportement transactionnel que la vraie.
    """
    # check_same_thread=False : FastAPI traite les requêtes dans plusieurs threads.
    # timeout : on attend jusqu'à 15 s si la base est verrouillée par une autre écriture.
    moteur = create_engine(url, connect_args={"check_same_thread": False, "timeout": 15})

    @event.listens_for(moteur, "connect")
    def configurer_connexion(dbapi_connection, _record):
        # On reprend la main sur les transactions (sinon le pilote sqlite3 les gère
        # à sa façon et ignore notre BEGIN IMMEDIATE).
        dbapi_connection.isolation_level = None
        # SQLite ignore les clés étrangères par défaut : on les active.
        curseur = dbapi_connection.cursor()
        curseur.execute("PRAGMA foreign_keys=ON")
        curseur.close()

    @event.listens_for(moteur, "begin")
    def debuter_transaction(connexion):
        connexion.exec_driver_sql("BEGIN IMMEDIATE")

    return moteur


engine = creer_moteur(settings.database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Classe de base de tous les modèles."""


def get_db():
    """Dépendance FastAPI : ouvre une session par requête et la ferme ensuite."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()