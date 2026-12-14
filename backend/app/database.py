"""Connexion à la base de données SQLite et fabrique de sessions.

Point important pour les règles métier : on démarre chaque transaction avec
BEGIN IMMEDIATE. SQLite n'autorise alors qu'un seul écrivain à la fois, donc
deux validations simultanées passent l'une après l'autre et la seconde voit
déjà l'effet de la première. C'est ce qui garantit que la règle des 50 %
d'absents reste respectée même en cas de validations concurrentes.
"""
from sqlalchemy import create_engine, event # import event pour écouter les événements de la base de données
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

# check_same_thread=False : FastAPI traite les requêtes dans plusieurs threads.
# timeout : on attend jusqu'à 15 s si la base est verrouillée par une autre écriture.
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False, "timeout": 15},
)


@event.listens_for(engine, "connect")
def configurer_connexion(dbapi_connection, _record):
    # On reprend la main sur les transactions (sinon le pilote sqlite3 les gère
    # à sa façon et ignore notre BEGIN IMMEDIATE).
    dbapi_connection.isolation_level = None
    # SQLite ignore les clés étrangères par défaut : on les active.
    curseur = dbapi_connection.cursor()
    curseur.execute("PRAGMA foreign_keys=ON")
    curseur.close()


@event.listens_for(engine, "begin")
def debuter_transaction(connexion):
    connexion.exec_driver_sql("BEGIN IMMEDIATE")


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