"""Point d'entrée de l'API de gestion des congés."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401  (enregistre les tables dans Base.metadata)
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import auth, demandes, service, soldes, validations
from app.seed import peupler
from app.services.erreurs import AccesRefuse, RegleMetierError


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    """Au démarrage : crée les tables si besoin, puis les comptes de test si la base est vide."""
    Base.metadata.create_all(engine)
    if settings.comptes_de_test:
        with SessionLocal() as db:
            peupler(db)
    yield


app = FastAPI(
    title="Gestion des congés",
    description="API de gestion des congés des agents d'une administration publique.",
    version="1.0.0",
    lifespan=cycle_de_vie,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origines_autorisees,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Les services lèvent des erreurs métier sans connaître HTTP : on les traduit ici,
# en un seul endroit, pour que toutes les routes répondent de la même façon.
@app.exception_handler(AccesRefuse)
async def gerer_acces_refuse(_requete: Request, erreur: AccesRefuse):
    return JSONResponse(status_code=403, content={"detail": str(erreur)})


@app.exception_handler(RegleMetierError)
async def gerer_regle_metier(_requete: Request, erreur: RegleMetierError):
    return JSONResponse(status_code=422, content={"detail": str(erreur)})


@app.get("/sante", tags=["Technique"])
def sante():
    """Vérifie que l'API répond (utile pour le script de lancement)."""
    return {"statut": "ok"}

#app.include_router(auth.router)
app.include_router(auth.router)
app.include_router(soldes.router)
app.include_router(demandes.router)
app.include_router(validations.router)
app.include_router(service.router)