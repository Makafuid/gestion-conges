"""Configuration de l'application.

Les valeurs viennent des variables d'environnement (préfixe CONGES_) ou d'un
fichier .env. Les valeurs par défaut permettent de lancer le projet en local
sans aucune configuration.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # SQLite : un simple fichier, aucune installation requise.
    database_url: str = "sqlite:///./conges.db"

    # Clé de signature des JWT. À remplacer en production.
    secret_key: str = "cle-de-developpement-a-changer"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Première année suivie par l'application : pas de report avant celle-ci,
    # car on ne connaît pas les congés pris auparavant (hypothèse du README).
    annee_demarrage: int = 2026

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CONGES_")


settings = Settings()