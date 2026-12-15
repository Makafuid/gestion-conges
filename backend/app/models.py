"""Modèle de données de l'application de gestion des congés."""
import enum
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def maintenant() -> datetime:
    """Horodatage UTC (valeur par défaut des colonnes de date)."""
    return datetime.now(timezone.utc)


def _enum(classe):
    """Enum stocké en texte (valeurs lisibles en base, compatible SQLite)."""
    return Enum(classe, native_enum=False, values_callable=lambda e: [m.value for m in e])


class Role(str, enum.Enum):
    AGENT = "agent"
    CHEF_SERVICE = "chef_service"
    GESTIONNAIRE_RH = "gestionnaire_rh"


class TypeConge(str, enum.Enum):
    ANNUEL = "annuel"
    EXCEPTIONNEL = "exceptionnel"  # permission pour événement familial


class Periode(str, enum.Enum):
    """Moment de la journée, pour gérer les demi-journées de début et de fin."""
    MATIN = "matin"
    APRES_MIDI = "apres_midi"


class Statut(str, enum.Enum):
    EN_ATTENTE_CHEF = "en_attente_chef"
    EN_ATTENTE_RH = "en_attente_rh"
    VALIDEE = "validee"
    REFUSEE = "refusee"
    ANNULEE = "annulee"
    INTERROMPUE = "interrompue"
    # "En cours" et "terminée" sont déduits des dates, pas stockés.


class Action(str, enum.Enum):
    SOUMISE = "soumise"
    VALIDEE_CHEF = "validee_chef"
    REFUSEE_CHEF = "refusee_chef"
    APPROUVEE_RH = "approuvee_rh"
    REFUSEE_RH = "refusee_rh"
    ANNULEE = "annulee"
    INTERROMPUE = "interrompue"


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True)

    agents: Mapped[list["Utilisateur"]] = relationship(back_populates="service")


class Utilisateur(Base):
    """Tout utilisateur est aussi un agent : le rôle ajoute des droits."""
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    nom_complet: Mapped[str] = mapped_column(String(150))
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(_enum(Role), default=Role.AGENT)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"))

    service: Mapped[Service] = relationship(back_populates="agents")


class Interim(Base):
    """Intérim : un agent valide à la place du chef de service, sur une période."""
    __tablename__ = "interims"

    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"))
    interimaire_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"))
    designe_par_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"))
    date_debut: Mapped[date] = mapped_column(Date)
    date_fin: Mapped[date] = mapped_column(Date)
    interimaire: Mapped[Utilisateur] = relationship(foreign_keys=[interimaire_id])
    designe_par: Mapped[Utilisateur] = relationship(foreign_keys=[designe_par_id])


class DemandeConge(Base):
    __tablename__ = "demandes_conge"

    id: Mapped[int] = mapped_column(primary_key=True)
    demandeur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)
    type: Mapped[TypeConge] = mapped_column(_enum(TypeConge))

    # Premier jour : journée entière (matin) ou à partir de l'après-midi.
    date_debut: Mapped[date] = mapped_column(Date)
    periode_debut: Mapped[Periode] = mapped_column(_enum(Periode), default=Periode.MATIN)
    # Dernier jour : jusqu'au matin seulement, ou journée entière (après-midi).
    date_fin: Mapped[date] = mapped_column(Date)
    periode_fin: Mapped[Periode] = mapped_column(_enum(Periode), default=Periode.APRES_MIDI)

    # Durée en demi-journées ouvrées, calculée par le backend à la soumission.
    nb_demi_journees: Mapped[int] = mapped_column(Integer)
    motif: Mapped[str | None] = mapped_column(Text, default=None)

    statut: Mapped[Statut] = mapped_column(_enum(Statut), index=True)

    # Renseignés seulement en cas d'interruption par la RH (retour anticipé).
    date_retour_anticipe: Mapped[date | None] = mapped_column(Date, default=None)
    demi_journees_prises: Mapped[int | None] = mapped_column(Integer, default=None)

    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant)

    demandeur: Mapped[Utilisateur] = relationship()
    historique: Mapped[list["HistoriqueDemande"]] = relationship(
        back_populates="demande", order_by="HistoriqueDemande.id"
    )


class HistoriqueDemande(Base):
    """Journal en ajout seul : qui, quand, quoi et pourquoi pour chaque décision."""
    __tablename__ = "historique_demandes"

    id: Mapped[int] = mapped_column(primary_key=True)
    demande_id: Mapped[int] = mapped_column(ForeignKey("demandes_conge.id"), index=True)
    acteur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"))
    action: Mapped[Action] = mapped_column(_enum(Action))
    nouveau_statut: Mapped[Statut] = mapped_column(_enum(Statut))
    commentaire: Mapped[str | None] = mapped_column(Text, default=None)
    date_action: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant)

    demande: Mapped[DemandeConge] = relationship(back_populates="historique")
    acteur: Mapped[Utilisateur] = relationship()