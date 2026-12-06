"""Contrat de l'API : ce qu'elle accepte et ce qu'elle renvoie (validation Pydantic, comme au TP10)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

OuiNon = Literal["Yes", "No"]
ServiceInternet = Literal["Yes", "No", "No internet service"]


class Client(BaseModel):
    model_config = ConfigDict(extra="forbid")          # champ inconnu = requete refusee (422)
    tenure: int = Field(ge=0, le=120, description="anciennete en mois")
    MonthlyCharges: float = Field(ge=0, le=500, description="facture mensuelle en $")
    TotalCharges: float = Field(ge=0, le=100_000, description="total facture depuis le debut en $")
    gender: Literal["Female", "Male"]
    SeniorCitizen: Literal[0, 1]
    Partner: OuiNon
    Dependents: OuiNon
    PhoneService: OuiNon
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: ServiceInternet
    OnlineBackup: ServiceInternet
    DeviceProtection: ServiceInternet
    TechSupport: ServiceInternet
    StreamingTV: ServiceInternet
    StreamingMovies: ServiceInternet
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: OuiNon
    PaymentMethod: Literal["Electronic check", "Mailed check", "Bank transfer (automatic)",
                           "Credit card (automatic)"]


class Prediction(BaseModel):
    churn_probable: bool
    probabilite: float
    fourchette: str                                     # ex. « 60 % - 70 % » : pas de faux chiffre au centieme
    niveau: Literal["faible", "moyen", "élevé"]
    version_modele: str
    id_requete: str


class Facteur(BaseModel):
    variable: str
    libelle: str
    valeur: str
    contribution: float
    sens: Literal["augmente", "diminue"]
    phrase: str


class Explication(Prediction):
    facteurs: list[Facteur]


class Lot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clients: list[Client] = Field(min_length=1, max_length=10_000)
    budget: float | None = Field(default=None, gt=0, description="budget de la campagne ; defaut : params.yaml")


class Cible(BaseModel):
    rang: int
    index: int                                          # position du client dans le lot envoye
    probabilite: float
    niveau: str


class ResultatLot(BaseModel):
    nb_clients: int
    nb_cibles: int
    budget: float
    gain_estime: float
    seuil: float
    cibles: list[Cible]
    version_modele: str
    id_requete: str
