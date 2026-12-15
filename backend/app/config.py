"""Configuration de l'application.

Les valeurs viennent des variables d'environnement (préfixe CONGES_) ou d'un
fichier .env. Les valeurs par défaut permettent de lancer le projet en local
sans aucune configuration.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # SQLite : un simple fichier, aucune installation requise.
    database_url: str = "sqlite:///./conges.db"

    # Clé de signature des JWT (32 caractères minimum pour HS256).
    # À remplacer en production via CONGES_SECRET_KEY.
    secret_key: str = "cle-de-developpement-a-remplacer-en-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Première année suivie par l'application : pas de report avant celle-ci,
    # car on ne connaît pas les congés pris auparavant (hypothèse du README).
    annee_demarrage: int = 2026

    # Origines autorisées à appeler l'API depuis un navigateur (frontend Next.js).
    origines_autorisees: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Crée les comptes de test au démarrage si la base est vide.
    # À désactiver (CONGES_COMPTES_DE_TEST=false) hors démonstration.
    comptes_de_test: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CONGES_")


settings = Settings()